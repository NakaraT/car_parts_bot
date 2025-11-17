from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from datetime import datetime, timedelta


def get_admin_main_menu_improved():
    """Улучшенное главное меню администратора"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📊 Статистика"), KeyboardButton(text="📋 Активные заказы")],
            [KeyboardButton(text="⏳ Новые заказы"), KeyboardButton(text="🚚 В доставке")],
            [KeyboardButton(text="👥 Пользователи"), KeyboardButton(text="⚙️ Настройки")],
            [KeyboardButton(text="🔄 Обновить"), KeyboardButton(text="👤 Обычное меню")]
        ],
        resize_keyboard=True,
        input_field_placeholder="Выберите действие..."
    )


def get_admin_stats_keyboard():
    """Клавиатура для статистики"""
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(text="📈 Сегодня", callback_data="admin_stats_today"),
        InlineKeyboardButton(text="📅 Неделя", callback_data="admin_stats_week"),
        InlineKeyboardButton(text="📆 Месяц", callback_data="admin_stats_month"),
        InlineKeyboardButton(text="🔄 Обновить", callback_data="admin_stats_refresh"),
        InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back_to_main")
    )

    builder.adjust(3, 2)
    return builder.as_markup()


def get_admin_orders_filter_keyboard():
    """Фильтры для заказов"""
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(text="🆕 Новые", callback_data="admin_filter_new"),
        InlineKeyboardButton(text="⏳ В работе", callback_data="admin_filter_active"),
        InlineKeyboardButton(text="🚚 Доставка", callback_data="admin_filter_delivery"),
        InlineKeyboardButton(text="✅ Завершенные", callback_data="admin_filter_completed"),
        InlineKeyboardButton(text="❌ Отмененные", callback_data="admin_filter_cancelled"),
        InlineKeyboardButton(text="📋 Все", callback_data="admin_filter_all"),
        InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats_quick"),
        InlineKeyboardButton(text="🔄 Обновить", callback_data="admin_refresh_orders"),
        InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back_to_main")
    )

    builder.adjust(3, 3, 2, 1)
    return builder.as_markup()


def get_order_actions_improved(order_id: int, current_status: str):
    """Улучшенные действия для заказа с учетом текущего статуса"""
    builder = InlineKeyboardBuilder()

    # Действия в зависимости от статуса
    if current_status == 'pending':
        builder.add(
            InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"admin_confirm_{order_id}"),
            InlineKeyboardButton(text="📞 Позвонить", callback_data=f"admin_call_{order_id}"),
            InlineKeyboardButton(text="❌ Отменить", callback_data=f"admin_cancel_{order_id}")
        )
    elif current_status == 'confirmed':
        builder.add(
            InlineKeyboardButton(text="🔄 В работу", callback_data=f"admin_inprogress_{order_id}"),
            InlineKeyboardButton(text="📞 Позвонить", callback_data=f"admin_call_{order_id}"),
            InlineKeyboardButton(text="❌ Отменить", callback_data=f"admin_cancel_{order_id}")
        )
    elif current_status == 'in_progress':
        builder.add(
            InlineKeyboardButton(text="🚚 В доставку", callback_data=f"admin_ship_{order_id}"),
            InlineKeyboardButton(text="📞 Позвонить", callback_data=f"admin_call_{order_id}"),
            InlineKeyboardButton(text="❌ Отменить", callback_data=f"admin_cancel_{order_id}")
        )
    elif current_status == 'shipped':
        builder.add(
            InlineKeyboardButton(text="📦 Завершить", callback_data=f"admin_complete_{order_id}"),
            InlineKeyboardButton(text="📞 Позвонить", callback_data=f"admin_call_{order_id}")
        )

    # Общие действия
    builder.add(
        InlineKeyboardButton(text="✏️ Комментарий", callback_data=f"admin_notes_{order_id}"),
        InlineKeyboardButton(text="📊 Сменить статус", callback_data=f"admin_change_status_{order_id}"),
        InlineKeyboardButton(text="👤 Инфо о клиенте", callback_data=f"admin_user_info_{order_id}"),
        InlineKeyboardButton(text="🔄 Обновить", callback_data=f"admin_refresh_order_{order_id}"),
        InlineKeyboardButton(text="⬅️ К списку", callback_data="admin_back_to_orders")
    )

    # Настройка расположения кнопок
    if current_status in ['pending', 'confirmed', 'in_progress']:
        builder.adjust(3, 2, 2, 1)
    else:
        builder.adjust(2, 2, 2, 1)

    return builder.as_markup()


def get_admin_users_keyboard():
    """Клавиатура для управления пользователями"""
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(text="👥 Все пользователи", callback_data="admin_users_all"),
        InlineKeyboardButton(text="📊 Активные", callback_data="admin_users_active"),
        InlineKeyboardButton(text="🆕 Новые", callback_data="admin_users_new"),
        InlineKeyboardButton(text="📧 Рассылка", callback_data="admin_broadcast"),
        InlineKeyboardButton(text="📈 Статистика", callback_data="admin_users_stats"),
        InlineKeyboardButton(text="🔄 Обновить", callback_data="admin_users_refresh"),
        InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back_to_main")
    )

    builder.adjust(2, 2, 2, 1)
    return builder.as_markup()


def get_admin_settings_keyboard():
    """Клавиатура настроек"""
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(text="🔔 Уведомления", callback_data="admin_settings_notify"),
        InlineKeyboardButton(text="📱 Контакты", callback_data="admin_settings_contacts"),
        InlineKeyboardButton(text="⚙️ Основные", callback_data="admin_settings_main"),
        InlineKeyboardButton(text="📊 Авто-статистика", callback_data="admin_settings_auto_stats"),
        InlineKeyboardButton(text="🔄 Обновить", callback_data="admin_settings_refresh"),
        InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back_to_main")
    )

    builder.adjust(2, 2, 2)
    return builder.as_markup()


def get_pagination_keyboard(page: int, total_pages: int, prefix: str):
    """Клавиатура пагинации"""
    builder = InlineKeyboardBuilder()

    if page > 1:
        builder.add(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"{prefix}_page_{page - 1}"))

    builder.add(InlineKeyboardButton(text=f"{page}/{total_pages}", callback_data=f"{prefix}_current"))

    if page < total_pages:
        builder.add(InlineKeyboardButton(text="Вперед ➡️", callback_data=f"{prefix}_page_{page + 1}"))

    return builder.as_markup()


def get_quick_actions_keyboard():
    """Быстрые действия для главного экрана"""
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(text="📞 Позвонить клиенту", callback_data="admin_quick_call"),
        InlineKeyboardButton(text="📋 Новые заказы", callback_data="admin_quick_new_orders"),
        InlineKeyboardButton(text="🚚 Срочная доставка", callback_data="admin_quick_urgent"),
        InlineKeyboardButton(text="📊 Статистика", callback_data="admin_quick_stats"),
        InlineKeyboardButton(text="🔄 Обновить всё", callback_data="admin_quick_refresh")
    )

    builder.adjust(2, 2, 1)
    return builder.as_markup()


def get_admin_back_keyboard_improved():
    """Улучшенная кнопка назад"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back_to_main"),
                InlineKeyboardButton(text="🏠 Главная", callback_data="admin_main_menu")
            ]
        ]
    )