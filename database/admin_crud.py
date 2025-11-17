from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc, extract
from sqlalchemy.orm import selectinload
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import pytz

from .models import User, Order

MOSCOW_TZ = pytz.timezone('Europe/Moscow')


class AdminCRUD:

    @staticmethod
    async def get_extended_stats(session: AsyncSession, period: str = "today") -> Dict:
        """Расширенная статистика с фильтрацией по периодам"""
        # Определяем временные диапазоны
        now = datetime.now(MOSCOW_TZ)

        if period == "today":
            start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end_date = now
        elif period == "week":
            start_date = now - timedelta(days=7)
            end_date = now
        elif period == "month":
            start_date = now - timedelta(days=30)
            end_date = now
        else:  # all time
            start_date = datetime(2025, 1, 1)  # Начальная дата
            end_date = now

        # Общая статистика
        total_orders = await session.execute(
            select(func.count(Order.id)).where(Order.created_at.between(start_date, end_date))
        )
        total_orders_count = total_orders.scalar() or 0

        # Статистика по статусам
        status_stats = await session.execute(
            select(Order.status, func.count(Order.id))
            .where(Order.created_at.between(start_date, end_date))
            .group_by(Order.status)
        )
        status_counts = dict(status_stats.all())

        # Новые пользователи за период
        new_users = await session.execute(
            select(func.count(User.id)).where(User.registration_date.between(start_date, end_date))
        )
        new_users_count = new_users.scalar() or 0

        # Активные пользователи (делали заказы за период)
        active_users = await session.execute(
            select(func.count(func.distinct(Order.user_id)))
            .where(Order.created_at.between(start_date, end_date))
        )
        active_users_count = active_users.scalar() or 0

        # Среднее время обработки заказа
        avg_processing = await session.execute(
            select(func.avg(Order.updated_at - Order.created_at))
            .where(Order.status == 'delivered')
            .where(Order.created_at.between(start_date, end_date))
        )
        avg_processing_time = avg_processing.scalar()

        # Статистика по дням (для графиков)
        daily_stats = await session.execute(
            select(
                func.date(Order.created_at).label('date'),
                func.count(Order.id).label('count')
            )
            .where(Order.created_at.between(start_date, end_date))
            .group_by(func.date(Order.created_at))
            .order_by(desc('date'))
            .limit(30)
        )
        daily_orders = {str(row.date): row.count for row in daily_stats.all()}

        return {
            'period': period,
            'total_orders': total_orders_count,
            'status_counts': status_counts,
            'new_users': new_users_count,
            'active_users': active_users_count,
            'avg_processing_time': avg_processing_time,
            'daily_orders': daily_orders,
            'period_start': start_date,
            'period_end': end_date
        }

    @staticmethod
    async def get_urgent_orders(session: AsyncSession, hours: int = 24) -> List[Order]:
        """Срочные заказы (новые за последние N часов)"""
        time_threshold = datetime.now(MOSCOW_TZ) - timedelta(hours=hours)

        result = await session.execute(
            select(Order)
            .where(Order.status == 'pending')
            .where(Order.created_at >= time_threshold)
            .order_by(desc(Order.created_at))
            .options(selectinload(Order.user))
        )
        return result.scalars().all()

    @staticmethod
    async def get_users_stats(session: AsyncSession) -> Dict:
        """Статистика по пользователям"""
        # Общее количество пользователей
        total_users = await session.execute(select(func.count(User.id)))
        total_users_count = total_users.scalar() or 0

        # Пользователи с заказами
        users_with_orders = await session.execute(
            select(func.count(func.distinct(Order.user_id)))
        )
        users_with_orders_count = users_with_orders.scalar() or 0

        # Новые пользователи за сегодня
        today_start = datetime.now(MOSCOW_TZ).replace(hour=0, minute=0, second=0, microsecond=0)
        new_users_today = await session.execute(
            select(func.count(User.id)).where(User.registration_date >= today_start)
        )
        new_users_today_count = new_users_today.scalar() or 0

        # Активные пользователи (за последнюю неделю)
        week_ago = datetime.now(MOSCOW_TZ) - timedelta(days=7)
        active_users = await session.execute(
            select(func.count(User.id)).where(User.last_activity >= week_ago)
        )
        active_users_count = active_users.scalar() or 0

        # Пользователи с контактами
        users_with_contacts = await session.execute(
            select(func.count(User.id)).where(User.phone.isnot(None))
        )
        users_with_contacts_count = users_with_contacts.scalar() or 0

        return {
            'total_users': total_users_count,
            'users_with_orders': users_with_orders_count,
            'new_users_today': new_users_today_count,
            'active_users': active_users_count,
            'users_with_contacts': users_with_contacts_count,
            'conversion_rate': round((users_with_orders_count / total_users_count * 100),
                                     2) if total_users_count > 0 else 0
        }

    @staticmethod
    async def get_orders_with_users(session: AsyncSession, page: int = 1, per_page: int = 20,
                                    status: str = None, user_id: int = None) -> Tuple[List[Order], int]:
        """Получение заказов с информацией о пользователях с пагинацией"""
        query = select(Order).options(selectinload(Order.user))

        # Фильтры
        if status:
            query = query.where(Order.status == status)
        if user_id:
            query = query.where(Order.user_id == user_id)

        # Общее количество для пагинации
        total_query = select(func.count(Order.id))
        if status:
            total_query = total_query.where(Order.status == status)
        if user_id:
            total_query = total_query.where(Order.user_id == user_id)

        total_result = await session.execute(total_query)
        total_count = total_result.scalar() or 0

        # Данные с пагинацией
        offset = (page - 1) * per_page
        query = query.order_by(desc(Order.created_at)).offset(offset).limit(per_page)

        result = await session.execute(query)
        orders = result.scalars().all()

        return orders, total_count

    @staticmethod
    async def get_user_detailed_stats(session: AsyncSession, user_id: int) -> Dict:
        """Детальная статистика по пользователю"""
        # Информация о пользователе
        user_result = await session.execute(select(User).where(User.id == user_id))
        user = user_result.scalar_one_or_none()

        if not user:
            return {}

        # Заказы пользователя
        orders_result = await session.execute(
            select(Order).where(Order.user_id == user_id).order_by(desc(Order.created_at))
        )
        orders = orders_result.scalars().all()

        # Статистика по статусам
        status_stats = await session.execute(
            select(Order.status, func.count(Order.id))
            .where(Order.user_id == user_id)
            .group_by(Order.status)
        )
        status_counts = dict(status_stats.all())

        # Средняя стоимость заказа (если есть цена)
        avg_price = await session.execute(
            select(func.avg(Order.price)).where(Order.user_id == user_id).where(Order.price.isnot(None))
        )
        avg_order_price = avg_price.scalar()

        # Первый и последний заказ
        first_order = await session.execute(
            select(Order).where(Order.user_id == user_id).order_by(Order.created_at).limit(1)
        )
        first_order_obj = first_order.scalar_one_or_none()

        return {
            'user': user,
            'total_orders': len(orders),
            'status_counts': status_counts,
            'avg_order_price': avg_order_price,
            'first_order': first_order_obj,
            'last_order': orders[0] if orders else None,
            'orders': orders[:10]  # Последние 10 заказов
        }

    @staticmethod
    async def get_orders_analytics(session: AsyncSession, days: int = 30) -> Dict:
        """Аналитика заказов за период"""
        start_date = datetime.now(MOSCOW_TZ) - timedelta(days=days)

        # Статистика по дням
        daily_stats = await session.execute(
            select(
                func.date(Order.created_at).label('date'),
                func.count(Order.id).label('total'),
                func.count(case((Order.status == 'delivered', 1))).label('completed'),
                func.avg(Order.price).label('avg_price')
            )
            .where(Order.created_at >= start_date)
            .group_by(func.date(Order.created_at))
            .order_by(desc('date'))
        )

        analytics_data = []
        for row in daily_stats.all():
            analytics_data.append({
                'date': row.date,
                'total': row.total,
                'completed': row.completed or 0,
                'completion_rate': round((row.completed / row.total * 100), 2) if row.total > 0 else 0,
                'avg_price': float(row.avg_price or 0)
            })

        # Популярные запчасти
        popular_parts = await session.execute(
            select(
                Order.part_name,
                func.count(Order.id).label('count')
            )
            .where(Order.created_at >= start_date)
            .where(Order.part_name.isnot(None))
            .group_by(Order.part_name)
            .order_by(desc('count'))
            .limit(10)
        )

        popular_parts_list = [{'part': row.part_name, 'count': row.count} for row in popular_parts.all()]

        return {
            'period_days': days,
            'daily_analytics': analytics_data,
            'popular_parts': popular_parts_list,
            'total_period_orders': sum(item['total'] for item in analytics_data),
            'avg_daily_orders': round(sum(item['total'] for item in analytics_data) / len(analytics_data),
                                      2) if analytics_data else 0
        }

    @staticmethod
    async def search_orders(session: AsyncSession, query: str) -> List[Order]:
        """Поиск заказов по VIN, артикулу, имени клиента"""
        search_term = f"%{query}%"

        result = await session.execute(
            select(Order)
            .options(selectinload(Order.user))
            .where(or_(
                Order.vin.ilike(search_term),
                Order.part_number.ilike(search_term),
                Order.part_name.ilike(search_term),
                Order.customer_name.ilike(search_term),
                Order.customer_phone.ilike(search_term)
            ))
            .order_by(desc(Order.created_at))
            .limit(50)
        )
        return result.scalars().all()

    @staticmethod
    async def get_admin_dashboard_data(session: AsyncSession) -> Dict:
        """Данные для главной панели администратора"""
        today_start = datetime.now(MOSCOW_TZ).replace(hour=0, minute=0, second=0, microsecond=0)

        # Заказы за сегодня
        today_orders = await session.execute(
            select(func.count(Order.id)).where(Order.created_at >= today_start)
        )
        today_orders_count = today_orders.scalar() or 0

        # Новые заказы (ожидают обработки)
        pending_orders = await session.execute(
            select(func.count(Order.id)).where(Order.status == 'pending')
        )
        pending_orders_count = pending_orders.scalar() or 0

        # Заказы в доставке
        shipping_orders = await session.execute(
            select(func.count(Order.id)).where(Order.status == 'shipped')
        )
        shipping_orders_count = shipping_orders.scalar() or 0

        # Новые пользователи за сегодня
        new_users_today = await session.execute(
            select(func.count(User.id)).where(User.registration_date >= today_start)
        )
        new_users_today_count = new_users_today.scalar() or 0

        # Срочные заказы (последние 2 часа)
        urgent_threshold = datetime.now(MOSCOW_TZ) - timedelta(hours=2)
        urgent_orders = await session.execute(
            select(Order)
            .where(Order.status == 'pending')
            .where(Order.created_at >= urgent_threshold)
            .order_by(desc(Order.created_at))
            .options(selectinload(Order.user))
            .limit(5)
        )
        urgent_orders_list = urgent_orders.scalars().all()

        return {
            'today_orders': today_orders_count,
            'pending_orders': pending_orders_count,
            'shipping_orders': shipping_orders_count,
            'new_users_today': new_users_today_count,
            'urgent_orders': urgent_orders_list
        }


# Для SQLAlchemy case (добавьте в импорты)
from sqlalchemy import case