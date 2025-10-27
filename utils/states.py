from aiogram.fsm.state import State, StatesGroup

class RegistrationState(StatesGroup):
    waiting_for_name = State()
    waiting_for_phone = State()
    waiting_for_contact = State()

class OrderState(StatesGroup):
    waiting_for_car_model = State()      # Модель/марка
    waiting_for_car_year = State()       # Год
    waiting_for_vin = State()            # VIN (обязательно)
    waiting_for_part_name = State()      # Наименование детали (обязательно)
    waiting_for_part_number = State()    # Артикул (не обязательно)
    waiting_for_comment = State()        # Комментарий (не обязательно)
    waiting_for_contact_info = State()   # Контактные данные
    confirmation = State()               # Подтверждение

class ProfileState(StatesGroup):
    viewing_profile = State()
    editing_phone = State()

class AdminState(StatesGroup):
    main_menu = State()
    viewing_orders = State()
    viewing_order_detail = State()
    adding_manager_notes = State()
    viewing_stats = State()