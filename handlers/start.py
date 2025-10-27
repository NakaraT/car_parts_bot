from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import CommandStart
from database.crud import UserCRUD
from database.base import db
from keyboards.main_menu import get_main_menu, get_contact_keyboard
from utils.states import RegistrationState
from aiogram.fsm.context import FSMContext

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    async for session in db.get_session():
        user = await UserCRUD.get_or_create_user(
            session=session,
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            first_name=message.from_user.first_name,
            last_name=message.from_user.last_name
        )

    welcome_text = (
        "🚗 Добро пожаловать в бот по продаже автозапчастей!\n\n"
        "Здесь вы можете найти и заказать нужные запчасти для вашего автомобиля.\n\n"
        "📋 **Возможности:**\n"
        "• 🛒 Быстрый заказ запчастей\n"
        "• 📱 Удобное оформление через контакт\n"
        "• 📊 Отслеживание истории заказов\n"
        "• 👤 Личный профиль с статистикой\n\n"
        "💡 **Совет:** Укажите телефон для быстрой связи с менеджером!"
    )

    # Предлагаем поделиться контактом, но не настаиваем
    if not user.phone:
        await message.answer(
            f"{welcome_text}\n\n"
            "📱 **Хотите ускорить обработку заказов?**\n"
            "Поделитесь контактом - менеджер сможет быстро связаться с вами!\n"
            "(Это необязательно, но очень удобно)",
            reply_markup=get_contact_keyboard()
        )
        await state.set_state(RegistrationState.waiting_for_contact)
    else:
        await message.answer(welcome_text, reply_markup=get_main_menu())


@router.message(RegistrationState.waiting_for_contact, F.contact)
async def process_start_contact(message: Message, state: FSMContext):
    contact = message.contact

    async for session in db.get_session():
        user = await UserCRUD.update_user_contact(
            session=session,
            telegram_id=message.from_user.id,
            phone=contact.phone_number,
            first_name=contact.first_name,
            last_name=contact.last_name
        )

    await message.answer(
        f"✅ Спасибо, {contact.first_name}! Ваш контакт сохранен.\n\n"
        f"Теперь менеджер сможет быстро связаться с вами для уточнения деталей заказа.\n"
        f"📱 Телефон: {contact.phone_number}",
        reply_markup=get_main_menu()
    )
    await state.clear()


@router.message(RegistrationState.waiting_for_contact, F.text == "⏩ Пропустить")
async def skip_contact(message: Message, state: FSMContext):
    await message.answer(
        "✅ Хорошо! Вы можете сделать заказ без указания телефона.\n\n"
        "💡 **Рекомендация:** Укажите телефон при оформлении заказа, "
        "чтобы менеджер мог оперативно связаться с вами для уточнения деталей.",
        reply_markup=get_main_menu()
    )
    await state.clear()