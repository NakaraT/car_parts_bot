from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from database.models import Order
from utils.states import AdminState
from database.crud import OrderCRUD, UserCRUD
from database.base import db
from keyboards.admin import get_admin_main_menu, get_admin_back_keyboard
from keyboards.main_menu import get_main_menu
from config.config import config
from sqlalchemy import select
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton
from utils.notify_customer import notify_customer_status_change, notify_customer_manager_notes

router = Router()

# Статусы заказов с эмодзи
STATUSES = {
    'pending': {'emoji': '⏳', 'name': 'Ожидает обработки', 'action': 'Ожидание'},
    'confirmed': {'emoji': '✅', 'name': 'Подтвержден', 'action': 'Подтвердить'},
    'in_progress': {'emoji': '🔄', 'name': 'В работе', 'action': 'В работу'},
    'shipped': {'emoji': '🚚', 'name': 'В доставке', 'action': 'В доставку'},
    'delivered': {'emoji': '📦', 'name': 'Доставлен', 'action': 'Завершить'},
    'cancelled': {'emoji': '❌', 'name': 'Отменен', 'action': 'Отменить'}
}


# Обновляем функцию process_quick_action для отправки уведомлений
async def process_quick_action(callback: CallbackQuery, state: FSMContext, status: str, message: str):
    """Обрабатывает быстрое действие с заказом"""
    try:
        order_id = int(callback.data.split('_')[-1])

        async for session in db.get_session():
            result = await session.execute(
                select(Order).where(Order.id == order_id)
            )
            order = result.scalar_one_or_none()

            if not order:
                await callback.answer("❌ Заказ не найден")
                return

            old_status = order.status

            user_exists = await OrderCRUD.update_order_status(
                session=session,
                order_id=order_id,
                status=status,
                manager_id=callback.from_user.id
            )

        # Отправляем уведомление клиенту
        success = await notify_customer_status_change(order_id, old_status, status)

        if user_exists:
            await callback.answer(message)
        else:
            await callback.answer(f"{message} (пользователь не найден в базе)")

        if success:
            print(f"✅ Уведомление отправлено для заказа {order_id}: {old_status} -> {status}")
        else:
            print(f"❌ Не удалось отправить уведомление для заказа {order_id}")

        await show_order_detail(callback, state)

    except Exception as e:
        print(f"❌ Ошибка в process_quick_action: {e}")
        await callback.answer(f"❌ Ошибка: {e}")


# Обновляем обработчик для установки любого статуса
@router.callback_query(F.data.startswith("admin_set_status_"))
async def set_any_status(callback: CallbackQuery, state: FSMContext):
    """Устанавливает любой статус заказу"""
    try:
        parts = callback.data.split('_')
        order_id = int(parts[3])
        new_status = parts[4]

        if new_status not in STATUSES:
            await callback.answer("❌ Неизвестный статус")
            return

        async for session in db.get_session():
            result = await session.execute(
                select(Order).where(Order.id == order_id)
            )
            order = result.scalar_one_or_none()

            if not order:
                await callback.answer("❌ Заказ не найден")
                return

            old_status = order.status

            # Обновляем статус
            user_exists = await OrderCRUD.update_order_status(
                session=session,
                order_id=order_id,
                status=new_status,
                manager_id=callback.from_user.id
            )

        # Отправляем уведомление клиенту
        success = await notify_customer_status_change(order_id, old_status, new_status)

        status_name = STATUSES[new_status]['name']
        await callback.answer(f"✅ Статус изменен на: {status_name}")

        if success:
            print(f"✅ Уведомление отправлено для заказа {order_id}: {old_status} -> {new_status}")
        else:
            print(f"❌ Не удалось отправить уведомление для заказа {order_id}")

        # Возвращаемся к деталям заказа
        await show_order_detail(callback, state)

    except Exception as e:
        print(f"❌ Ошибка в set_any_status: {e}")
        await callback.answer(f"❌ Ошибка: {e}")


# Обновляем обработчик для комментариев менеджера
@router.callback_query(F.data.startswith("admin_notes_"))
async def add_manager_notes(callback: CallbackQuery, state: FSMContext):
    """Добавление комментария менеджера"""
    try:
        order_id = int(callback.data.split('_')[-1])

        # Сохраняем ID заказа в состоянии
        await state.update_data(notes_order_id=order_id)

        await callback.message.answer(
            "💬 **Введите комментарий для этого заказа:**\n\n"
            "Этот комментарий увидит клиент и другие менеджеры.",
            reply_markup=get_admin_back_keyboard()
        )

        await state.set_state(AdminState.adding_manager_notes)
        await callback.answer()

    except Exception as e:
        await callback.answer(f"❌ Ошибка: {e}")


@router.message(AdminState.adding_manager_notes)
async def save_manager_notes(message: Message, state: FSMContext):
    """Сохраняет комментарий менеджера и отправляет клиенту"""
    try:
        data = await state.get_data()
        order_id = data.get('notes_order_id')

        if not order_id:
            await message.answer("❌ Ошибка: заказ не найден")
            await state.clear()
            return

        async for session in db.get_session():
            # Обновляем только комментарий, не меняя статус
            await OrderCRUD.update_order_status(
                session=session,
                order_id=order_id,
                status=None,  # Не меняем статус
                manager_id=message.from_user.id,
                manager_notes=message.text
            )

        # Отправляем комментарий клиенту
        success = await notify_customer_manager_notes(order_id, message.text)

        if success:
            await message.answer(
                "✅ Комментарий менеджера сохранен и отправлен клиенту!\n\n"
                f"💬 Ваш комментарий:\n{message.text}",
                reply_markup=get_admin_back_keyboard()
            )
            print(f"✅ Комментарий менеджера отправлен клиенту для заказа {order_id}")
        else:
            await message.answer(
                "✅ Комментарий менеджера сохранен, но не удалось отправить клиенту.\n\n"
                f"💬 Ваш комментарий:\n{message.text}",
                reply_markup=get_admin_back_keyboard()
            )
            print(f"❌ Не удалось отправить комментарий клиенту для заказа {order_id}")

        # Очищаем состояние
        await state.clear()

    except Exception as e:
        await message.answer(f"❌ Ошибка при сохранении комментария: {e}")
        await state.clear()

async def confirm_order(callback: CallbackQuery, state: FSMContext):
    from utils.notify_manager import notify_manager
    from utils.notify_customer import notify_customer_new_order  # Добавляем импорт

    data = await state.get_data()

    async for session in db.get_session():
        # Получаем пользователя
        user = await UserCRUD.get_or_create_user(
            session=session,
            telegram_id=callback.from_user.id
        )

        # Создаем заказ
        order = await OrderCRUD.create_order(
            session=session,
            user_id=user.id,
            vin=data['vin'],
            part_number=data['part_number'],
            part_name=data.get('part_name'),
            car_model=data.get('car_model'),
            car_year=data.get('car_year'),
            quantity=data.get('quantity', 1),
            delivery_address=data['delivery_address'],
            customer_notes=data.get('customer_notes'),
            customer_phone=data.get('customer_phone'),
            customer_name=data.get('customer_name')
        )

    # Отправляем уведомление менеджеру
    user_info = {
        'username': callback.from_user.username,
        'user_id': callback.from_user.id
    }
    await notify_manager(data, user_info, order.id)

    # Отправляем уведомление клиенту о новом заказе
    await notify_customer_new_order(order.id)

    # Разное сообщение в зависимости от наличия телефона
    if data.get('customer_phone'):
        success_message = (
            "✅ Ваш заказ принят! Менеджер свяжется с вами в ближайшее время.\n\n"
            f"📱 Для связи: {data['customer_phone']}"
        )
    else:
        success_message = (
            "✅ Ваш заказ принят!\n\n"
            "⚠️ **Обратите внимание:** Вы не указали телефон для связи. "
            "Менеджер обработает ваш заказ, но для уточнения деталей может потребоваться "
            "дополнительное время. Рекомендуем указать телефон в следующем заказе."
        )

    await callback.message.answer(success_message, reply_markup=get_main_menu())
    await state.clear()

@router.message(Command("admin"))
async def admin_command(message: Message, state: FSMContext, is_admin: bool):
    """Команда для входа в админ-панель"""
    if not is_admin:
        await message.answer("❌ У вас нет прав администратора")
        return

    await message.answer(
        "👑 **Панель администратора**\n\n"
        "Выберите действие:",
        reply_markup=get_admin_main_menu()
    )
    await state.set_state(AdminState.main_menu)


@router.message(AdminState.main_menu, F.text == "📊 Статистика")
async def admin_stats(message: Message):
    """Показывает статистику заказов"""
    try:
        async for session in db.get_session():
            stats = await OrderCRUD.get_orders_stats(session)

        stats_text = (
            "📊 **Статистика заказов**\n\n"
            f"📈 Всего заказов: {stats['total_orders']}\n"
            f"🆕 За последнюю неделю: {stats['recent_orders']}\n\n"
        )

        if stats['status_counts']:
            stats_text += "**По статусам:**\n"
            for status, count in stats['status_counts'].items():
                status_data = STATUSES.get(status, {'emoji': '❓', 'name': status})
                stats_text += f"{status_data['emoji']} {status_data['name']}: {count}\n"
        else:
            stats_text += "📭 Заказов пока нет"

        await message.answer(stats_text, reply_markup=get_admin_back_keyboard())
    except Exception as e:
        await message.answer(f"❌ Ошибка при получении статистики: {e}")

@router.message(AdminState.main_menu, F.text == "📋 Все заказы")
async def admin_all_orders(message: Message, state: FSMContext):
    """Показывает все заказы"""
    await show_orders_list(message, state, status=None)


@router.message(AdminState.main_menu, F.text == "⏳ Ожидают обработки")
async def admin_pending_orders(message: Message, state: FSMContext):
    """Показывает заказы ожидающие обработки"""
    await show_orders_list(message, state, status='pending')


@router.message(AdminState.main_menu, F.text == "🚚 В доставке")
async def admin_shipped_orders(message: Message, state: FSMContext):
    """Показывает заказы в доставке"""
    await show_orders_list(message, state, status='shipped')


@router.message(AdminState.main_menu, F.text == "✅ Завершенные")
async def admin_completed_orders(message: Message, state: FSMContext):
    """Показывает завершенные заказы"""
    await show_orders_list(message, state, status='delivered')


@router.message(AdminState.main_menu, F.text == "❌ Отмененные")
async def admin_cancelled_orders(message: Message, state: FSMContext):
    """Показывает отмененные заказы"""
    await show_orders_list(message, state, status='cancelled')


async def show_orders_list(message: Message, state: FSMContext, status: str = None):
    """Показывает список заказов"""
    try:
        async for session in db.get_session():
            if status:
                orders = await OrderCRUD.get_orders_by_status(session, status)
                status_data = STATUSES.get(status, {'emoji': '❓', 'name': status})
                title = f"{status_data['emoji']} {status_data['name']}"
            else:
                orders = await OrderCRUD.get_all_orders(session, limit=20)
                title = "📋 Все заказы"

        if not orders:
            await message.answer(
                f"📭 {title}\n\nЗаказы не найдены",
                reply_markup=get_admin_back_keyboard()
            )
            return

        # Создаем клавиатуру с заказами
        builder = InlineKeyboardBuilder()

        for order in orders[:15]:  # Показываем первые 15 заказов
            status_data = STATUSES.get(order.status, {'emoji': '❓', 'name': order.status})
            customer_name = order.customer_name or "Без имени"

            # Обрезаем длинные названия
            part_name = order.part_name or "Запчасть"
            if len(part_name) > 20:
                part_name = part_name[:20] + "..."

            builder.add(InlineKeyboardButton(
                text=f"{status_data['emoji']} №{order.id} | {part_name}",
                callback_data=f"admin_order_{order.id}"
            ))

        builder.adjust(1)  # По одной кнопке в строке

        # Добавляем кнопки навигации
        builder.row(
            InlineKeyboardButton(text="🔄 Обновить", callback_data="admin_refresh_orders"),
            InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")
        )
        builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back_to_main"))

        orders_text = f"{title}\n\n"
        orders_text += f"📊 Найдено заказов: {len(orders)}\n\n"
        orders_text += "Выберите заказ для просмотра деталей:"

        await message.answer(orders_text, reply_markup=builder.as_markup())
        await state.set_state(AdminState.viewing_orders)

    except Exception as e:
        await message.answer(f"❌ Ошибка при загрузке заказов: {e}")

@router.callback_query(F.data == "admin_refresh_orders")
async def refresh_orders(callback: CallbackQuery, state: FSMContext):
    """Обновляет список заказов"""
    await admin_all_orders(callback.message, state)
    await callback.answer("🔄 Список заказов обновлен")


@router.callback_query(F.data == "admin_stats")
async def show_stats_from_callback(callback: CallbackQuery):
    """Показывает статистику из callback"""
    await admin_stats(callback.message)
    await callback.answer()


@router.callback_query(F.data == "admin_back_to_main")
async def back_to_admin_main(callback: CallbackQuery, state: FSMContext):
    """Возврат в главное меню админа"""
    await callback.message.edit_text(
        "👑 **Панель администратора**\n\nВыберите действие:"
    )
    await state.set_state(AdminState.main_menu)


@router.callback_query(F.data.startswith("admin_order_"))
async def show_order_detail(callback: CallbackQuery, state: FSMContext):
    """Показывает детали заказа"""
    try:
        order_id = int(callback.data.split('_')[-1])

        async for session in db.get_session():
            order_with_user = await OrderCRUD.get_order_with_user(session, order_id)

        if not order_with_user:
            await callback.answer("❌ Заказ не найден")
            return

        order, user = order_with_user
        emoji = STATUSES[order.status]['emoji'] if order.status in STATUSES else '❓'
        status_name = STATUSES[order.status]['name'] if order.status in STATUSES else order.status

        # Форматируем данные для отображения
        part_name_display = order.part_name or 'Не указано'
        car_model_display = order.car_model or 'Не указана'
        car_year_display = order.car_year or 'Не указан'
        customer_notes_display = order.customer_notes or 'Отсутствуют'
        manager_notes_display = order.manager_notes or 'Нет комментариев'

        order_text = (
            f"{emoji} **Заказ №{order.id}**\n\n"
            f"**👤 Клиент:**\n"
        )

        if user:
            order_text += (
                f"• Имя: {order.customer_name or user.first_name or 'Не указано'}\n"
                f"• Телефон: {order.customer_phone or user.phone or '❌ Не указан'}\n"
                f"• Telegram: @{user.username or 'Нет username'}\n"
                f"• ID: {user.telegram_id}\n\n"
            )
        else:
            order_text += (
                f"• Имя: {order.customer_name or 'Не указано'}\n"
                f"• Телефон: {order.customer_phone or '❌ Не указан'}\n"
                f"• Пользователь не найден в базе\n\n"
            )

        order_text += (
            f"**🚗 Автомобиль:**\n"
            f"• VIN: {order.vin}\n"
            f"• Модель: {car_model_display}\n"
            f"• Год: {car_year_display}\n\n"
            f"**🔧 Запчасть:**\n"
            f"• Артикул: {order.part_number}\n"
            f"• Название: {part_name_display}\n"
            f"• Количество: {order.quantity}\n\n"
            f"**📦 Доставка:**\n"
            f"• Адрес: {order.delivery_address}\n"
            f"• Комментарии: {customer_notes_display}\n\n"
            f"**📊 Статус:** {status_name}\n"
            f"**🕐 Создан:** {order.created_at.strftime('%d.%m.%Y %H:%M')}\n"
            f"**✏️ Комментарий менеджера:** {manager_notes_display}\n"
        )

        # Создаем улучшенную клавиатуру действий
        builder = InlineKeyboardBuilder()

        # Только релевантные действия для текущего статуса
        if order.status == 'pending':
            builder.add(InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"admin_confirm_{order.id}"))
            builder.add(InlineKeyboardButton(text="❌ Отменить", callback_data=f"admin_cancel_{order.id}"))
        elif order.status == 'confirmed':
            builder.add(InlineKeyboardButton(text="🔄 В работу", callback_data=f"admin_inprogress_{order.id}"))
            builder.add(InlineKeyboardButton(text="❌ Отменить", callback_data=f"admin_cancel_{order.id}"))
        elif order.status == 'in_progress':
            builder.add(InlineKeyboardButton(text="🚚 В доставку", callback_data=f"admin_ship_{order.id}"))
            builder.add(InlineKeyboardButton(text="❌ Отменить", callback_data=f"admin_cancel_{order.id}"))
        elif order.status == 'shipped':
            builder.add(InlineKeyboardButton(text="📦 Завершить", callback_data=f"admin_complete_{order.id}"))

        # Общие действия
        builder.add(InlineKeyboardButton(text="✏️ Комментарий", callback_data=f"admin_notes_{order.id}"))
        builder.add(InlineKeyboardButton(text="🔄 Сменить статус", callback_data=f"admin_change_status_{order.id}"))
        builder.add(InlineKeyboardButton(text="⬅️ Назад к списку", callback_data="admin_back_to_orders"))

        builder.adjust(2, 2, 1, 1)

        await callback.message.edit_text(order_text, reply_markup=builder.as_markup())
        await state.set_state(AdminState.viewing_order_detail)

    except Exception as e:
        await callback.answer(f"❌ Ошибка: {e}")


# Добавляем обработчик для смены статуса
@router.callback_query(F.data.startswith("admin_change_status_"))
async def change_status_menu(callback: CallbackQuery, state: FSMContext):
    """Меню для смены статуса заказа"""
    try:
        order_id = int(callback.data.split('_')[-1])

        builder = InlineKeyboardBuilder()

        # Добавляем все возможные статусы
        for status_key, status_data in STATUSES.items():
            builder.add(InlineKeyboardButton(
                text=f"{status_data['emoji']} {status_data['name']}",
                callback_data=f"admin_set_status_{order_id}_{status_key}"
            ))

        builder.add(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"admin_order_{order_id}"))
        builder.adjust(1)

        await callback.message.edit_text(
            "📊 **Выберите новый статус для заказа:**",
            reply_markup=builder.as_markup()
        )

    except Exception as e:
        await callback.answer(f"❌ Ошибка: {e}")


# Добавляем обработчик для установки любого статуса
@router.callback_query(F.data.startswith("admin_set_status_"))
async def set_any_status(callback: CallbackQuery, state: FSMContext):
    """Устанавливает любой статус заказу"""
    try:
        parts = callback.data.split('_')
        order_id = int(parts[3])
        new_status = parts[4]

        if new_status not in STATUSES:
            await callback.answer("❌ Неизвестный статус")
            return

        async for session in db.get_session():
            result = await session.execute(
                select(Order).where(Order.id == order_id)
            )
            order = result.scalar_one_or_none()

            if not order:
                await callback.answer("❌ Заказ не найден")
                return

            old_status = order.status

            # Обновляем статус
            user_exists = await OrderCRUD.update_order_status(
                session=session,
                order_id=order_id,
                status=new_status,
                manager_id=callback.from_user.id
            )

        # Отправляем уведомление клиенту
        await notify_customer_status_change(order_id, old_status, new_status)

        status_name = STATUSES[new_status]['name']
        await callback.answer(f"✅ Статус изменен на: {status_name}")

        # Возвращаемся к деталям заказа
        await show_order_detail(callback, state)

    except Exception as e:
        await callback.answer(f"❌ Ошибка: {e}")


# Добавляем обработчик для комментариев менеджера
@router.callback_query(F.data.startswith("admin_notes_"))
async def add_manager_notes(callback: CallbackQuery, state: FSMContext):
    """Добавление комментария менеджера"""
    try:
        order_id = int(callback.data.split('_')[-1])

        # Сохраняем ID заказа в состоянии
        await state.update_data(notes_order_id=order_id)

        await callback.message.answer(
            "💬 **Введите комментарий для этого заказа:**\n\n"
            "Этот комментарий увидит клиент и другие менеджеры.",
            reply_markup=get_admin_back_keyboard()
        )

        await state.set_state(AdminState.adding_manager_notes)
        await callback.answer()

    except Exception as e:
        await callback.answer(f"❌ Ошибка: {e}")

# Обновляем быстрые обработчики статусов
@router.callback_query(F.data.startswith("admin_inprogress_"))
async def quick_inprogress_order(callback: CallbackQuery, state: FSMContext):
    await process_quick_action(callback, state, 'in_progress', "🔄 Заказ переведен в работу")


@router.callback_query(F.data.startswith("admin_confirm_"))
async def quick_confirm_order(callback: CallbackQuery, state: FSMContext):
    await process_quick_action(callback, state, 'confirmed', "✅ Заказ подтвержден")

@router.callback_query(F.data.startswith("admin_inprogress_"))
async def quick_inprogress_order(callback: CallbackQuery, state: FSMContext):
    await process_quick_action(callback, state, 'in_progress', "🔄 В работе")


@router.callback_query(F.data.startswith("admin_ship_"))
async def quick_ship_order(callback: CallbackQuery, state: FSMContext):
    await process_quick_action(callback, state, 'shipped', "🚚 В доставке")


@router.callback_query(F.data.startswith("admin_complete_"))
async def quick_complete_order(callback: CallbackQuery, state: FSMContext):
    await process_quick_action(callback, state, 'delivered', "📦 Доставлен")


@router.callback_query(F.data.startswith("admin_cancel_"))
async def quick_cancel_order(callback: CallbackQuery, state: FSMContext):
    await process_quick_action(callback, state, 'cancelled', "❌ Отменен")


# Обновляем функцию process_quick_action
async def process_quick_action(callback: CallbackQuery, state: FSMContext, status: str, message: str):
    """Обрабатывает быстрое действие с заказом"""
    try:
        order_id = int(callback.data.split('_')[-1])

        async for session in db.get_session():
            result = await session.execute(
                select(Order).where(Order.id == order_id)
            )
            order = result.scalar_one_or_none()

            if not order:
                await callback.answer("❌ Заказ не найден")
                return

            old_status = order.status

            user_exists = await OrderCRUD.update_order_status(
                session=session,
                order_id=order_id,
                status=status,
                manager_id=callback.from_user.id
            )

        # Отправляем уведомление клиенту
        await notify_customer_status_change(order_id, old_status, status)

        if user_exists:
            await callback.answer(message)
        else:
            await callback.answer(f"{message} (пользователь не найден в базе)")

        await show_order_detail(callback, state)

    except Exception as e:
        await callback.answer(f"❌ Ошибка: {e}")