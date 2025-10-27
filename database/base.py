from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from config.config import config
from .models import Base


class Database:
    def __init__(self):
        self.engine = None
        self.async_session = None

    async def init(self):
        # Убедимся, что используем async драйвер
        db_url = config.DATABASE_URL

        # Проверяем, что URL содержит asyncpg
        if not db_url.startswith('postgresql+asyncpg://'):
            raise ValueError(
                "Для асинхронной работы требуется postgresql+asyncpg:// URL. "
                f"Текущий URL: {db_url}"
            )

        self.engine = create_async_engine(
            db_url,
            echo=True,
            pool_pre_ping=True,  # Проверка соединения перед использованием
            pool_recycle=300,  # Переподключение каждые 5 минут
        )

        self.async_session = sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )

        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def get_session(self) -> AsyncSession:
        async with self.async_session() as session:
            yield session


db = Database()