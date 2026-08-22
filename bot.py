import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from config import BOT_TOKEN
from database import Database

# Ініціалізація
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
db = Database()

# Створюємо таблиці при запуску
db.create_tables()

# Стани для реєстрації
class Registration(StatesGroup):
    waiting_for_full_name = State()
    waiting_for_phone = State()
    waiting_for_email = State()
    waiting_for_position = State()

# Обробник команди /start
@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    user = db.get_user(message.from_user.id)
    
    if user and user['full_name']:
        await message.answer(f"З поверненням, {user['full_name']}!")
    else:
        # Реєструємо користувача
        db.add_user(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name
        )
        
        await message.answer("👋 Вітаю! Давайте заповнимо ваш профіль.")
        await message.answer("Введіть ваше ПІБ:")
        await state.set_state(Registration.waiting_for_full_name)

# Обробник введення ПІБ
@dp.message(Registration.waiting_for_full_name)
async def process_full_name(message: types.Message, state: FSMContext):
    await state.update_data(full_name=message.text)
    await message.answer("Введіть номер телефону:")
    await state.set_state(Registration.waiting_for_phone)

# Обробник введення телефону
@dp.message(Registration.waiting_for_phone)
async def process_phone(message: types.Message, state: FSMContext):
    await state.update_data(phone=message.text)
    await message.answer("Введіть електронну пошту:")
    await state.set_state(Registration.waiting_for_email)

# Обробник введення email
@dp.message(Registration.waiting_for_email)
async def process_email(message: types.Message, state: FSMContext):
    await state.update_data(email=message.text)
    await message.answer("Введіть вашу посаду:")
    await state.set_state(Registration.waiting_for_position)

# Обробник введення посади
@dp.message(Registration.waiting_for_position)
async def process_position(message: types.Message, state: FSMContext):
    data = await state.get_data()
    
    # Зберігаємо всі дані
    db.update_user_profile(
        telegram_id=message.from_user.id,
        full_name=data['full_name'],
        phone=data['phone'],
        email=data['email'],
        position=message.text
    )
    
    await message.answer("✅ Профіль успішно створено!")
    await message.answer(
        f"📋 Ваш профіль:\n"
        f"👤 ПІБ: {data['full_name']}\n"
        f"📞 Телефон: {data['phone']}\n"
        f"📧 Email: {data['email']}\n"
        f"💼 Посада: {message.text}"
    )
    
    await state.clear()

# Головна функція
async def main():
    print("🤖 Бот запущено!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())