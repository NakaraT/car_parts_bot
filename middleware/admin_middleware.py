from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery
from typing import Callable, Dict, Any, Awaitable
from database.crud import UserCRUD
from database.base import db
from config.config import config


class AdminMiddleware(BaseMiddleware):
    async def __call__(
            self,
            handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
            event: Message | CallbackQuery,
            data: Dict[str, Any]
    ) -> Any:
        user_id = event.from_user.id

        # Проверяем, является ли пользователь главным админом из .env
        if user_id == config.ADMIN_ID:
            data['is_admin'] = True
            return await handler(event, data)

        # Проверяем в базе данных
        async for session in db.get_session():
            user = await UserCRUD.get_or_create_user(
                session=session,
                telegram_id=user_id,
                username=event.from_user.username,
                first_name=event.from_user.first_name,
                last_name=event.from_user.last_name
            )

            if user and user.is_admin:
                data['is_admin'] = True
                return await handler(event, data)

        data['is_admin'] = False

        # Если это админская команда, но пользователь не админ
        if isinstance(event, Message) and event.text and event.text.startswith('/admin'):
            await event.answer("❌ Эта команда только для администраторов")
            return

        return await handler(event, data)