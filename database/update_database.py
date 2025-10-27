import asyncio
from database.base import db
from database.models import Base


async def update_database():
    """Обновляет структуру базы данных"""
    print("🔄 Обновление структуры базы данных...")

    # Инициализируем подключение
    await db.init()

    # Пересоздаем таблицы
    async with db.engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    print("✅ База данных успешно обновлена!")


if __name__ == "__main__":
    asyncio.run(update_database())