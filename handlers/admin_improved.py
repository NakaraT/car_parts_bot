from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from datetime import datetime, timedelta

from database.models import Order, User
from utils.states import AdminState
from database.crud import OrderCRUD, UserCRUD
from database.base import db
from keyboards.admin_improved import (
    get_admin_main_menu_improved,
    get_admin_stats_keyboard,
    get_admin_orders_filter_keyboard,
    get_order_actions_improved,
    get_admin_users_keyboard,
    get_admin_settings_keyboard,
    get_pagination_keyboard,
    get_quick_actions_keyboard,
    get_admin_back_keyboard_improved
)
from config.config import config
from sqlalchemy import select, func, desc
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton

from utils.notify_customer import notify_customer_status_change, notify_customer_manager_notes

router = Router()

# Статусы заказов
STATUSES = {
    'pending': {'emoji': '⏳', 'name': 'Ожидает обработки', 'action': 'Ожидание'},
    'confirmed': {'emoji': '✅', 'name': 'Подтвержден', 'action': 'Подтвердить'},
    'in_progress': {'emoji': '🔄', 'name': 'В работе', 'action': 'В работу'},
    'shipped': {'emoji': '🚚', 'name': 'В доставке', 'action': 'В доставку'},
    'delivered': {'emoji': '📦', 'name': 'Доставлен', 'action': 'Завершить'},
    'cancelled': {'emoji': '❌', 'name': 'Отменен', 'action': 'Отменить'}
}


@router.message(Command("admin"))
async def admin_command(message: Message, state: FSMContext, is_admin: bool):
    """Улучшенная команда для входа в админ-панель"""
    if not is_admin:
        await message.answer("❌ У вас нет прав администратора")
        return

    # Получаем данные для дашборда
    dashboard_data = await get_dashboard_data()

    dashboard_text = (
        "👑 **Панель администратора**\n\n"
        "📊 **Быстрая статистика:**\n"
        f"• 📈 Заказов сегодня: {dashboard_data['today_orders']}\n"
        f"• ⏳ Ожидают обработки: {dashboard_data['pending_orders']}\n"
        f"• 🚚 В доставке: {dashboard_data['shipping_orders']}\n"
        f"• 👤 Новых пользователей: {dashboard_data['new_users_today']}\n\n"
        "Выберите действие:"
    )

    await message.answer(dashboard_text, reply_markup=get_admin_main_menu_improved())
    await state.set_state(AdminState.main_menu)


async def get_dashboard_data():
    """Получает данные для дашборда"""
    async for session in db.get_session():
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

        # Заказы за сегодня
        today_orders = await session.execute(
            select(func.count(Order.id)).where(Order.created_at >= today_start)
        )
        today_orders_count = today_orders.scalar() or 0

        # Ожидающие обработки
        pending_orders = await session.execute(
            select(func.count(Order.id)).where(Order.status == 'pending')
        )
        pending_orders_count = pending_orders.scalar() or 0

        # В доставке
        shipping_orders = await session.execute(
            select(func.count(Order.id)).where(Order.status == 'shipped')
        )
        shipping_orders_count = shipping_orders.scalar() or 0

        # Новые пользователи за сегодня
        new_users_today = await session.execute(
            select(func.count(User.id)).where(User.registration_date >= today_start)
        )
        new_users_today_count = new_users_today.scalar() or 0

    return {
        'today_orders': today_orders_count,
        'pending_orders': pending_orders_count,
        'shipping_orders': shipping_orders_count,
        'new_users_today': new_users_today_count
    }


@router.message(AdminState.main_menu, F.text == "📊 Статистика")
async def admin_stats_improved(message: Message):
    """Расширенная статистика"""
    async for session in db.get_session():
        stats = await OrderCRUD.get_orders_stats(session)
        user_stats = await get_user_stats(session)

    stats_text = (
        "📊 **Расширенная статистика**\n\n"
        f"📈 **Заказы:**\n"
        f"• Всего: {stats['total_orders']}\n"
        f"• За неделю: {stats['recent_orders']}\n\n"
        f"👥 **Пользователи:**\n"
        f"• Всего: {user_stats['total_users']}\n"
        f"• С заказами: {user_stats['users_with_orders']}\n"
        f"• Конверсия: {user_stats['conversion_rate']}%\n\n"
    )

    if stats['status_counts']:
        stats_text += "**📊 По статусам:**\n"
        for status, count in stats['status_counts'].items():
            status_data = STATUSES.get(status, {'emoji': '❓', 'name': status})
            stats_text += f"{status_data['emoji']} {status_data['name']}: {count}\n"

    await message.answer(stats_text, reply_markup=get_admin_stats_keyboard())


async def get_user_stats(session):
    """Получает статистику по пользователям"""
    total_users = await session.execute(select(func.count(User.id)))
    total_users_count = total_users.scalar() or 0

    users_with_orders = await session.execute(
        select(func.count(func.distinct(Order.user_id)))
    )
    users_with_orders_count = users_with_orders.scalar() or 0

    conversion_rate = round((users_with_orders_count / total_users_count * 100), 2) if total_users_count > 0 else 0

    return {
        'total_users': total_users_count,
        'users_with_orders': users_with_orders_count,
        'conversion_rate': conversion_rate
    }


@router.message(AdminState.main_menu, F.text == "📋 Активные заказы")
async def admin_active_orders(message: Message, state: FSMContext):
    """Активные заказы (все кроме завершенных и отмененных)"""
    await show_orders_improved(message, state, status_filter=['pending', 'confirmed', 'in_progress', 'shipped'])


@router.message(AdminState.main_menu, F.text == "⏳ Новые заказы")
async def admin_new_orders(message: Message, state: FSMContext):
    """Новые заказы (ожидают обработки)"""
    await show_orders_improved(message, state, status_filter=['pending'])


@router.message(AdminState.main_menu, F.text == "🚚 В доставке")
async def admin_shipping_orders(message: Message, state: FSMContext):
    """Заказы в доставке"""
    await show_orders_improved(message, state, status_filter=['shipped'])


@router.message(AdminState.main_menu, F.text == "👥 Пользователи")
async def admin_users(message: Message):
    """Управление пользователями"""
    async for session in db.get_session():
        user_stats = await get_user_stats(session)

    users_text = (
        "👥 **Управление пользователями**\n\n"
        f"📊 **Статистика:**\n"
        f"• Всего пользователей: {user_stats['total_users']}\n"
        f"• Сделали заказы: {user_stats['users_with_orders']}\n"
        f"• Конверсия: {user_stats['conversion_rate']}%\n\n"
        "Выберите действие:"
    )

    await message.answer(users_text, reply_markup=get_admin_users_keyboard())


@router.message(AdminState.main_menu, F.text == "⚙️ Настройки")
async def admin_settings(message: Message):
    """Настройки админ-панели"""
    settings_text = (
        "⚙️ **Настройки админ-панели**\n\n"
        "• 🔔 Уведомления о новых заказах\n"
        "• 📱 Контактная информация\n"
        "• 📊 Автоматическая статистика\n"
        "• ⚙️ Основные настройки\n\n"
        "Выберите раздел для настройки:"
    )
    await message.answer(settings_text, reply_markup=get_admin_settings_keyboard())


@router.message(AdminState.main_menu, F.text == "🔄 Обновить")
async def admin_refresh(message: Message, state: FSMContext):
    """Обновление дашборда"""
    await admin_command(message, state, is_admin=True)


async def show_orders_improved(message: Message, state: FSMContext, status_filter=None):
    """Улучшенное отображение списка заказов"""
    try:
        async for session in db.get_session():
            if status_filter:
                if isinstance(status_filter, list):
                    # Несколько статусов
                    orders = await session.execute(
                        select(Order).where(Order.status.in_(status_filter))
                        .order_by(desc(Order.created_at))
                        .limit(20)
                    )
                else:
                    # Один статус
                    orders = await session.execute(
                        select(Order).where(Order.status == status_filter)
                        .order_by(desc(Order.created_at))
                        .limit(20)
                    )
            else:
                # Все заказы
                orders = await session.execute(
                    select(Order).order_by(desc(Order.created_at)).limit(20)
                )

            orders_list = orders.scalars().all()

        if not orders_list:
            status_text = get_status_filter_text(status_filter)
            await message.answer(
                f"📭 {status_text}\n\nЗаказы не найдены",
                reply_markup=get_admin_orders_filter_keyboard()
            )
            return

        # Создаем клавиатуру с заказами
        builder = InlineKeyboardBuilder()

        for order in orders_list[:15]:
            status_data = STATUSES.get(order.status, {'emoji': '❓', 'name': order.status})
            part_name = order.part_name or "Запчасть"
            if len(part_name) > 25:
                part_name = part_name[:25] + "..."

            order_time = order.created_at.strftime('%H:%M')
            button_text = f"{status_data['emoji']} №{order.id} | {part_name} | {order_time}"

            builder.add(InlineKeyboardButton(
                text=button_text,
                callback_data=f"admin_order_{order.id}"
            ))

        builder.adjust(1)

        # Добавляем кнопки фильтров и навигации
        builder.row(
            InlineKeyboardButton(text="🆕 Новые", callback_data="admin_filter_new"),
            InlineKeyboardButton(text="🔄 В работе", callback_data="admin_filter_active"),
            InlineKeyboardButton(text="🚚 Доставка", callback_data="admin_filter_delivery")
        )
        builder.row(
            InlineKeyboardButton(text="✅ Завершенные", callback_data="admin_filter_completed"),
            InlineKeyboardButton(text="📋 Все", callback_data="admin_filter_all")
        )
        builder.row(
            InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats_quick"),
            InlineKeyboardButton(text="🔄 Обновить", callback_data="admin_refresh_orders")
        )
        builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back_to_main"))

        status_text = get_status_filter_text(status_filter)
        orders_text = f"{status_text}\n\n"
        orders_text += f"📊 Найдено заказов: {len(orders_list)}\n\n"
        orders_text += "Выберите заказ для просмотра деталей:"

        await message.answer(orders_text, reply_markup=builder.as_markup())
        await state.set_state(AdminState.viewing_orders)

    except Exception as e:
        await message.answer(f"❌ Ошибка при загрузке заказов: {e}")


def get_status_filter_text(status_filter):
    """Возвращает текст для фильтра статусов"""
    if status_filter is None:
        return "📋 Все заказы"
    elif isinstance(status_filter, list):
        if status_filter == ['pending', 'confirmed', 'in_progress', 'shipped']:
            return "📋 Активные заказы"
        else:
            return "📋 Фильтр заказов"
    else:
        status_data = STATUSES.get(status_filter, {'emoji': '❓', 'name': status_filter})
        return f"{status_data['emoji']} {status_data['name']}"


# Колбэки для улучшенной админ-панели
@router.callback_query(F.data == "admin_stats_quick")
async def show_quick_stats(callback: CallbackQuery):
    """Быстрая статистика из колбэка"""
    await admin_stats_improved(callback.message)
    await callback.answer()


@router.callback_query(F.data.startswith("admin_filter_"))
async def filter_orders(callback: CallbackQuery, state: FSMContext):
    """Фильтрация заказов"""
    filter_type = callback.data.replace("admin_filter_", "")

    filter_map = {
        'new': ['pending'],
        'active': ['pending', 'confirmed', 'in_progress', 'shipped'],
        'delivery': ['shipped'],
        'completed': ['delivered'],
        'all': None
    }

    status_filter = filter_map.get(filter_type)
    await show_orders_improved(callback.message, state, status_filter)
    await callback.answer()


# Остальные обработчики из старого admin.py можно перенести сюда...

@router.callback_query(F.data == "admin_back_to_main")
async def back_to_admin_main(callback: CallbackQuery, state: FSMContext):
    """Возврат в главное меню админа"""
    await admin_command(callback.message, state, is_admin=True)
    await callback.answer()