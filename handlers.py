from aiogram import types, F, Bot
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import Database
from keyboards import (
    get_main_keyboard, 
    get_account_keyboard, 
    get_categories_keyboard,
    get_photo_skip_keyboard,
    get_works_pagination_keyboard
)
from config import BOT_TOKEN
import os
from datetime import datetime
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

db = Database()
bot = Bot(token=BOT_TOKEN)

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
    waiting_for_photo = State()

# Глобальна змінна для відстеження реєстрації
_handlers_registered = False

# Константи для пагінації
ITEMS_PER_PAGE = 10

# Функція для збереження фото
async def save_photo_locally(file_id: str, work_log_id: int) -> str:
    """Зберігає фото з Telegram в локальну папку"""
    try:
        file = await bot.get_file(file_id)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_extension = file.file_path.split('.')[-1] if '.' in file.file_path else 'jpg'
        file_name = f"work_{work_log_id}_{timestamp}.{file_extension}"
        file_path = os.path.join("photos", file_name)
        
        await bot.download_file(file.file_path, file_path)
        return file_path
    except Exception as e:
        print(f"Помилка при збереженні фото: {e}")
        return None

# Функція для форматування запису роботи (розширена)
def format_work(work, index=None):
    """Форматує запис роботи для відображення з усією доступною інформацією"""
    response = ""
    if index is not None:
        response += f"{index}. "
    
    response += f"📌 {work['title']}\n"
    response += f"📂 Категорія: {work['category_name']}\n"
    response += f"📄 Опис: {work['description'] or 'Немає опису'}\n"
    response += f"⏱️ Час: {work['time_spent']} год.\n"
    response += f"🚗 Кілометраж: {work['distance_km']} км\n"
    if work['rating']:
        response += f"⭐ Рейтинг: {work['rating']}\n"
    
    # Дата виконання або дата створення
    work_date = work['work_date'] or work['created_at']
    response += f"📅 Дата: {work_date[:10] if work_date else 'Невідомо'}"
    
    return response

# Реєстрація всіх обробників
def register_handlers(dp):
    global _handlers_registered
    
    if _handlers_registered:
        print("⚠️ Обробники вже зареєстровані!")
        return
    
    # Команда /start
    @dp.message(Command("start"))
    async def cmd_start(message: types.Message, state: FSMContext):
        user = db.get_user(message.from_user.id)
        
        if user and user['full_name']:
            keyboard = get_main_keyboard()
            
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

    # Обробники реєстрації (без змін)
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
        
        keyboard = get_main_keyboard()
        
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

    # Обробник кнопки "Додати роботу" (без змін)
    @dp.message(F.text == "📝 Додати роботу")
    async def add_work(message: types.Message, state: FSMContext):
        categories = db.get_categories()
        if categories:
            keyboard = get_categories_keyboard(categories)
            await message.answer("Оберіть категорію роботи:", reply_markup=keyboard)
            await state.set_state(WorkLog.waiting_for_category)
        else:
            await message.answer("Немає доступних категорій. Зверніться до адміністратора.")

    # Обробник вибору категорії (без змін)
    @dp.callback_query(WorkLog.waiting_for_category, lambda c: c.data.startswith('category_'))
    async def process_category_selection(callback: types.CallbackQuery, state: FSMContext):
        category_id = int(callback.data.split('_')[1])
        await state.update_data(category_id=category_id)
        
        await callback.message.answer("Введіть заголовок роботи:")
        await state.set_state(WorkLog.waiting_for_title)
        await callback.answer()

    # Обробник заголовка роботи (без змін)
    @dp.message(WorkLog.waiting_for_title)
    async def process_work_title(message: types.Message, state: FSMContext):
        await state.update_data(title=message.text)
        await message.answer("Введіть опис роботи:")
        await state.set_state(WorkLog.waiting_for_description)

    # Обробник опису роботи (без змін)
    @dp.message(WorkLog.waiting_for_description)
    async def process_work_description(message: types.Message, state: FSMContext):
        await state.update_data(description=message.text)
        await message.answer("Введіть витрачений час в годинах (наприклад: 1.5):")
        await state.set_state(WorkLog.waiting_for_time)

    # Обробник часу (без змін)
    @dp.message(WorkLog.waiting_for_time)
    async def process_work_time(message: types.Message, state: FSMContext):
        try:
            time_spent = float(message.text.replace(',', '.'))
            if time_spent <= 0:
                await message.answer("Час повинен бути більше 0. Введіть ще раз:")
                return
            
            await state.update_data(time_spent=time_spent)
            await message.answer("Введіть кілометраж (0 якщо не їздили):")
            await state.set_state(WorkLog.waiting_for_distance)
        except ValueError:
            await message.answer("Будь ласка, введіть число (наприклад: 1.5)!")

    # Обробник кілометражу (без змін)
    @dp.message(WorkLog.waiting_for_distance)
    async def process_work_distance(message: types.Message, state: FSMContext):
        try:
            distance = float(message.text.replace(',', '.'))
            if distance < 0:
                await message.answer("Кілометраж не може бути від'ємним. Введіть ще раз:")
                return
            
            await state.update_data(distance=distance)
            await message.answer(
                "📸 Бажаєте додати фотозвіт?\n"
                "Надішліть фото або натисніть 'Пропустити':",
                reply_markup=get_photo_skip_keyboard()
            )
            await state.set_state(WorkLog.waiting_for_photo)
        except ValueError:
            await message.answer("Будь ласка, введіть число!")

    # Обробник пропуску фото (без змін)
    @dp.message(WorkLog.waiting_for_photo, F.text == "⏭️ Пропустити")
    async def skip_photo(message: types.Message, state: FSMContext):
        await save_work_without_photo(message, state)

    # Обробник отримання фото (без змін)
    @dp.message(WorkLog.waiting_for_photo, F.photo)
    async def process_photo(message: types.Message, state: FSMContext):
        data = await state.get_data()
        
        user = db.get_user(message.from_user.id)
        user_id = user['id'] if user else None
        
        category = db.get_category_by_id(data['category_id'])
        category_name = category['name'] if category else "Невідома"
        
        photo = message.photo[-1]
        photo_id = photo.file_id
        
        work_log_id = db.add_work_log(
            user_id=user_id,
            category_id=data['category_id'],
            title=data['title'],
            description=data['description'],
            time_spent=data['time_spent'],
            distance_km=data['distance']
        )
        
        if work_log_id:
            file_path = await save_photo_locally(photo_id, work_log_id)
            db.add_media_file(
                file_type='photo',
                file_id=photo_id,
                work_log_id=work_log_id,
                file_path=file_path
            )
        
        keyboard = get_main_keyboard()
        
        if work_log_id:
            await message.answer(
                f"✅ Роботу додано!\n\n"
                f"📂 Категорія: {category_name}\n"
                f"📝 Заголовок: {data['title']}\n"
                f"📄 Опис: {data['description']}\n"
                f"⏱️ Час: {data['time_spent']} год.\n"
                f"🚗 Кілометраж: {data['distance']} км\n"
                f"📸 Фото: додано ✅\n\n"
                f"Оберіть наступну дію:",
                reply_markup=keyboard
            )
        else:
            await message.answer(
                "❌ Помилка при збереженні. Спробуйте ще раз.",
                reply_markup=keyboard
            )
        
        await state.clear()

    async def save_work_without_photo(message: types.Message, state: FSMContext):
        data = await state.get_data()
        
        user = db.get_user(message.from_user.id)
        user_id = user['id'] if user else None
        
        category = db.get_category_by_id(data['category_id'])
        category_name = category['name'] if category else "Невідома"
        
        work_log_id = db.add_work_log(
            user_id=user_id,
            category_id=data['category_id'],
            title=data['title'],
            description=data['description'],
            time_spent=data['time_spent'],
            distance_km=data['distance']
        )
        
        keyboard = get_main_keyboard()
        
        if work_log_id:
            await message.answer(
                f"✅ Роботу додано!\n\n"
                f"📂 Категорія: {category_name}\n"
                f"📝 Заголовок: {data['title']}\n"
                f"📄 Опис: {data['description']}\n"
                f"⏱️ Час: {data['time_spent']} год.\n"
                f"🚗 Кілометраж: {data['distance']} км\n"
                f"📸 Фото: не додано\n\n"
                f"Оберіть наступну дію:",
                reply_markup=keyboard
            )
        else:
            await message.answer(
                "❌ Помилка при збереженні. Спробуйте ще раз.",
                reply_markup=keyboard
            )
        
        await state.clear()

    # Обробник кнопки "Акаунт"
    @dp.message(F.text == "👤 Акаунт")
    async def account_menu(message: types.Message):
        keyboard = get_account_keyboard()
        await message.answer("👤 Меню акаунта:", reply_markup=keyboard)

    # Обробник кнопки "Головне меню"
    @dp.message(F.text == "🔙 Головне меню")
    async def back_to_main(message: types.Message, state: FSMContext):
        await state.clear()
        keyboard = get_main_keyboard()
        await message.answer("Головне меню:", reply_markup=keyboard)

    # === ПАГІНАЦІЯ ДЛЯ ЗАПИСІВ РОБІТ ===
    
    @dp.message(F.text == "📝 Мої записи")
    async def my_records(message: types.Message, state: FSMContext):
        user = db.get_user(message.from_user.id)
        if not user:
            await message.answer("❌ Користувача не знайдено.")
            return
        
        # Отримуємо всі записи
        all_works = db.get_user_works(user['id'], limit=1000)
        total_works = len(all_works)
        
        if total_works == 0:
            keyboard = get_account_keyboard()
            await message.answer(
                "📭 У вас ще немає записів.",
                reply_markup=keyboard
            )
            return
        
        # Зберігаємо всі записи в стані для пагінації
        await state.update_data(all_works=all_works, total_works=total_works)
        
        # Показуємо першу сторінку
        await show_works_page(message, state, page=0)

    async def show_works_page(message: types.Message, state: FSMContext, page: int):
        """Показує сторінку записів робіт з повною інформацією та фото"""
        data = await state.get_data()
        all_works = data.get('all_works', [])
        total_works = data.get('total_works', 0)
        
        if not all_works:
            await message.answer("❌ Записи не знайдені.")
            return
        
        start_idx = page * ITEMS_PER_PAGE
        end_idx = min(start_idx + ITEMS_PER_PAGE, total_works)
        page_works = all_works[start_idx:end_idx]
        
        # Надсилаємо кожен запис окремо
        for i, work in enumerate(page_works, start=start_idx + 1):
            # Формуємо текст з усією інформацією
            text = format_work(work, i)
            
            # Отримуємо медіа для цього запису
            media_list = db.get_work_media(work['id'])
            
            if media_list:
                # Беремо перший файл (передбачається, що це фото)
                media = media_list[0]
                file_id = media['file_id']
                try:
                    # Надсилаємо фото з підписом (текстом)
                    await bot.send_photo(
                        chat_id=message.chat.id,
                        photo=file_id,
                        caption=text,
                        parse_mode='HTML'  # можна використовувати для форматування
                    )
                except Exception as e:
                    print(f"Помилка надсилання фото для work {work['id']}: {e}")
                    # Якщо фото не вдалося надіслати, надсилаємо просто текст
                    await message.answer(text)
            else:
                # Якщо фото немає, надсилаємо тільки текст
                await message.answer(text)
        
        # Додаємо навігаційні кнопки, якщо сторінок більше однієї
        total_pages = (total_works + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE
        if total_pages > 1:
            builder = InlineKeyboardBuilder()
            nav_row = []
            if page > 0:
                nav_row.append(InlineKeyboardButton(text="◀️ Назад", callback_data=f"works_page_{page - 1}"))
            nav_row.append(InlineKeyboardButton(text=f"{page + 1}/{total_pages}", callback_data="current_page_info"))
            if page < total_pages - 1:
                nav_row.append(InlineKeyboardButton(text="Вперед ▶️", callback_data=f"works_page_{page + 1}"))
            if nav_row:
                builder.row(*nav_row)
            builder.add(InlineKeyboardButton(text="🔙 Повернутись до меню", callback_data="works_back"))
            await message.answer("📄 Навігація по записах:", reply_markup=builder.as_markup())
        else:
            # Якщо сторінка одна, просто кнопка повернення
            builder = InlineKeyboardBuilder()
            builder.add(InlineKeyboardButton(text="🔙 Повернутись до меню", callback_data="works_back"))
            await message.answer("📄 Всі записи показано.", reply_markup=builder.as_markup())

    @dp.callback_query(lambda c: c.data.startswith('works_'))
    async def works_pagination_callback(callback: types.CallbackQuery, state: FSMContext):
        action = callback.data.split('_')[1]
        
        if action == 'page':
            page = int(callback.data.split('_')[2])
            # Отримуємо поточні дані зі стану
            data = await state.get_data()
            all_works = data.get('all_works', [])
            total_works = data.get('total_works', 0)
            
            if not all_works:
                await callback.message.answer("❌ Записи не знайдені.")
                await callback.answer()
                return
            
            # Показуємо нову сторінку
            await show_works_page(callback.message, state, page)
            
        elif action == 'back':
            keyboard = get_account_keyboard()
            await callback.message.answer("👤 Меню акаунта:", reply_markup=keyboard)
            await state.clear()
        
        await callback.answer()

    # === ІНШІ ОБРОБНИКИ ===
    
    # Обробник редагування профілю
    @dp.message(F.text == "✏️ Редагувати профіль")
    async def edit_profile(message: types.Message, state: FSMContext):
        await message.answer(
            "✏️ Редагування профілю.\n"
            "Введіть нове ПІБ (або надішліть /skip щоб пропустити):"
        )
        await state.set_state(Registration.waiting_for_full_name)

    # Обробники для статистики
    @dp.message(F.text == "📊 Моя статистика")
    async def my_statistics(message: types.Message):
        user = db.get_user(message.from_user.id)
        if user:
            works = db.get_user_works(user['id'], limit=1000)
            if works:
                total_works = len(works)
                total_time = sum(w['time_spent'] for w in works)
                total_distance = sum(w['distance_km'] for w in works)
                
                await message.answer(
                    f"📊 Ваша статистика:\n\n"
                    f"📝 Всього робіт: {total_works}\n"
                    f"⏱️ Загальний час: {total_time:.1f} год.\n"
                    f"🚗 Загальний кілометраж: {total_distance:.1f} км\n"
                    f"📅 Середній час на роботу: {total_time/total_works:.1f} год."
                )
            else:
                await message.answer("📭 У вас ще немає записів для статистики.")

    # Обробник для інших callback
    @dp.callback_query(lambda c: c.data == "current_page_info")
    async def current_page_info(callback: types.CallbackQuery):
        await callback.answer("Поточна сторінка")
    
    @dp.callback_query(lambda c: c.data == "works_back")
    async def back_from_works_pagination(callback: types.CallbackQuery, state: FSMContext):
        keyboard = get_account_keyboard()
        await callback.message.answer("👤 Меню акаунта:", reply_markup=keyboard)
        await state.clear()
        await callback.answer()
    
    _handlers_registered = True
    print("✅ Обробники зареєстровані")