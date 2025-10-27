from aiogram import Bot
from config.config import config


async def notify_manager(order_data: dict, user_info: dict, order_id: int):
    """Отправляет уведомление менеджеру о новом заказе"""
    bot = None
    try:
        bot = Bot(token=config.BOT_TOKEN)

        # Форматируем значения для отображения
        car_model_display = order_data.get('car_model') or 'Не указана'
        car_year_display = order_data.get('car_year') or 'Не указан'
        part_number_display = order_data.get('part_number') or 'Не указан'
        customer_notes_display = order_data.get('customer_notes') or 'Отсутствуют'


        # Формируем сообщение для менеджера
        manager_message = (
            "🆕 **Новый заказ!**\n\n"
            f"📋 **Заказ №{order_id}**\n"
            f"👤 Пользователь: @{user_info.get('username', 'Нет username')}\n"
            f"🆔 ID: {user_info.get('user_id')}\n"
        )

        # Добавляем контактные данные, если есть
        if order_data.get('customer_phone'):
            manager_message += f"📱 Телефон: {order_data['customer_phone']}\n"
            if order_data.get('customer_name'):
                manager_message += f"👤 Имя: {order_data['customer_name']}\n"
        else:
            manager_message += "📱 Телефон: ❌ НЕ УКАЗАН\n"
            manager_message += "⚠️ **ВНИМАНИЕ:** Пользователь не указал телефон!\n"

        manager_message += (
            f"\n🚗 **Автомобиль:**\n"
            f"• Модель: {car_model_display}\n"
            f"• Год: {car_year_display}\n"
            f"• VIN: {order_data['vin']}\n\n"
            f"🔧 **Запчасть:**\n"
            f"• Наименование: {order_data['part_name']}\n"
            f"• Артикул: {part_number_display}\n\n"
            f"💬 **Комментарии клиента:** {customer_notes_display}"
        )

        # Используем безопасную отправку
        success = await send_message(bot, config.ADMIN_ID, manager_message, parse_mode="Markdown")

        if success:
            print(f"✅ Уведомление менеджеру отправлено для заказа {order_id}")
        else:
            print(f"❌ Не удалось отправить уведомление менеджеру для заказа {order_id}")

        return success

    except Exception as e:
        print(f"❌ Ошибка в notify_manager: {e}")
        return False
    finally:
        if bot:
            await safe_close_bot(bot)