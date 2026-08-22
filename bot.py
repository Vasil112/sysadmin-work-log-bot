import asyncio
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from config import BOT_TOKEN
from database import Database
from handlers import register_handlers

# Ініціалізація
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
db = Database()

# Створюємо таблиці при запуску
db.create_tables()

# Реєструємо всі обробники
register_handlers(dp)

# Головна функція
async def main():
    print("🤖 Бот запущено!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())