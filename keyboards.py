from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder

# Головне меню
def get_main_keyboard(user_role="user"):
    """Головна клавіатура залежно від ролі користувача"""
    builder = ReplyKeyboardBuilder()
    
    # Основні кнопки
    builder.add(KeyboardButton(text="📝 Додати роботу"))
    builder.add(KeyboardButton(text="📋 Нотатки"))
    builder.add(KeyboardButton(text="👤 Акаунт"))
    
    # Кнопка адміністрування тільки для адмінів
    if user_role == "admin":
        builder.add(KeyboardButton(text="⚙️ Адміністрування"))
    
    # Розташування кнопок (2 в ряд)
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

# Інлайн клавіатура для вибору категорії роботи
def get_categories_keyboard(categories):
    """Інлайн клавіатура з категоріями робіт"""
    builder = InlineKeyboardBuilder()
    
    for category in categories:
        builder.add(InlineKeyboardButton(
            text=category['name'],
            callback_data=f"category_{category['id']}"
        ))
    
    builder.adjust(2)  # 2 кнопки в ряд
    
    return builder.as_markup()

# Інлайн клавіатура для підтвердження
def get_confirm_keyboard():
    """Клавіатура підтвердження дії"""
    builder = InlineKeyboardBuilder()
    
    builder.add(InlineKeyboardButton(
        text="✅ Підтвердити",
        callback_data="confirm"
    ))
    builder.add(InlineKeyboardButton(
        text="❌ Скасувати",
        callback_data="cancel"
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