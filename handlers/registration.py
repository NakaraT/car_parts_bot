from aiogram import Router, F
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from utils.states import RegistrationState
from utils.validators import validate_phone, normalize_phone
from database.crud import UserCRUD
from database.base import db
from keyboards.main_menu import get_main_menu, get_cancel_button

router = Router()


@router.message(F.text == "📝 Регистрация")
async def start_registration(message: Message, state: FSMContext):
    await message.answer(
        "Давайте завершим регистрацию!\nВведите ваше имя:",
        reply_markup=get_cancel_button()
    )
    await state.set_state(RegistrationState.waiting_for_name)


@router.message(RegistrationState.waiting_for_name)
async def process_name(message: Message, state: FSMContext):
    if len(message.text) < 2:
        await message.answer("Имя должно содержать минимум 2 символа. Попробуйте еще раз:")
        return

    await state.update_data(name=message.text)
    await message.answer(
        "Теперь введите ваш номер телефона:\n\n"
        "Пример: +7 912 345-67-89 или 89123456789"
    )
    await state.set_state(RegistrationState.waiting_for_phone)


@router.message(RegistrationState.waiting_for_phone)
async def process_phone(message: Message, state: FSMContext):
    if not validate_phone(message.text):
        await message.answer(
            "❌ Неверный формат номера телефона.\n"
            "Пожалуйста, введите номер в формате:\n"
            "+7 912 345-67-89 или 89123456789"
        )
        return

    phone = normalize_phone(message.text)
    user_data = await state.get_data()

    async for session in db.get_session():
        user = await UserCRUD.update_user_phone(
            session=session,
            telegram_id=message.from_user.id,
            phone=phone
        )

    await message.answer(
        f"✅ Регистрация завершена!\n\n"
        f"👤 Имя: {user_data['name']}\n"
        f"📞 Телефон: {phone}",
        reply_markup=get_main_menu()
    )
    await state.clear()