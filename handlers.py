from aiogram import types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import Database
from keyboards import (
    get_main_keyboard, 
    get_account_keyboard, 
    get_notes_keyboard,
    get_admin_keyboard,
    get_categories_keyboard,
    get_category_management_keyboard
)
from config import ADMIN_IDS

db = Database()

# Стани для реєстрації
class Registration(StatesGroup):
    waiting_for_full_name = State()
    waiting_for_phone = State()
    waiting_for_email = State()
    waiting_for_position = State()

# Стани для додавання роботи
class WorkLog(StatesGroup):
    waiting_for_category = State()
    waiting_for_title = State()
    waiting_for_description = State()
    waiting_for_time = State()
    waiting_for_distance = State()

# Стани для нотаток
class Note(StatesGroup):
    waiting_for_text = State()

# Перевірка ролі користувача
def is_admin(user_id):
    return user_id in ADMIN_IDS

# Глобальна змінна для відстеження реєстрації
_handlers_registered = False

# Реєстрація всіх обробників
def register_handlers(dp):
    global _handlers_registered
    
    # Перевіряємо, чи вже зареєстровані обробники
    if _handlers_registered:
        print("⚠️ Обробники вже зареєстровані!")
        return
    
    # Команда /start
    @dp.message(Command("start"))
    async def cmd_start(message: types.Message, state: FSMContext):
        user = db.get_user(message.from_user.id)
        
        if user and user['full_name']:
            user_role = "admin" if is_admin(message.from_user.id) else "user"
            keyboard = get_main_keyboard(user_role)
            
            await message.answer(
                f"З поверненням, {user['full_name']}! 👋\n"
                f"Оберіть дію з меню нижче:",
                reply_markup=keyboard
            )
        else:
            db.add_user(
                telegram_id=message.from_user.id,
                username=message.from_user.username,
                full_name=message.from_user.full_name
            )
            
            await message.answer("👋 Вітаю! Давайте заповнимо ваш профіль.")
            await message.answer("Введіть ваше ПІБ:")
            await state.set_state(Registration.waiting_for_full_name)

    # Обробники реєстрації
    @dp.message(Registration.waiting_for_full_name)
    async def process_full_name(message: types.Message, state: FSMContext):
        await state.update_data(full_name=message.text)
        await message.answer("Введіть номер телефону:")
        await state.set_state(Registration.waiting_for_phone)

    @dp.message(Registration.waiting_for_phone)
    async def process_phone(message: types.Message, state: FSMContext):
        await state.update_data(phone=message.text)
        await message.answer("Введіть електронну пошту:")
        await state.set_state(Registration.waiting_for_email)

    @dp.message(Registration.waiting_for_email)
    async def process_email(message: types.Message, state: FSMContext):
        await state.update_data(email=message.text)
        await message.answer("Введіть вашу посаду:")
        await state.set_state(Registration.waiting_for_position)

    @dp.message(Registration.waiting_for_position)
    async def process_position(message: types.Message, state: FSMContext):
        data = await state.get_data()
        
        db.update_user_profile(
            telegram_id=message.from_user.id,
            full_name=data['full_name'],
            phone=data['phone'],
            email=data['email'],
            position=message.text
        )
        
        user_role = "admin" if is_admin(message.from_user.id) else "user"
        keyboard = get_main_keyboard(user_role)
        
        await message.answer("✅ Профіль успішно створено!")
        await message.answer(
            f"📋 Ваш профіль:\n"
            f"👤 ПІБ: {data['full_name']}\n"
            f"📞 Телефон: {data['phone']}\n"
            f"📧 Email: {data['email']}\n"
            f"💼 Посада: {message.text}",
            reply_markup=keyboard
        )
        
        await state.clear()

    # Обробник кнопки "Додати роботу"
    @dp.message(F.text == "📝 Додати роботу")
    async def add_work(message: types.Message, state: FSMContext):
        categories = db.get_categories()
        if categories:
            keyboard = get_categories_keyboard(categories)
            await message.answer("Оберіть категорію роботи:", reply_markup=keyboard)
            await state.set_state(WorkLog.waiting_for_category)
        else:
            await message.answer("Немає доступних категорій. Зверніться до адміністратора.")

    # Обробник вибору категорії
    @dp.callback_query(lambda c: c.data.startswith('category_'))
    async def process_category_selection(callback: types.CallbackQuery, state: FSMContext):
        category_id = int(callback.data.split('_')[1])
        await state.update_data(category_id=category_id)
        
        await callback.message.answer("Введіть заголовок роботи:")
        await state.set_state(WorkLog.waiting_for_title)
        await callback.answer()

    # Обробник заголовка роботи
    @dp.message(WorkLog.waiting_for_title)
    async def process_work_title(message: types.Message, state: FSMContext):
        await state.update_data(title=message.text)
        await message.answer("Введіть опис роботи:")
        await state.set_state(WorkLog.waiting_for_description)

    # Обробник опису роботи
    @dp.message(WorkLog.waiting_for_description)
    async def process_work_description(message: types.Message, state: FSMContext):
        await state.update_data(description=message.text)
        await message.answer("Введіть витрачений час (в хвилинах):")
        await state.set_state(WorkLog.waiting_for_time)

    # Обробник часу
    @dp.message(WorkLog.waiting_for_time)
    async def process_work_time(message: types.Message, state: FSMContext):
        try:
            time_spent = int(message.text)
            await state.update_data(time_spent=time_spent)
            await message.answer("Введіть кілометраж (0 якщо не їздили):")
            await state.set_state(WorkLog.waiting_for_distance)
        except ValueError:
            await message.answer("Будь ласка, введіть число!")

    # Обробник кілометражу
    @dp.message(WorkLog.waiting_for_distance)
    async def process_work_distance(message: types.Message, state: FSMContext):
        try:
            distance = float(message.text.replace(',', '.'))
            data = await state.get_data()
            
            # Тут буде збереження в БД
            await message.answer(
                f"✅ Роботу додано!\n\n"
                f"📝 Заголовок: {data['title']}\n"
                f"📄 Опис: {data['description']}\n"
                f"⏱️ Час: {data['time_spent']} хв.\n"
                f"🚗 Кілометраж: {distance} км"
            )
            
            await state.clear()
        except ValueError:
            await message.answer("Будь ласка, введіть число!")

    # Обробник кнопки "Нотатки"
    @dp.message(F.text == "📋 Нотатки")
    async def notes_menu(message: types.Message):
        keyboard = get_notes_keyboard()
        await message.answer("📋 Меню нотаток:", reply_markup=keyboard)

    # Обробник кнопки "Акаунт"
    @dp.message(F.text == "👤 Акаунт")
    async def account_menu(message: types.Message):
        keyboard = get_account_keyboard()
        await message.answer("👤 Меню акаунта:", reply_markup=keyboard)

    # Обробник кнопки "Адміністрування"
    @dp.message(F.text == "⚙️ Адміністрування")
    async def admin_menu(message: types.Message):
        if is_admin(message.from_user.id):
            keyboard = get_admin_keyboard()
            await message.answer("⚙️ Меню адміністрування:", reply_markup=keyboard)
        else:
            await message.answer("⛔ У вас немає доступу до адміністрування.")

    # Обробник кнопки "Головне меню"
    @dp.message(F.text == "🔙 Головне меню")
    async def back_to_main(message: types.Message):
        user_role = "admin" if is_admin(message.from_user.id) else "user"
        keyboard = get_main_keyboard(user_role)
        await message.answer("Головне меню:", reply_markup=keyboard)

    # Обробники для нотаток
    @dp.message(F.text == "➕ Додати нотатку")
    async def add_note(message: types.Message, state: FSMContext):
        await message.answer("Введіть текст нотатки:")
        await state.set_state(Note.waiting_for_text)

    @dp.message(Note.waiting_for_text)
    async def process_note_text(message: types.Message, state: FSMContext):
        # Тут буде збереження нотатки в БД
        await message.answer("✅ Нотатку збережено!")
        await state.clear()

    @dp.message(F.text == "📖 Мої нотатки")
    async def my_notes(message: types.Message):
        await message.answer("📖 Ваші нотатки:")

    # Обробники для акаунта
    @dp.message(F.text == "📊 Моя статистика")
    async def my_statistics(message: types.Message):
        await message.answer("📊 Ваша статистика буде тут")

    @dp.message(F.text == "📝 Мої записи")
    async def my_records(message: types.Message):
        await message.answer("📝 Ваші записи будуть тут")

    @dp.message(F.text == "✏️ Редагувати профіль")
    async def edit_profile(message: types.Message, state: FSMContext):
        await message.answer("Введіть нове ПІБ:")
        await state.set_state(Registration.waiting_for_full_name)

    # Обробники для адміністрування
    @dp.message(F.text == "📂 Категорії робіт")
    async def manage_categories(message: types.Message):
        if is_admin(message.from_user.id):
            keyboard = get_category_management_keyboard()
            await message.answer("Управління категоріями:", reply_markup=keyboard)

    @dp.message(F.text == "👥 Користувачі")
    async def manage_users(message: types.Message):
        if is_admin(message.from_user.id):
            await message.answer("👥 Список користувачів буде тут")
    
    # Позначаємо, що обробники зареєстровані
    _handlers_registered = True
    print("✅ Обробники зареєстровані")