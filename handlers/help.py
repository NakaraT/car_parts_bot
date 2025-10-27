from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command

router = Router()


@router.message(F.text == "📞 Контакты")
@router.message(Command("contacts"))
async def show_contacts(message: Message):
    """Показывает контактную информацию"""
    contacts_text = (
        "📞 **Наши контакты**\n\n"
        "📍 **Адрес:**\n"
        "г. Москва, ул. Автозапчастей, д. 123\n\n"
        "🕒 **Время работы:**\n"
        "Пн-Пт: 9:00 - 18:00\n"
        "Сб: 10:00 - 16:00\n"
        "Вс: выходной\n\n"
        "📱 **Телефоны:**\n"
        "+7 (495) 123-45-67 - Менеджер по продажам\n"
        "+7 (495) 123-45-68 - Техническая поддержка\n\n"
        "✉️ **Email:**\n"
        "info@carparts.ru\n\n"
        "🌐 **Сайт:**\n"
        "www.carparts.ru\n\n"
        "💬 **Telegram канал:**\n"
        "@car_parts_news"
    )

    await message.answer(contacts_text, parse_mode="Markdown")


@router.message(F.text == "ℹ️ Помощь")
@router.message(Command("help"))
async def show_help(message: Message):
    """Показывает справку по использованию бота"""
    help_text = (
        "ℹ️ **Помощь по использованию бота**\n\n"
        "🛒 **Как сделать заказ:**\n"
        "1. Нажмите '🛒 Сделать заказ'\n"
        "2. Введите VIN код автомобиля (17 символов)\n"
        "3. Укажите артикул запчасти\n"
        "4. Заполните остальные данные (можно пропустить)\n"
        "5. Подтвердите заказ\n\n"
        "📋 **Мои заказы:**\n"
        "• Просмотр истории ваших заказов\n"
        "• Отслеживание статусов\n\n"
        "👤 **Профиль:**\n"
        "• Ваши данные\n"
        "• Статистика заказов\n"
        "• Обновление контактной информации\n\n"
        "📞 **Контакты:**\n"
        "• Наши адреса и телефоны\n"
        "• Время работы\n\n"
        "⚡ **Советы:**\n"
        "• Укажите телефон для быстрой связи\n"
        "• VIN код можно найти в СТС или на кузове автомобиля\n"
        "• Для отмены действия нажмите '❌ Отмена'\n\n"
        "❓ **Если возникли проблемы:**\n"
        "Напишите нам в поддержку: @car_parts_support"
    )

    await message.answer(help_text, parse_mode="Markdown")