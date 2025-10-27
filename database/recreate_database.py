import asyncio
from database.base import db
from database.models import Base


async def recreate_database():
    """Пересоздает все таблицы в базе данных"""
    print("🔄 Пересоздание базы данных...")

    # Инициализируем подключение
    await db.init()

    # Пересоздаем таблицы
    async with db.engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    print("✅ База данных успешно пересоздана!")
    print("📊 Созданные таблицы:")
    print("   - users")
    print("   - orders")


if __name__ == "__main__":
    asyncio.run(recreate_database())