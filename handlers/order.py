from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from utils.states import OrderState
from utils.validators import validate_vin, validate_year, validate_quantity, validate_part_number, normalize_vin, \
    validate_phone, normalize_phone
from utils.notify_manager import notify_manager
from utils.notify_customer import notify_customer_new_order
from database.crud import OrderCRUD, UserCRUD
from database.base import db
from keyboards.main_menu import get_main_menu, get_cancel_button, get_order_confirmation, get_contact_choice_keyboard, \
    get_skip_button
from config.config import config

router = Router()

@router.message(F.text == "❌ Отмена")
async def cancel_order_handler(message: Message, state: FSMContext):
    """Обработчик отмены заказа из любого состояния"""
    current_state = await state.get_state()

    # Проверяем, что мы находимся в процессе заказа
    if current_state and current_state.startswith("OrderState:"):
        await state.clear()
        await message.answer(
            "❌ Заказ отменен.",
            reply_markup=get_main_menu()
        )
    else:
        # Если не в процессе заказа, просто очищаем состояние
        await state.clear()
        await message.answer(
            "Действие отменено.",
            reply_markup=get_main_menu()
        )


@router.message(F.text == "🛒 Сделать заказ")
async def start_order(message: Message, state: FSMContext):
    """Начало оформления заказа"""
    await message.answer(
        "🚗 **Оформление заказа**\n\n"
        "Давайте соберем информацию о вашем автомобиле и нужной запчасти.\n\n"
        "📝 **Шаг 1 из 8**\n"
        "Введите модель и марку автомобиля:\n\n"
        "*Пример: Toyota Camry*\n"
        "*(или нажмите '⏩ Пропустить')*",
        reply_markup=get_skip_button(),
        parse_mode="Markdown"
    )
    await state.set_state(OrderState.waiting_for_car_model)


@router.message(OrderState.waiting_for_car_model)
async def process_car_model(message: Message, state: FSMContext):
    """Обрабатывает модель автомобиля"""
    # ПРОВЕРКА на отмену
    if message.text == "❌ Отмена":
        await cancel_order_handler(message, state)
        return

    if message.text != "⏩ Пропустить":
        await state.update_data(car_model=message.text)

    await message.answer(
        "📅 **Шаг 2 из 8**\n"
        "Введите год выпуска автомобиля:\n\n"
        "*Пример: 2020*\n"
        "*(или нажмите '⏩ Пропустить')*",
        reply_markup=get_skip_button(),
        parse_mode="Markdown"
    )
    await state.set_state(OrderState.waiting_for_car_year)


@router.message(OrderState.waiting_for_car_year)
async def process_car_year(message: Message, state: FSMContext):
    """Обрабатывает год автомобиля"""
    # ПРОВЕРКА на отмену
    if message.text == "❌ Отмена":
        await cancel_order_handler(message, state)
        return

    if message.text != "⏩ Пропустить":
        if not validate_year(message.text):
            await message.answer(
                "❌ Неверный год выпуска!\n"
                "Год должен быть в диапазоне от 1900 до 2025.\n"
                "Пожалуйста, введите год еще раз (или нажмите '⏩ Пропустить'):",
                reply_markup=get_skip_button()
            )
            return
        await state.update_data(car_year=int(message.text))

    await message.answer(
        "🔢 **Шаг 3 из 8**\n"
        "Введите **VIN-код** автомобиля (17 символов):\n\n"
        "*Это обязательное поле*\n"
        "*Пример: 1HGCM82633A123456*",
        reply_markup=get_cancel_button(),
        parse_mode="Markdown"
    )
    await state.set_state(OrderState.waiting_for_vin)


@router.message(OrderState.waiting_for_vin)
async def process_vin(message: Message, state: FSMContext):
    """Обрабатывает VIN код"""
    # ПРОВЕРКА на отмену
    if message.text == "❌ Отмена":
        await cancel_order_handler(message, state)
        return

    vin = normalize_vin(message.text)

    if not validate_vin(vin):
        await message.answer(
            "❌ Неверный формат VIN кода!\n\n"
            "VIN должен содержать:\n"
            "• Ровно 17 символов\n"
            "• Только буквы (A-Z, кроме I, O, Q) и цифры\n"
            "• Пример: 1HGCM82633A123456\n\n"
            "Пожалуйста, введите VIN еще раз:",
            reply_markup=get_cancel_button()
        )
        return

    await state.update_data(vin=vin)
    await message.answer(
        "📦 **Шаг 4 из 8**\n"
        "Введите **наименование детали**:\n\n"
        "*Это обязательное поле*\n"
        "*Пример: Фара правая, Тормозные колодки, Аккумулятор*",
        reply_markup=get_cancel_button(),
        parse_mode="Markdown"
    )
    await state.set_state(OrderState.waiting_for_part_name)


@router.message(OrderState.waiting_for_part_name)
async def process_part_name(message: Message, state: FSMContext):
    """Обрабатывает наименование детали"""
    # ПРОВЕРКА на отмену
    if message.text == "❌ Отмена":
        await cancel_order_handler(message, state)
        return

    part_name = message.text.strip()

    if len(part_name) < 2:
        await message.answer(
            "❌ Название детали слишком короткое!\n"
            "Пожалуйста, введите полное наименование детали:",
            reply_markup=get_cancel_button()
        )
        return

    await state.update_data(part_name=part_name)
    await message.answer(
        "🔧 **Шаг 5 из 8**\n"
        "Введите **артикул детали**:\n\n"
        "*Необязательное поле*\n"
        "*Пример: 12345-ABC, 67890-XYZ*\n"
        "*(или нажмите '⏩ Пропустить')*",
        reply_markup=get_skip_button(),
        parse_mode="Markdown"
    )
    await state.set_state(OrderState.waiting_for_part_number)


@router.message(OrderState.waiting_for_part_number)
async def process_part_number(message: Message, state: FSMContext):
    """Обрабатывает артикул детали"""
    # ПРОВЕРКА на отмену
    if message.text == "❌ Отмена":
        await cancel_order_handler(message, state)
        return

    if message.text != "⏩ Пропустить":
        part_number = message.text.strip()
        if part_number and not validate_part_number(part_number):
            await message.answer(
                "❌ Неверный формат артикула!\n\n"
                "Артикул должен:\n"
                "• Содержать только буквы, цифры, дефисы и подчеркивания\n"
                "• Быть не длиннее 50 символов\n\n"
                "Пожалуйста, введите артикул еще раз (или нажмите '⏩ Пропустить'):",
                reply_markup=get_skip_button()
            )
            return
        await state.update_data(part_number=part_number)
    else:
        await state.update_data(part_number="Не указан")

    await message.answer(
        "💬 **Шаг 6 из 8**\n"
        "Дополнительные комментарии к заказу:\n\n"
        "*Необязательное поле*\n"
        "*Пример: Нужна срочная доставка, Особые требования к установке*\n"
        "*(или нажмите '⏩ Пропустить')*",
        reply_markup=get_skip_button(),
        parse_mode="Markdown"
    )
    await state.set_state(OrderState.waiting_for_comment)


@router.message(OrderState.waiting_for_comment)
async def process_comment(message: Message, state: FSMContext):
    """Обрабатывает комментарий к заказу"""
    # ПРОВЕРКА на отмену
    if message.text == "❌ Отмена":
        await cancel_order_handler(message, state)
        return

    if message.text != "⏩ Пропустить":
        await state.update_data(customer_notes=message.text)
    else:
        await state.update_data(customer_notes=None)

    await message.answer(
        "📍 **Шаг 7 из 8**\n"
        "Введите **адрес доставки**:\n\n"
        "*Это обязательное поле*\n"
        "*Пример: г. Москва, ул. Ленина, д. 10, кв. 25*\n"
        "*(или укажите 'Самовывоз')*",
        reply_markup=get_cancel_button(),
        parse_mode="Markdown"
    )
    await state.set_state(OrderState.waiting_for_address)


@router.message(OrderState.waiting_for_address)
async def process_address(message: Message, state: FSMContext):
    """Обрабатывает адрес доставки"""
    # ПРОВЕРКА на отмену
    if message.text == "❌ Отмена":
        await cancel_order_handler(message, state)
        return

    address = message.text.strip()

    if len(address) < 3:
        await message.answer(
            "❌ Адрес слишком короткий!\n"
            "Пожалуйста, введите полный адрес доставки:",
            reply_markup=get_cancel_button()
        )
        return

    await state.update_data(delivery_address=address)
    await process_after_address(message, state)


async def process_after_address(message: Message, state: FSMContext):
    """Обрабатывает логику после ввода адреса"""
    async for session in db.get_session():
        user = await UserCRUD.get_or_create_user(
            session=session,
            telegram_id=message.from_user.id
        )

    if user and user.phone:
        await state.update_data(
            customer_phone=user.phone,
            customer_name=f"{user.first_name or ''} {user.last_name or ''}".strip()
        )
        await show_order_summary(message, state)
    else:
        await message.answer(
            "📞 **Шаг 8 из 8**\n\n"
            "**Контактные данные**\n\n"
            "Укажите телефон для связи:",
            reply_markup=get_contact_choice_keyboard()
        )
        await state.set_state(OrderState.waiting_for_contact_info)


# Обработчики контактных данных с проверкой отмены
@router.message(OrderState.waiting_for_contact_info, F.contact)
async def process_order_contact(message: Message, state: FSMContext):
    contact = message.contact

    async for session in db.get_session():
        user = await UserCRUD.update_user_contact(
            session=session,
            telegram_id=message.from_user.id,
            phone=contact.phone_number,
            first_name=contact.first_name,
            last_name=contact.last_name
        )

    await state.update_data(
        customer_phone=contact.phone_number,
        customer_name=f"{contact.first_name} {contact.last_name or ''}".strip()
    )

    await message.answer(
        f"✅ Контакт сохранен! Телефон: {contact.phone_number}"
    )
    await show_order_summary(message, state)


@router.message(OrderState.waiting_for_contact_info, F.text == "📝 Ввести телефон вручную")
async def request_manual_phone(message: Message, state: FSMContext):
    await message.answer(
        "Введите ваш номер телефона:\n\n"
        "Пример: +7 912 345-67-89 или 89123456789",
        reply_markup=get_cancel_button()
    )


@router.message(OrderState.waiting_for_contact_info, F.text == "⏩ Без телефона")
async def skip_phone(message: Message, state: FSMContext):
    await message.answer(
        "⚠️ Вы оформляете заказ без телефона.\n\n"
        "Менеджер не сможет оперативно связаться с вами для уточнения деталей."
    )
    await show_order_summary(message, state)


@router.message(OrderState.waiting_for_contact_info)
async def process_manual_phone(message: Message, state: FSMContext):
    # ПРОВЕРКА на отмену
    if message.text == "❌ Отмена":
        await cancel_order_handler(message, state)
        return

    if validate_phone(message.text):
        phone = normalize_phone(message.text)
        await state.update_data(
            customer_phone=phone,
            customer_name=message.from_user.first_name or "Пользователь"
        )

        async for session in db.get_session():
            await UserCRUD.update_user_phone(
                session=session,
                telegram_id=message.from_user.id,
                phone=phone
            )

        await message.answer(f"✅ Телефон сохранен: {phone}")
        await show_order_summary(message, state)
    else:
        await message.answer(
            "❌ Неверный формат номера телефона.\n"
            "Пожалуйста, введите номер в формате:\n"
            "+7 912 345-67-89 или 89123456789\n\n"
            "Или выберите другой способ:",
            reply_markup=get_contact_choice_keyboard()
        )


@router.message(OrderState.waiting_for_contact_info, F.text == "⏩ Без телефона")
async def skip_phone(message: Message, state: FSMContext):
    await message.answer(
        "⚠️ Вы оформляете заказ без телефона.\n\n"
        "Менеджер не сможет оперативно связаться с вами для уточнения деталей. "
        "Рекомендуем указать телефон для быстрой обработки заказа."
    )
    await show_order_summary(message, state)


@router.message(OrderState.waiting_for_contact_info)
async def process_manual_phone(message: Message, state: FSMContext):
    if validate_phone(message.text):
        phone = normalize_phone(message.text)
        await state.update_data(
            customer_phone=phone,
            customer_name=message.from_user.first_name or "Пользователь"
        )

        # Сохраняем телефон в профиль
        async for session in db.get_session():
            await UserCRUD.update_user_phone(
                session=session,
                telegram_id=message.from_user.id,
                phone=phone
            )

        await message.answer(
            f"✅ Телефон сохранен: {phone}"
        )
        await show_order_summary(message, state)
    else:
        await message.answer(
            "❌ Неверный формат номера телефона.\n"
            "Пожалуйста, введите номер в формате:\n"
            "+7 912 345-67-89 или 89123456789\n\n"
            "Или выберите другой способ:",
            reply_markup=get_contact_choice_keyboard()
        )


async def show_order_summary(message: Message, state: FSMContext):
    data = await state.get_data()

    # Форматируем значения
    car_model_display = data.get('car_model') or 'Не указана'
    car_year_display = data.get('car_year') or 'Не указан'
    part_number_display = data.get('part_number') or 'Не указан'
    customer_notes_display = data.get('customer_notes') or 'Отсутствуют'
    address_display = data.get('delivery_address') or 'Не указан'  # ДОБАВЛЕНО

    order_summary = (
        "📋 **Проверьте данные заказа:**\n\n"
        f"🚗 **Автомобиль:**\n"
        f"• Модель: {car_model_display}\n"
        f"• Год: {car_year_display}\n"
        f"• VIN: {data['vin']}\n\n"
        f"🔧 **Запчасть:**\n"
        f"• Наименование: {data['part_name']}\n"
        f"• Артикул: {part_number_display}\n\n"
        f"📍 **Адрес доставки:** {address_display}\n"  # ДОБАВЛЕНО
        f"💬 **Комментарий:** {customer_notes_display}\n"
    )

    if data.get('customer_phone'):
        order_summary += f"\n📱 **Контакт:** {data['customer_phone']}"
        if data.get('customer_name'):
            order_summary += f"\n👤 **Имя:** {data['customer_name']}"
    else:
        order_summary += "\n📱 **Контакт:** ❌ Не указан"

    order_summary += "\n\n**Подтвердите оформление заказа:**"

    await message.answer(order_summary, reply_markup=get_order_confirmation())
    await state.set_state(OrderState.confirmation)


@router.callback_query(OrderState.confirmation, F.data == "confirm_order")
async def confirm_order(callback: CallbackQuery, state: FSMContext):
    """Подтверждение и создание заказа"""
    # Сразу отвечаем на колбэк чтобы убрать "часики"
    await callback.answer()

    # Редактируем сообщение, убирая кнопки
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except Exception as e:
        print(f"Не удалось убрать кнопки: {e}")
        # Если не получилось отредактировать, просто продолжаем

    data = await state.get_data()

    async for session in db.get_session():
        user = await UserCRUD.get_or_create_user(
            session=session,
            telegram_id=callback.from_user.id
        )

        # Создаем заказ
        order = await OrderCRUD.create_order(
            session=session,
            user_id=user.id,
            vin=data['vin'],
            part_number=data.get('part_number'),
            part_name=data['part_name'],
            car_model=data.get('car_model'),
            car_year=data.get('car_year'),
            quantity=1,
            delivery_address=data.get('delivery_address'),
            customer_notes=data.get('customer_notes'),
            customer_phone=data.get('customer_phone'),
            customer_name=data.get('customer_name')
        )

    # Отправляем уведомления
    await notify_manager(order.id, callback.bot)
    await notify_customer_new_order(order.id)

    # Сообщение об успехе
    success_message = (
        "✅ **Заказ успешно создан!**\n\n"
        f"📋 **Заказ №{order.id}**\n"
        f"🔧 {data['part_name']}\n"
        f"🚗 VIN: {data['vin']}\n"
        f"📍 Адрес: {data.get('delivery_address', 'Уточняется')}\n\n"
    )

    if data.get('customer_phone'):
        success_message += "📞 Менеджер свяжется с вами в ближайшее время."
    else:
        success_message += "⚠️ **Внимание:** Вы не указали телефон. Обработка заказа может занять больше времени."

    # Отправляем новое сообщение с подтверждением
    await callback.message.answer(success_message, reply_markup=get_main_menu())
    await state.clear()


@router.callback_query(OrderState.confirmation, F.data == "cancel_order")
async def cancel_order(callback: CallbackQuery, state: FSMContext):
    """Отмена заказа"""
    # Сразу отвечаем на колбэк
    await callback.answer()

    # Убираем кнопки
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except Exception as e:
        print(f"Не удалось убрать кнопки: {e}")

    # Отправляем сообщение об отмене
    await callback.message.answer(
        "❌ Заказ отменен.",
        reply_markup=get_main_menu()
    )
    await state.clear()


@router.message(F.text == "❌ Отмена")
async def cancel_handler(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state is None:
        return

    await state.clear()
    await message.answer(
        "Действие отменено.",
        reply_markup=get_main_menu()
    )