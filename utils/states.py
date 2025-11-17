from aiogram.fsm.state import State, StatesGroup

class RegistrationState(StatesGroup):
    waiting_for_name = State()
    waiting_for_phone = State()
    waiting_for_contact = State()

class OrderState(StatesGroup):
    waiting_for_car_model = State()
    waiting_for_car_year = State()
    waiting_for_vin = State()
    waiting_for_part_name = State()
    waiting_for_part_number = State()
    waiting_for_comment = State()
    waiting_for_address = State()
    waiting_for_contact_info = State()
    confirmation = State()

class ProfileState(StatesGroup):
    viewing_profile = State()
    editing_phone = State()

class AdminState(StatesGroup):
    main_menu = State()
    viewing_orders = State()
    viewing_order_detail = State()
    adding_manager_notes = State()
    viewing_stats = State()