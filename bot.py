import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from config.config import config
from database.base import db
from middleware.admin_middleware import AdminMiddleware

# Импортируем роутеры
from handlers.start import router as start_router
from handlers.registration import router as registration_router
from handlers.order import router as order_router
from handlers.my_requests import router as my_requests_router
from handlers.profile import router as profile_router
from handlers.help import router as help_router
from handlers.admin_improved import router as admin_improved_router
from handlers.admin_callbacks import router as admin_callbacks_router

logging.basicConfig(level=logging.INFO)


async def main():
    # Инициализация базы данных
    await db.init()

    # Инициализация бота и диспетчера
    bot = Bot(token=config.BOT_TOKEN)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    # Добавляем middleware
    dp.message.outer_middleware(AdminMiddleware())
    dp.callback_query.outer_middleware(AdminMiddleware())

    # Регистрация роутеров
    dp.include_router(start_router)
    dp.include_router(registration_router)
    dp.include_router(order_router)
    dp.include_router(my_requests_router)
    dp.include_router(profile_router)
    dp.include_router(admin_improved_router)
    dp.include_router(admin_callbacks_router)
    dp.include_router(help_router)

    print("✅ Бот запускается...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())