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
from utils.rate_limit import rate_limit

router = Router()


@router.message(F.text == "🛒 Сделать заказ")
@rate_limit(1)
async def start_order(message: Message, state: FSMContext):
    """Начало оформления заказа"""
    await message.answer(
        "🚗 **Оформление заказа**\n\n"
        "Давайте соберем информацию о вашем автомобиле и нужной запчасти.\n\n"
        "📝 **Шаг 1 из 7**\n"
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
    if message.text != "⏩ Пропустить":
        await state.update_data(car_model=message.text)

    await message.answer(
        "📅 **Шаг 2 из 7**\n"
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
        "🔢 **Шаг 3 из 7**\n"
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
        "📦 **Шаг 4 из 7**\n"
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
        "🔧 **Шаг 5 из 7**\n"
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
        await state.update_data(part_number=None)

    await message.answer(
        "💬 **Шаг 6 из 7**\n"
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
    if message.text != "⏩ Пропустить":
        await state.update_data(customer_notes=message.text)
    else:
        await state.update_data(customer_notes=None)

    # После комментария переходим к контактным данным
    await process_after_comment(message, state)


async def process_after_comment(message: Message, state: FSMContext):
    """Обрабатывает логику после ввода комментария"""
    # Проверяем, есть ли у пользователя телефон в профиле
    async for session in db.get_session():
        user = await UserCRUD.get_or_create_user(
            session=session,
            telegram_id=message.from_user.id
        )

    if user and user.phone:
        # Если телефон есть, используем его и переходим к подтверждению
        await state.update_data(
            customer_phone=user.phone,
            customer_name=f"{user.first_name or ''} {user.last_name or ''}".strip()
        )
        await show_order_summary(message, state)
    else:
        # Если телефона нет, предлагаем указать контактные данные
        await message.answer(
            "📞 **Шаг 7 из 7**\n\n"
            "**Контактные данные**\n\n"
            "Укажите телефон для связи - это поможет менеджеру быстро связаться с вами "
            "для уточнения деталей заказа.\n\n"
            "💡 **Это необязательно, но очень рекомендуется!**",
            reply_markup=get_contact_choice_keyboard()
        )
        await state.set_state(OrderState.waiting_for_contact_info)


# Обработчики контактных данных (остаются без изменений)
@router.message(OrderState.waiting_for_contact_info, F.contact)
async def process_order_contact(message: Message, state: FSMContext):
    contact = message.contact

    # Обновляем профиль пользователя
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
        f"✅ Контакт сохранен! Телефон: {contact.phone_number}",
        reply_markup=get_cancel_button()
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
    """Показывает сводку заказа и запрашивает подтверждение"""
    # Получаем данные для сводки
    data = await state.get_data()

    # Форматируем значения для отображения
    car_model_display = data.get('car_model') or 'Не указана'
    car_year_display = data.get('car_year') or 'Не указан'
    part_number_display = data.get('part_number') or 'Не указан'
    customer_notes_display = data.get('customer_notes') or 'Отсутствуют'

    # Формируем сводку заказа
    order_summary = (
        "📋 **Проверьте данные заказа:**\n\n"
        f"🚗 **Автомобиль:**\n"
        f"• Модель: {car_model_display}\n"
        f"• Год: {car_year_display}\n"
        f"• VIN: {data['vin']}\n\n"
        f"🔧 **Запчасть:**\n"
        f"• Наименование: {data['part_name']}\n"
        f"• Артикул: {part_number_display}\n\n"
        f"💬 **Комментарий:** {customer_notes_display}\n"
    )

    # Добавляем контактные данные, если есть
    if data.get('customer_phone'):
        order_summary += f"\n📱 **Контакт:** {data['customer_phone']}"
        if data.get('customer_name'):
            order_summary += f"\n👤 **Имя:** {data['customer_name']}"
    else:
        order_summary += "\n📱 **Контакт:** ❌ Не указан"

    if not data.get('customer_phone'):
        order_summary += "\n\n⚠️ **Внимание:** Без телефона обработка заказа может занять больше времени.\n"

    order_summary += "\n\n**Подтвердите оформление заказа:**"

    await message.answer(order_summary, reply_markup=get_order_confirmation())
    await state.set_state(OrderState.confirmation)


@router.callback_query(OrderState.confirmation, F.data == "confirm_order")
async def confirm_order(callback: CallbackQuery, state: FSMContext):
    """Подтверждение и создание заказа"""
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
            part_number=data.get('part_number'),
            part_name=data['part_name'],
            car_model=data.get('car_model'),
            car_year=data.get('car_year'),
            quantity=1,  # По умолчанию 1
            delivery_address="Уточняется",  # Адрес будет уточнен менеджером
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
            "✅ **Заказ успешно создан!**\n\n"
            f"📋 **Заказ №{order.id}**\n"
            f"🔧 {data['part_name']}\n"
            f"🚗 VIN: {data['vin']}\n\n"
            "📞 Менеджер свяжется с вами в ближайшее время для уточнения деталей и адреса доставки."
        )
    else:
        success_message = (
            "✅ **Заказ успешно создан!**\n\n"
            f"📋 **Заказ №{order.id}**\n"
            f"🔧 {data['part_name']}\n"
            f"🚗 VIN: {data['vin']}\n\n"
            "⚠️ **Обратите внимание:** Вы не указали телефон для связи. "
            "Менеджер обработает ваш заказ, но для уточнения деталей может потребоваться "
            "дополнительное время. Рекомендуем указать телефон в следующем заказе."
        )

    await callback.message.answer(success_message, reply_markup=get_main_menu())
    await state.clear()


@router.callback_query(OrderState.confirmation, F.data == "cancel_order")
async def cancel_order(callback: CallbackQuery, state: FSMContext):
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