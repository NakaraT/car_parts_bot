from aiogram import Bot
from database.base import db
from database.models import User, Order
from sqlalchemy import select
from config.config import config


async def notify_customer_status_change(order_id: int, old_status: str, new_status: str, manager_notes: str = None):
    """Отправляет уведомление клиенту об изменении статуса заказа"""
    try:
        bot = Bot(token=config.BOT_TOKEN)

        async for session in db.get_session():
            # Получаем заказ и пользователя
            result = await session.execute(
                select(Order, User)
                .join(User, Order.user_id == User.id)
                .where(Order.id == order_id)
            )
            order_with_user = result.first()

            if not order_with_user:
                return False

            order, user = order_with_user

            # Русские названия статусов
            status_names = {
                'pending': 'Ожидает обработки',
                'confirmed': 'Подтвержден',
                'in_progress': 'В работе',
                'shipped': 'В доставке',
                'delivered': 'Доставлен',
                'cancelled': 'Отменен'
            }

            # Эмодзи для статусов
            status_emojis = {
                'pending': '⏳',
                'confirmed': '✅',
                'in_progress': '🔄',
                'shipped': '🚚',
                'delivered': '📦',
                'cancelled': '❌'
            }

            old_status_name = status_names.get(old_status, old_status)
            new_status_name = status_names.get(new_status, new_status)
            old_emoji = status_emojis.get(old_status, '')
            new_emoji = status_emojis.get(new_status, '')

            # Формируем сообщение для клиента
            message_text = (
                f"🔔 **Обновление статуса заказа**\n\n"
                f"📋 **Заказ №{order.id}**\n"
                f"🔧 {order.part_number} - {order.part_name or 'Запчасть'}\n\n"
                f"📊 **Статус изменен:**\n"
                f"{old_emoji} {old_status_name} → {new_emoji} **{new_status_name}**\n"
            )

            # Добавляем дополнительную информацию в зависимости от статуса
            if new_status == 'confirmed':
                message_text += "\n✅ **Заказ подтвержден!**\nМы начали обработку вашего заказа."
            elif new_status == 'in_progress':
                message_text += "\n🔄 **Заказ в работе!**\nМы готовим вашу запчасть к отправке."
            elif new_status == 'shipped':
                message_text += "\n🚚 **Заказ отправлен!**\nОжидайте доставку в ближайшее время."
            elif new_status == 'delivered':
                message_text += "\n🎉 **Заказ доставлен!**\nСпасибо за покупку!"
            elif new_status == 'cancelled':
                message_text += "\n❌ **Заказ отменен.**\nПо всем вопросам обращайтесь к менеджеру."

            # Добавляем комментарий менеджера если есть
            if manager_notes:
                message_text += f"\n\n💬 **Комментарий менеджера:**\n{manager_notes}"

            # Добавляем информацию для связи
            message_text += "\n\n📞 **По вопросам:** @car_parts_support"

            try:
                await bot.send_message(
                    chat_id=user.telegram_id,
                    text=message_text,
                    parse_mode="Markdown"
                )
                print(
                    f"✅ Уведомление отправлено пользователю {user.telegram_id} о смене статуса {old_status} -> {new_status}")
                return True
            except Exception as e:
                print(f"❌ Не удалось отправить уведомление пользователю {user.telegram_id}: {e}")
                return False

    except Exception as e:
        print(f"❌ Ошибка в notify_customer_status_change: {e}")
        return False
    finally:
        await bot.close()


async def notify_customer_manager_notes(order_id: int, manager_notes: str):
    """Отправляет клиенту комментарий менеджера"""
    try:
        bot = Bot(token=config.BOT_TOKEN)

        async for session in db.get_session():
            # Получаем заказ и пользователя
            result = await session.execute(
                select(Order, User)
                .join(User, Order.user_id == User.id)
                .where(Order.id == order_id)
            )
            order_with_user = result.first()

            if not order_with_user:
                return False

            order, user = order_with_user

            # Русские названия статусов
            status_names = {
                'pending': 'Ожидает обработки',
                'confirmed': 'Подтвержден',
                'in_progress': 'В работе',
                'shipped': 'В доставке',
                'delivered': 'Доставлен',
                'cancelled': 'Отменен'
            }

            current_status = status_names.get(order.status, order.status)

            message_text = (
                f"💬 **Сообщение от менеджера**\n\n"
                f"📋 **Заказ №{order.id}**\n"
                f"🔧 {order.part_number} - {order.part_name or 'Запчасть'}\n"
                f"📊 Текущий статус: {current_status}\n\n"
                f"**Комментарий менеджера:**\n"
                f"{manager_notes}\n\n"
                f"📞 **По вопросам:** @car_parts_support"
            )

            try:
                await bot.send_message(
                    chat_id=user.telegram_id,
                    text=message_text,
                    parse_mode="Markdown"
                )
                print(f"✅ Комментарий менеджера отправлен пользователю {user.telegram_id}")
                return True
            except Exception as e:
                print(f"❌ Не удалось отправить комментарий пользователю {user.telegram_id}: {e}")
                return False

    except Exception as e:
        print(f"❌ Ошибка в notify_customer_manager_notes: {e}")
        return False
    finally:
        await bot.close()


async def notify_customer_new_order(order_id: int):
    """Уведомление клиента о создании нового заказа"""
    try:
        bot = Bot(token=config.BOT_TOKEN)

        async for session in db.get_session():
            # Получаем заказ и пользователя
            result = await session.execute(
                select(Order, User)
                .join(User, Order.user_id == User.id)
                .where(Order.id == order_id)
            )
            order_with_user = result.first()

            if not order_with_user:
                return False

            order, user = order_with_user

            message_text = (
                f"🎉 **Заказ принят!**\n\n"
                f"📋 **Заказ №{order.id}**\n"
                f"🔧 {order.part_number} - {order.part_name or 'Запчасть'}\n"
                f"🚗 VIN: {order.vin}\n"
                f"🔢 Количество: {order.quantity}\n\n"
                f"⏳ **Статус:** Ожидает обработки\n\n"
                f"📞 Мы свяжемся с вами в ближайшее время для уточнения деталей.\n"
                f"По вопросам: @car_parts_support"
            )

            try:
                await bot.send_message(
                    chat_id=user.telegram_id,
                    text=message_text,
                    parse_mode="Markdown"
                )
                print(f"✅ Уведомление о новом заказе отправлено пользователю {user.telegram_id}")
                return True
            except Exception as e:
                print(f"❌ Не удалось отправить уведомление о новом заказе: {e}")
                return False

    except Exception as e:
        print(f"❌ Ошибка в notify_customer_new_order: {e}")
        return False
    finally:
        await bot.close()