from aiogram import Bot
from database.base import db
from database.models import Order, User
from sqlalchemy import select
from config.config import config
from utils.bot_utils import send_message, safe_close_bot


async def notify_manager(order_id: int, bot: Bot):
    """Уведомление менеджера о новом заказе"""
    try:
        async for session in db.get_session():
            # Получаем полную информацию о заказе
            result = await session.execute(
                select(Order, User)
                .join(User, Order.user_id == User.id)
                .where(Order.id == order_id)
            )
            order_with_user = result.first()

            if not order_with_user:
                print(f"❌ Заказ {order_id} не найден")
                return False

            order, user = order_with_user

            # Форматируем сообщение для менеджера
            manager_message = (
                "🆕 **НОВЫЙ ЗАКАЗ!**\n\n"
                f"📋 **Заказ №{order.id}**\n"
                f"👤 **Клиент:** {user.first_name or 'Не указано'} {user.last_name or ''}\n"
                f"📱 **Username:** @{user.username or 'нет'}\n"
                f"🆔 **TG ID:** {user.telegram_id}\n\n"
            )

            # Контактные данные
            if order.customer_phone:
                manager_message += f"📞 **Телефон:** {order.customer_phone}\n"
            else:
                manager_message += "📞 **Телефон:** ❌ НЕ УКАЗАН\n"

            # Данные автомобиля
            manager_message += (
                f"\n🚗 **Автомобиль:**\n"
                f"• Модель: {order.car_model or 'Не указана'}\n"
                f"• Год: {order.car_year or 'Не указан'}\n"
                f"• VIN: {order.vin}\n\n"
            )

            # Данные запчасти
            manager_message += (
                f"🔧 **Запчасть:**\n"
                f"• Наименование: {order.part_name or 'Не указано'}\n"
                f"• Артикул: {order.part_number or 'Не указан'}\n"
                f"• Количество: {order.quantity}\n\n"
            )

            # Адрес и комментарий
            manager_message += (
                f"📍 **Адрес доставки:** {order.delivery_address or 'Не указан'}\n"
                f"💬 **Комментарий:** {order.customer_notes or 'Отсутствует'}\n\n"
                f"🕒 **Время заказа:** {order.created_at.strftime('%d.%m.%Y %H:%M')}"
            )

            # Отправляем сообщение менеджеру
            success = await send_message(bot, config.ADMIN_ID, manager_message, parse_mode="Markdown")

            if success:
                print(f"✅ Уведомление менеджеру отправлено для заказа {order_id}")
            else:
                print(f"❌ Не удалось отправить уведомление менеджеру для заказа {order_id}")

            return success

    except Exception as e:
        print(f"❌ Ошибка в notify_manager: {e}")
        return False