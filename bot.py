import asyncio
import os
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from config import BOT_TOKEN
from database import Database
from handlers import register_handlers

# Налаштування логування
logging.basicConfig(level=logging.INFO)

# Ініціалізація
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
db = Database()

# Створюємо таблиці при запуску
db.create_tables()

# Створюємо папки для медіа
os.makedirs("photos", exist_ok=True)
os.makedirs("media", exist_ok=True)

# Реєструємо всі обробники
register_handlers(dp)

# Головна функція
async def main():
    print("🤖 Бот запущено!")
    print("📁 Папки для медіа створено")
    
    # Видаляємо webhook перед polling
    await bot.delete_webhook(drop_pending_updates=True)
    
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())