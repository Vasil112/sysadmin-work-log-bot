from aiogram import types, F, Bot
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
    get_category_management_keyboard,
    get_photo_skip_keyboard,
    get_note_actions_keyboard,
    get_works_for_attach_keyboard
)
from config import ADMIN_IDS, BOT_TOKEN
import os
from datetime import datetime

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

# Стани для нотаток
class Note(StatesGroup):
    waiting_for_text = State()
    waiting_for_action = State()
    waiting_for_voice = State()
    waiting_for_work_attach = State()
    waiting_for_edit_text = State()

# Перевірка ролі користувача
def is_admin(user_id):
    return user_id in ADMIN_IDS

# Глобальна змінна для відстеження реєстрації
_handlers_registered = False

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

# Функція для збереження голосового повідомлення
async def save_voice_locally(file_id: str, note_id: int) -> str:
    """Зберігає голосове повідомлення в локальну папку"""
    try:
        file = await bot.get_file(file_id)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_extension = file.file_path.split('.')[-1] if '.' in file.file_path else 'ogg'
        file_name = f"note_{note_id}_{timestamp}.{file_extension}"
        file_path = os.path.join("media", file_name)
        
        await bot.download_file(file.file_path, file_path)
        return file_path
    except Exception as e:
        print(f"Помилка при збереженні голосового: {e}")
        return None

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
    @dp.callback_query(WorkLog.waiting_for_category, lambda c: c.data.startswith('category_'))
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
        await message.answer("Введіть витрачений час в годинах (наприклад: 1.5):")
        await state.set_state(WorkLog.waiting_for_time)

    # Обробник часу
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

    # Обробник кілометражу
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

    # Обробник пропуску фото
    @dp.message(WorkLog.waiting_for_photo, F.text == "⏭️ Пропустити")
    async def skip_photo(message: types.Message, state: FSMContext):
        await save_work_without_photo(message, state)

    # Обробник отримання фото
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
                work_log_id=work_log_id,
                file_type='photo',
                file_id=photo_id,
                file_path=file_path
            )
        
        user_role = "admin" if is_admin(message.from_user.id) else "user"
        keyboard = get_main_keyboard(user_role)
        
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
        
        user_role = "admin" if is_admin(message.from_user.id) else "user"
        keyboard = get_main_keyboard(user_role)
        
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

    # Обробник кнопки "Нотатки"
    @dp.message(F.text == "📋 Нотатки")
    async def notes_menu(message: types.Message, state: FSMContext):
        await state.clear()  # Очищаємо стан при вході в меню нотаток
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
    async def back_to_main(message: types.Message, state: FSMContext):
        await state.clear()
        user_role = "admin" if is_admin(message.from_user.id) else "user"
        keyboard = get_main_keyboard(user_role)
        await message.answer("Головне меню:", reply_markup=keyboard)

    # === ОБРОБНИКИ ДЛЯ НОТАТОК ===
    
    @dp.message(F.text == "➕ Додати нотатку")
    async def add_note_start(message: types.Message, state: FSMContext):
        await message.answer(
            "📝 Введіть текст нотатки:\n"
            "(Ви також можете надіслати голосове повідомлення)"
        )
        await state.set_state(Note.waiting_for_text)

    @dp.message(Note.waiting_for_text, F.text)
    async def process_note_text(message: types.Message, state: FSMContext):
        await state.update_data(note_text=message.text)
        keyboard = get_note_actions_keyboard()
        await message.answer(
            "✅ Текст нотатки збережено.\n"
            "Оберіть дію:",
            reply_markup=keyboard
        )
        await state.set_state(Note.waiting_for_action)

    @dp.message(Note.waiting_for_text, F.voice)
    async def process_note_voice(message: types.Message, state: FSMContext):
        # Зберігаємо голосове повідомлення як нотатку
        user = db.get_user(message.from_user.id)
        voice = message.voice
        
        # Створюємо нотатку з текстом "Голосова нотатка"
        note_id = db.add_note(
            user_id=user['id'],
            text="🎤 Голосова нотатка"
        )
        
        if note_id:
            file_path = await save_voice_locally(voice.file_id, note_id)
            db.add_media_file(
                note_id=note_id,
                file_type='voice',
                file_id=voice.file_id,
                file_path=file_path
            )
            
            user_role = "admin" if is_admin(message.from_user.id) else "user"
            keyboard = get_main_keyboard(user_role)
            
            await message.answer(
                f"✅ Голосову нотатку збережено!",
                reply_markup=keyboard
            )
        else:
            await message.answer("❌ Помилка при збереженні голосової нотатки.")
        
        await state.clear()

    @dp.message(Note.waiting_for_action, F.text == "🔗 Прикріпити до роботи")
    async def attach_note_to_work(message: types.Message, state: FSMContext):
        user = db.get_user(message.from_user.id)
        if user:
            works = db.get_user_works(user['id'], limit=10)
            if works:
                keyboard = get_works_for_attach_keyboard(works)
                await message.answer(
                    "Оберіть роботу для прикріплення:",
                    reply_markup=keyboard
                )
                await state.set_state(Note.waiting_for_work_attach)
            else:
                await message.answer(
                    "❌ У вас ще немає робіт для прикріплення.\n"
                    "Спочатку додайте роботу."
                )

    @dp.callback_query(Note.waiting_for_work_attach, lambda c: c.data.startswith('attach_work_'))
    async def process_attach_work(callback: types.CallbackQuery, state: FSMContext):
        work_id = int(callback.data.split('_')[2])
        data = await state.get_data()
        
        # Перевіряємо чи є текст нотатки
        if 'note_text' not in data:
            await callback.message.answer("❌ Текст нотатки не знайдено. Спробуйте ще раз.")
            await state.clear()
            await callback.answer()
            return
        
        # Зберігаємо нотатку з прив'язкою до роботи
        user = db.get_user(callback.from_user.id)
        note_id = db.add_note(
            user_id=user['id'],
            text=data['note_text'],
            work_log_id=work_id
        )
        
        if note_id:
            user_role = "admin" if is_admin(callback.from_user.id) else "user"
            keyboard = get_main_keyboard(user_role)
            
            await callback.message.answer(
                f"✅ Нотатку успішно прикріплено до роботи!",
                reply_markup=keyboard
            )
        else:
            await callback.message.answer("❌ Помилка при збереженні нотатки.")
        
        await state.clear()
        await callback.answer()

    @dp.message(Note.waiting_for_action, F.text == "🎤 Додати голосове")
    async def add_voice_to_note(message: types.Message, state: FSMContext):
        await message.answer(
            "🎤 Надішліть голосове повідомлення для цієї нотатки:"
        )
        await state.set_state(Note.waiting_for_voice)

    @dp.message(Note.waiting_for_voice, F.voice)
    async def process_voice_for_note(message: types.Message, state: FSMContext):
        data = await state.get_data()
        
        if 'note_text' not in data:
            await message.answer("❌ Текст нотатки не знайдено. Почніть спочатку.")
            await state.clear()
            return
        
        user = db.get_user(message.from_user.id)
        voice = message.voice
        
        # Зберігаємо нотатку з текстом
        note_id = db.add_note(
            user_id=user['id'],
            text=data['note_text']
        )
        
        if note_id:
            # Зберігаємо голосове повідомлення
            file_path = await save_voice_locally(voice.file_id, note_id)
            db.add_media_file(
                note_id=note_id,
                file_type='voice',
                file_id=voice.file_id,
                file_path=file_path
            )
            
            user_role = "admin" if is_admin(message.from_user.id) else "user"
            keyboard = get_main_keyboard(user_role)
            
            await message.answer(
                f"✅ Нотатку з голосовим повідомленням збережено!",
                reply_markup=keyboard
            )
        else:
            await message.answer("❌ Помилка при збереженні нотатки.")
        
        await state.clear()

    @dp.message(Note.waiting_for_action, F.text == "💾 Зберегти нотатку")
    async def save_note_only(message: types.Message, state: FSMContext):
        data = await state.get_data()
        
        if 'note_text' not in data:
            await message.answer("❌ Текст нотатки не знайдено. Почніть спочатку.")
            await state.clear()
            return
        
        user = db.get_user(message.from_user.id)
        note_id = db.add_note(
            user_id=user['id'],
            text=data['note_text']
        )
        
        user_role = "admin" if is_admin(message.from_user.id) else "user"
        keyboard = get_main_keyboard(user_role)
        
        if note_id:
            await message.answer(
                f"✅ Нотатку збережено!",
                reply_markup=keyboard
            )
        else:
            await message.answer(
                "❌ Помилка при збереженні нотатки.",
                reply_markup=keyboard
            )
        
        await state.clear()

    @dp.message(Note.waiting_for_action, F.text == "🔙 Назад")
    async def back_to_notes_from_action(message: types.Message, state: FSMContext):
        keyboard = get_notes_keyboard()
        await message.answer("📋 Меню нотаток:", reply_markup=keyboard)
        await state.clear()

    # Обробник скасування прикріплення
    @dp.callback_query(lambda c: c.data == "cancel_attach")
    async def cancel_attach(callback: types.CallbackQuery, state: FSMContext):
        keyboard = get_note_actions_keyboard()
        await callback.message.answer("❌ Прикріплення скасовано.", reply_markup=keyboard)
        await state.set_state(Note.waiting_for_action)
        await callback.answer()

    # Обробник перегляду нотаток
    @dp.message(F.text == "📖 Мої нотатки")
    async def my_notes(message: types.Message):
        user = db.get_user(message.from_user.id)
        if user:
            notes = db.get_user_notes(user['id'])
            if notes:
                response = "📖 Ваші нотатки:\n\n"
                for i, note in enumerate(notes[:10], 1):
                    # Отримуємо медіа для нотатки
                    media = db.get_note_media(note['id'])
                    has_voice = any(m['file_type'] == 'voice' for m in media) if media else False
                    
                    response += f"{i}. "
                    if note['text']:
                        response += f"📝 {note['text'][:50]}"
                    elif has_voice:
                        response += "🎤 Голосова нотатка"
                    else:
                        response += "📝 (пуста нотатка)"
                    
                    if note['work_title']:
                        response += f"\n   🔗 Прикріплена до: {note['work_title'][:30]}"
                    response += f"\n   📅 {note['created_at'][:10]}\n\n"
                
                # Додаємо кнопку для повернення
                keyboard = get_notes_keyboard()
                await message.answer(response, reply_markup=keyboard)
            else:
                keyboard = get_notes_keyboard()
                await message.answer(
                    "📭 У вас ще немає нотаток.",
                    reply_markup=keyboard
                )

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
            works = db.get_user_works(user['id'], limit=100)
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

    @dp.message(F.text == "📝 Мої записи")
    async def my_records(message: types.Message):
        user = db.get_user(message.from_user.id)
        if user:
            works = db.get_user_works(user['id'], limit=10)
            if works:
                response = "📝 Ваші останні записи:\n\n"
                for i, work in enumerate(works, 1):
                    response += f"{i}. 📌 {work['title']}\n"
                    response += f"   📂 {work['category_name']}\n"
                    response += f"   ⏱️ {work['time_spent']} год.\n"
                    response += f"   📅 {work['created_at'][:10]}\n\n"
                
                keyboard = get_account_keyboard()
                await message.answer(response, reply_markup=keyboard)
            else:
                keyboard = get_account_keyboard()
                await message.answer(
                    "📭 У вас ще немає записів.",
                    reply_markup=keyboard
                )

    # Обробники для адміністрування
    @dp.message(F.text == "📂 Категорії робіт")
    async def manage_categories(message: types.Message):
        if is_admin(message.from_user.id):
            keyboard = get_category_management_keyboard()
            await message.answer("📂 Управління категоріями:", reply_markup=keyboard)

    @dp.message(F.text == "👥 Користувачі")
    async def manage_users(message: types.Message):
        if is_admin(message.from_user.id):
            await message.answer("👥 Список користувачів буде тут")

    @dp.message(F.text == "📊 Загальна статистика")
    async def admin_statistics(message: types.Message):
        if is_admin(message.from_user.id):
            await message.answer("📊 Загальна статистика буде тут")

    # Обробник для будь-яких інших повідомлень в стані очікування тексту нотатки
    @dp.message(Note.waiting_for_text)
    async def handle_unknown_in_note_state(message: types.Message, state: FSMContext):
        await message.answer(
            "❌ Будь ласка, надішліть текст нотатки або голосове повідомлення.\n"
            "Або натисніть '🔙 Назад' для виходу."
        )
    
    _handlers_registered = True
    print("✅ Обробники зареєстровані")