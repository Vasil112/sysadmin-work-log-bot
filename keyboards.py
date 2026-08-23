from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder

# Головне меню (без адміністрування)
def get_main_keyboard():
    """Головна клавіатура"""
    builder = ReplyKeyboardBuilder()
    
    builder.add(KeyboardButton(text="📝 Додати роботу"))
    builder.add(KeyboardButton(text="👤 Акаунт"))
    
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
        category_id = category['id'] if isinstance(category, dict) else category[0]
        category_name = category['name'] if isinstance(category, dict) else category[1]
        
        builder.add(InlineKeyboardButton(
            text=category_name,
            callback_data=f"category_{category_id}"
        ))
    
    builder.adjust(2)
    return builder.as_markup()

# Клавіатура для пагінації записів робіт
def get_works_pagination_keyboard(current_page: int, total_pages: int):
    """
    Створює клавіатуру для пагінації записів робіт
    
    Args:
        current_page: поточна сторінка (з 0)
        total_pages: загальна кількість сторінок
    """
    builder = InlineKeyboardBuilder()
    
    # Кнопки навігації
    row = []
    
    if current_page > 0:
        row.append(InlineKeyboardButton(
            text="◀️ Назад",
            callback_data=f"works_page_{current_page - 1}"
        ))
    
    row.append(InlineKeyboardButton(
        text=f"📄 {current_page + 1}/{total_pages}",
        callback_data="current_page_info"
    ))
    
    if current_page < total_pages - 1:
        row.append(InlineKeyboardButton(
            text="Вперед ▶️",
            callback_data=f"works_page_{current_page + 1}"
        ))
    
    if row:
        builder.row(*row)
    
    # Кнопка повернення
    builder.add(InlineKeyboardButton(
        text="🔙 Повернутись до меню",
        callback_data="works_back"
    ))
    
    builder.adjust(1)
    return builder.as_markup()