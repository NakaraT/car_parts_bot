from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def get_admin_main_menu():
    """Главное меню администратора"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📊 Статистика"), KeyboardButton(text="📋 Все заказы")],
            [KeyboardButton(text="⏳ Ожидают обработки"), KeyboardButton(text="🚚 В доставке")],
            [KeyboardButton(text="✅ Завершенные"), KeyboardButton(text="❌ Отмененные")],
            [KeyboardButton(text="👤 Обычное меню")]
        ],
        resize_keyboard=True
    )


def get_admin_orders_keyboard():
    """Клавиатура для списка заказов"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="admin_refresh_orders")],
            [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back_to_main")]
        ]
    )


def get_order_actions_keyboard(order_id: int):
    """Действия для конкретного заказа"""
    builder = InlineKeyboardBuilder()

    builder.add(
        InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"admin_confirm_{order_id}"),
        InlineKeyboardButton(text="🚚 В доставку", callback_data=f"admin_ship_{order_id}"),
        InlineKeyboardButton(text="📦 Завершить", callback_data=f"admin_complete_{order_id}"),
        InlineKeyboardButton(text="❌ Отменить", callback_data=f"admin_cancel_{order_id}"),
        InlineKeyboardButton(text="✏️ Комментарий", callback_data=f"admin_notes_{order_id}"),
        InlineKeyboardButton(text="⬅️ Назад к списку", callback_data="admin_back_to_orders")
    )

    builder.adjust(2, 2, 2)
    return builder.as_markup()


def get_order_status_keyboard(order_id: int):
    """Клавиатура для смены статуса"""
    builder = InlineKeyboardBuilder()

    statuses = [
        ("⏳ Ожидание", "pending"),
        ("✅ Подтвержден", "confirmed"),
        ("🔄 В работе", "in_progress"),
        ("🚚 В доставке", "shipped"),
        ("📦 Доставлен", "delivered"),
        ("❌ Отменен", "cancelled")
    ]

    for text, status in statuses:
        builder.add(InlineKeyboardButton(
            text=text,
            callback_data=f"admin_set_status_{order_id}_{status}"
        ))

    builder.add(InlineKeyboardButton(
        text="⬅️ Назад",
        callback_data=f"admin_order_detail_{order_id}"
    ))

    builder.adjust(2)
    return builder.as_markup()


def get_admin_back_keyboard():
    """Простая кнопка назад"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back_to_main")]
        ]
    )


def get_admin_order_list_keyboard():
    """Клавиатура для навигации по списку заказов"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="⏳ Ожидают", callback_data="admin_filter_pending"),
                InlineKeyboardButton(text="🚚 В доставке", callback_data="admin_filter_shipped")
            ],
            [
                InlineKeyboardButton(text="✅ Завершенные", callback_data="admin_filter_delivered"),
                InlineKeyboardButton(text="❌ Отмененные", callback_data="admin_filter_cancelled")
            ],
            [
                InlineKeyboardButton(text="📋 Все заказы", callback_data="admin_filter_all"),
                InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")
            ],
            [
                InlineKeyboardButton(text="🔄 Обновить", callback_data="admin_refresh_orders"),
                InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back_to_main")
            ]
        ]
    )