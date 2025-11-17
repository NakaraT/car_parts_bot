from sqlalchemy import Column, Integer, String, BigInteger, DateTime, Boolean, Text, Float, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import pytz

# Создаем Base здесь
Base = declarative_base()

# Московская временная зона
MOSCOW_TZ = pytz.timezone('Europe/Moscow')

def get_moscow_time():
    """Возвращает текущее время в московском часовом поясе как naive datetime"""
    return datetime.now(MOSCOW_TZ).replace(tzinfo=None)

class User(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False)
    username = Column(String(100))
    first_name = Column(String(100))
    last_name = Column(String(100))
    phone = Column(String(20))
    registration_date = Column(DateTime, default=get_moscow_time)
    last_activity = Column(DateTime, default=get_moscow_time)
    is_active = Column(Boolean, default=True)
    shared_contact = Column(Boolean, default=False)
    has_completed_order = Column(Boolean, default=False)
    is_admin = Column(Boolean, default=False)

class Order(Base):
    __tablename__ = 'orders'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    vin = Column(String(17), nullable=False)
    part_number = Column(String(50), nullable=False)
    part_name = Column(String(200))
    car_model = Column(String(100))
    car_year = Column(Integer)
    quantity = Column(Integer, default=1)
    price = Column(Float)
    delivery_address = Column(Text, nullable=False)
    customer_notes = Column(Text)
    customer_phone = Column(String(20))
    customer_name = Column(String(100))
    status = Column(String(20), default='pending')
    manager_id = Column(Integer, nullable=True)
    manager_notes = Column(Text)
    created_at = Column(DateTime, default=get_moscow_time)
    updated_at = Column(DateTime, default=get_moscow_time, onupdate=get_moscow_time)

    def get_status_display(self):
        """Возвращает русское отображение статуса"""
        status_map = {
            'pending': '⏳ Ожидает обработки',
            'confirmed': '✅ Подтвержден',
            'in_progress': '🔄 В работе',
            'shipped': '🚚 В доставке',
            'delivered': '📦 Доставлен',
            'cancelled': '❌ Отменен'
        }
        return status_map.get(self.status, self.status)

    def get_status_emoji(self):
        """Возвращает эмодзи для статуса"""
        emoji_map = {
            'pending': '⏳',
            'confirmed': '✅',
            'in_progress': '🔄',
            'shipped': '🚚',
            'delivered': '📦',
            'cancelled': '❌'
        }
        return emoji_map.get(self.status, '❓')