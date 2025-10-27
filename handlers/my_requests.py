from aiogram import Router, F
from aiogram.types import Message
from database.crud import OrderCRUD, UserCRUD
from database.base import db
import pytz

router = Router()

# Московская временная зона
MOSCOW_TZ = pytz.timezone('Europe/Moscow')


def format_moscow_time(dt):
    """Форматирует datetime в московское время"""
    if dt.tzinfo is None:
        dt = MOSCOW_TZ.localize(dt)
    else:
        dt = dt.astimezone(MOSCOW_TZ)
    return dt.strftime('%d.%m.%Y %H:%M')


@router.message(F.text == "📋 Мои заказы")
async def show_my_orders(message: Message):
    async for session in db.get_session():
        user = await UserCRUD.get_or_create_user(
            session=session,
            telegram_id=message.from_user.id
        )

        orders = await OrderCRUD.get_user_orders(session, user.id)

    if not orders:
        await message.answer("📭 У вас пока нет заказов.")
        return

    response = "📋 **Ваши заказы:**\n\n"

    # Русские названия статусов
    status_names = {
        'pending': '⏳ Ожидает обработки',
        'confirmed': '✅ Подтвержден',
        'in_progress': '🔄 В работе',
        'shipped': '🚚 В доставке',
        'delivered': '📦 Доставлен',
        'cancelled': '❌ Отменен'
    }

    for order in orders:
        status_display = status_names.get(order.status, f"❓ {order.status}")

        response += (
            f"📦 **Заказ №{order.id}**\n"
            f"🔧 {order.part_number} - {order.part_name or 'Без названия'}\n"
            f"🚗 VIN: {order.vin}\n"
            f"📅 {format_moscow_time(order.created_at)}\n"
            f"📊 {status_display}\n"
            f"{'-' * 30}\n"
        )

    await message.answer(response, parse_mode="Markdown")