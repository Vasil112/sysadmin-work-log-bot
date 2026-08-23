from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder

# Головне меню
def get_main_keyboard(user_role="user"):
    """Головна клавіатура залежно від ролі користувача"""
    builder = ReplyKeyboardBuilder()
    
    builder.add(KeyboardButton(text="📝 Додати роботу"))
    builder.add(KeyboardButton(text="📋 Нотатки"))
    builder.add(KeyboardButton(text="👤 Акаунт"))
    
    if user_role == "admin":
        builder.add(KeyboardButton(text="⚙️ Адміністрування"))
    
    builder.adjust(2)
    
    return builder.as_markup(resize_keyboard=True)

# Меню акаунта
def get_account_keyboard():
    """Клавіатура акаунта"""
    builder = ReplyKeyboardBuilder()
    
    builder.add(KeyboardButton(text="📊 Моя статистика"))
    builder.add(KeyboardButton(text="📝 Мої записи"))
    builder.add(KeyboardButton(text="✏️ Редагувати профіль"))
    builder.add(KeyboardButton(text="🔙 Головне меню"))
    
    builder.adjust(2)
    
    return builder.as_markup(resize_keyboard=True)

# Меню нотаток
def get_notes_keyboard():
    """Клавіатура нотаток"""
    builder = ReplyKeyboardBuilder()
    
    builder.add(KeyboardButton(text="➕ Додати нотатку"))
    builder.add(KeyboardButton(text="📖 Мої нотатки"))
    builder.add(KeyboardButton(text="🔙 Головне меню"))
    
    builder.adjust(2)
    
    return builder.as_markup(resize_keyboard=True)

# Клавіатура для роботи з нотаткою
def get_note_actions_keyboard():
    """Клавіатура дій з нотаткою"""
    builder = ReplyKeyboardBuilder()
    
    builder.add(KeyboardButton(text="🔗 Прикріпити до роботи"))
    builder.add(KeyboardButton(text="🎤 Додати голосове"))
    builder.add(KeyboardButton(text="💾 Зберегти нотатку"))
    builder.add(KeyboardButton(text="🔙 Назад"))
    
    builder.adjust(2)
    
    return builder.as_markup(resize_keyboard=True)

# Клавіатура для вибору роботи (інлайн)
def get_works_for_attach_keyboard(works):
    """Клавіатура вибору роботи для прикріплення"""
    builder = InlineKeyboardBuilder()
    
    for work in works:
        # Перевіряємо чи є ключі в словнику
        work_id = work['id'] if isinstance(work, dict) else work[0]
        work_title = work['title'] if isinstance(work, dict) else work[3]
        
        builder.add(InlineKeyboardButton(
            text=f"📌 {work_title[:30]}",
            callback_data=f"attach_work_{work_id}"
        ))
    
    builder.add(InlineKeyboardButton(
        text="❌ Скасувати",
        callback_data="cancel_attach"
    ))
    
    builder.adjust(1)
    
    return builder.as_markup()

# Клавіатура для пропуску фото
def get_photo_skip_keyboard():
    """Клавіатура з кнопкою пропуску фото"""
    builder = ReplyKeyboardBuilder()
    
    builder.add(KeyboardButton(text="⏭️ Пропустити"))
    
    return builder.as_markup(resize_keyboard=True)

# Інлайн клавіатура для вибору категорії роботи
def get_categories_keyboard(categories):
    """Інлайн клавіатура з категоріями робіт"""
    builder = InlineKeyboardBuilder()
    
    for category in categories:
        # Перевіряємо чи є ключі в словнику
        category_id = category['id'] if isinstance(category, dict) else category[0]
        category_name = category['name'] if isinstance(category, dict) else category[1]
        
        builder.add(InlineKeyboardButton(
            text=category_name,
            callback_data=f"category_{category_id}"
        ))
    
    builder.adjust(2)
    
    return builder.as_markup()

# Адмін меню
def get_admin_keyboard():
    """Клавіатура адміністрування"""
    builder = ReplyKeyboardBuilder()
    
    builder.add(KeyboardButton(text="📂 Категорії робіт"))
    builder.add(KeyboardButton(text="👥 Користувачі"))
    builder.add(KeyboardButton(text="📊 Загальна статистика"))
    builder.add(KeyboardButton(text="🔙 Головне меню"))
    
    builder.adjust(2)
    
    return builder.as_markup(resize_keyboard=True)

# Інлайн клавіатура для управління категоріями
def get_category_management_keyboard():
    """Клавіатура управління категоріями"""
    builder = InlineKeyboardBuilder()
    
    builder.add(InlineKeyboardButton(
        text="➕ Додати категорію",
        callback_data="add_category"
    ))
    builder.add(InlineKeyboardButton(
        text="📋 Список категорій",
        callback_data="list_categories"
    ))
    builder.add(InlineKeyboardButton(
        text="🗑️ Видалити категорію",
        callback_data="delete_category"
    ))
    
    builder.adjust(1)
    
    return builder.as_markup()