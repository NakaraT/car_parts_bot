import re


def validate_vin(vin: str) -> bool:
    """Проверяет корректность VIN номера"""
    if not vin or len(vin) != 17:
        return False

    # Базовые проверки VIN (исключаем I, O, Q)
    vin_pattern = re.compile(r'^[A-HJ-NPR-Z0-9]{17}$')
    return bool(vin_pattern.match(vin.upper()))


def validate_phone(phone: str) -> bool:
    """Проверяет корректность номера телефона"""
    # Убираем все пробелы, дефисы и скобки для проверки
    cleaned_phone = re.sub(r'[\s\-\(\)]', '', phone)

    phone_pattern = re.compile(r'^(\+7|7|8)?[489][0-9]{9}$')
    if phone_pattern.match(cleaned_phone):
        return True

    # Дополнительная проверка для российских номеров
    ru_phone_pattern = re.compile(
        r'^(\+7|7|8)?[\s\-]?\(?[489][0-9]{2}\)?[\s\-]?[0-9]{3}[\s\-]?[0-9]{2}[\s\-]?[0-9]{2}$'
    )
    return bool(ru_phone_pattern.match(phone))


def validate_year(year: str) -> bool:
    """Проверяет корректность года выпуска автомобиля"""
    try:
        year_int = int(year)
        return 1900 <= year_int <= 2025
    except ValueError:
        return False


def validate_quantity(quantity: str) -> bool:
    """Проверяет корректность количества"""
    try:
        quantity_int = int(quantity)
        return 1 <= quantity_int <= 100
    except ValueError:
        return False


def validate_part_number(part_number: str) -> bool:
    """Проверяет корректность артикула запчасти"""
    if not part_number or len(part_number) > 50:
        return False

    # Артикул может содержать буквы, цифры, дефисы, подчеркивания
    part_pattern = re.compile(r'^[A-Za-z0-9\-_]+$')
    return bool(part_pattern.match(part_number))


def normalize_phone(phone: str) -> str:
    """Нормализует номер телефона к формату +7XXXXXXXXXX"""
    # Убираем все нецифровые символы
    digits = re.sub(r'\D', '', phone)

    # Если номер начинается с 8, заменяем на +7
    if digits.startswith('8'):
        digits = '7' + digits[1:]

    # Если номер начинается с 7 или уже с +7
    if digits.startswith('7') and len(digits) == 11:
        return '+' + digits

    # Если номер без кода страны
    if len(digits) == 10:
        return '+7' + digits

    return phone


def normalize_vin(vin: str) -> str:
    """Нормализует VIN код (приводит к верхнему регистру)"""
    return vin.upper().strip()