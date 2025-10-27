from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.filters import Command
from utils.states import ProfileState, RegistrationState
from database.crud import UserCRUD
from database.base import db
from keyboards.main_menu import get_main_menu, get_profile_keyboard, get_contact_keyboard, get_back_to_menu_keyboard
from utils.validators import validate_phone, normalize_phone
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


@router.message(F.text == "👤 Профиль")
@router.message(Command("profile"))
async def show_profile(message: Message):
    async for session in db.get_session():
        user_stats = await UserCRUD.get_user_stats(session, message.from_user.id)

    if not user_stats.get('user'):
        await message.answer("Профиль не найден.")
        return

    user = user_stats['user']

    profile_text = (
        "👤 **Ваш профиль**\n\n"
        f"🆔 ID: `{user.telegram_id}`\n"
        f"👤 Имя: {user.first_name or 'Не указано'}\n"
        f"📱 Телефон: {user.phone or 'Не указан'}\n"
        f"📅 Дата регистрации: {format_moscow_time(user.registration_date)}\n"
        f"🕐 Последняя активность: {format_moscow_time(user.last_activity)}\n\n"
        f"📊 **Статистика заказов:**\n"
        f"• Всего заказов: {user_stats['total_orders']}\n"
        f"• Ожидают обработки: {user_stats['pending_orders']}\n"
        f"• Завершено: {user_stats['completed_orders']}"
    )

    await message.answer(
        profile_text,
        reply_markup=get_profile_keyboard(),
        parse_mode="Markdown"
    )


@router.callback_query(F.data == "update_contact")
async def request_contact(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer(
        "Пожалуйста, поделитесь вашим контактом для быстрой регистрации:",
        reply_markup=get_contact_keyboard()
    )
    await state.set_state(RegistrationState.waiting_for_contact)
    await callback.answer()


@router.message(RegistrationState.waiting_for_contact, F.contact)
async def process_contact(message: Message, state: FSMContext):
    contact = message.contact

    # Обновляем данные пользователя
    async for session in db.get_session():
        user = await UserCRUD.update_user_contact(
            session=session,
            telegram_id=message.from_user.id,
            phone=contact.phone_number,
            first_name=contact.first_name,
            last_name=contact.last_name
        )

    await message.answer(
        f"✅ Контакт успешно обновлен!\n\n"
        f"👤 Имя: {contact.first_name} {contact.last_name or ''}\n"
        f"📱 Телефон: {contact.phone_number}",
        reply_markup=get_main_menu()
    )
    await state.clear()


@router.callback_query(F.data == "view_stats")
async def view_detailed_stats(callback: CallbackQuery):
    async for session in db.get_session():
        user_stats = await UserCRUD.get_user_stats(session, callback.from_user.id)

    user = user_stats['user']

    stats_text = (
        "📊 **Детальная статистика**\n\n"
        f"👤 Пользователь: {user.first_name or 'Не указано'}\n"
        f"📅 В системе с: {user.registration_date.strftime('%d.%m.%Y')}\n\n"
        f"🛒 **Заказы:**\n"
        f"• Всего выполнено: {user_stats['total_orders']}\n"
        f"• В обработке: {user_stats['pending_orders']}\n"
        f"• Доставлено: {user_stats['completed_orders']}\n\n"
        f"📈 Активность: {user_stats['total_orders']} заказов"
    )

    await callback.message.answer(stats_text, parse_mode="Markdown")
    await callback.answer()


@router.callback_query(F.data == "edit_profile")
async def edit_profile(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer(
        "Для редактирования профиля используйте:\n"
        "• /profile - просмотр профиля\n"
        "• Поделиться контактом - для обновления телефона\n"
        "• Оформление заказа - автоматически обновляет данные",
        reply_markup=get_back_to_menu_keyboard()
    )
    await callback.answer()


@router.message(F.text == "⬅️ Назад в меню")
async def back_to_menu(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Главное меню:",
        reply_markup=get_main_menu()
    )