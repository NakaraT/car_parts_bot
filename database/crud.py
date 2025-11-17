from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func, desc
from datetime import datetime, timedelta
from .models import User, Order



class UserCRUD:
    @staticmethod
    async def get_or_create_user(session: AsyncSession, telegram_id: int, username: str = None,
                                 first_name: str = None, last_name: str = None) -> User:
        result = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()

        if not user:
            user = User(
                telegram_id=telegram_id,
                username=username,
                first_name=first_name,
                last_name=last_name,
                registration_date=datetime.utcnow(),
                last_activity=datetime.utcnow()
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)
        else:
            user.last_activity = datetime.utcnow()
            await session.commit()

        return user

    @staticmethod
    async def mark_order_completed(session: AsyncSession, user_id: int):
        """Отмечает, что пользователь сделал заказ"""
        await session.execute(
            update(User)
            .where(User.id == user_id)
            .values(has_completed_order=True, last_activity=datetime.utcnow())
        )
        await session.commit()

    @staticmethod
    async def update_user_phone(session: AsyncSession, telegram_id: int, phone: str) -> User:
        result = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()

        if user:
            user.phone = phone
            user.last_activity = datetime.utcnow()
            await session.commit()
            await session.refresh(user)

        return user

    @staticmethod
    async def update_user_contact(session: AsyncSession, telegram_id: int, phone: str,
                                  first_name: str, last_name: str = None) -> User:
        """Обновляет данные пользователя при отправке контакта"""
        result = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()

        if user:
            user.phone = phone
            user.first_name = first_name
            user.last_name = last_name
            user.shared_contact = True  # Отмечаем, что контакт был предоставлен
            user.last_activity = datetime.utcnow()
            await session.commit()
            await session.refresh(user)

        return user

    @staticmethod
    async def get_user_stats(session: AsyncSession, telegram_id: int) -> dict:
        """Получает статистику пользователя"""
        result = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()

        if not user:
            return {}

        # Считаем количество заказов пользователя
        orders_count = await session.execute(
            select(Order).where(Order.user_id == user.id)
        )
        orders = orders_count.scalars().all()

        return {
            'user': user,
            'total_orders': len(orders),
            'pending_orders': len([o for o in orders if o.status == 'pending']),
            'completed_orders': len([o for o in orders if o.status == 'delivered']),
        }

    @staticmethod
    async def get_admin_users(session: AsyncSession):
        """Получает всех администраторов"""
        try:
            result = await session.execute(
                select(User).where(User.is_admin == True)
            )
            return result.scalars().all()
        except Exception:
            return []

    @staticmethod
    async def set_admin(session: AsyncSession, telegram_id: int, is_admin: bool = True):
        """Назначает или снимает администратора"""
        await session.execute(
            update(User)
            .where(User.telegram_id == telegram_id)
            .values(is_admin=is_admin, last_activity=datetime.utcnow())
        )
        await session.commit()

class OrderCRUD:
    @staticmethod
    async def create_order(session: AsyncSession, user_id: int, vin: str, part_number: str,
                           delivery_address: str, part_name: str = None, car_model: str = None,
                           car_year: int = None, quantity: int = 1, customer_notes: str = None,
                           customer_phone: str = None, customer_name: str = None) -> Order:

        # ИСПРАВЛЕНИЕ: Если part_number None, устанавливаем значение по умолчанию
        if part_number is None:
            part_number = "Не указан"

        order = Order(
            user_id=user_id,
            vin=vin,
            part_number=part_number,  # Теперь никогда не будет None
            part_name=part_name,
            car_model=car_model,
            car_year=car_year,
            quantity=quantity,
            delivery_address=delivery_address,
            customer_notes=customer_notes,
            customer_phone=customer_phone,
            customer_name=customer_name
        )

        session.add(order)
        await session.commit()
        await session.refresh(order)

        await UserCRUD.mark_order_completed(session, user_id)
        return order

    @staticmethod
    async def get_user_orders(session: AsyncSession, user_id: int):
        result = await session.execute(
            select(Order).where(Order.user_id == user_id).order_by(Order.created_at.desc())
        )
        return result.scalars().all()

    @staticmethod
    async def get_pending_orders(session: AsyncSession):
        result = await session.execute(
            select(Order).where(Order.status == 'pending').order_by(Order.created_at.desc())
        )
        return result.scalars().all()

    @staticmethod
    async def get_all_orders(session: AsyncSession, limit: int = 50, offset: int = 0):
        """Получает все заказы с пагинацией"""
        result = await session.execute(
            select(Order)
            .order_by(desc(Order.created_at))
            .limit(limit)
            .offset(offset)
        )
        return result.scalars().all()

    @staticmethod
    async def get_orders_by_status(session: AsyncSession, status: str):
        """Получает заказы по статусу"""
        result = await session.execute(
            select(Order)
            .where(Order.status == status)
            .order_by(desc(Order.created_at))
        )
        return result.scalars().all()

    @staticmethod
    async def update_order_status(session: AsyncSession, order_id: int, status: str = None,
                                  manager_id: int = None, manager_notes: str = None):
        """Обновляет статус заказа и/или комментарий менеджера"""
        try:
            # Проверяем существование пользователя если указан manager_id
            user_exists = True
            if manager_id:
                result = await session.execute(
                    select(User).where(User.telegram_id == manager_id)
                )
                user = result.scalar_one_or_none()
                if not user:
                    manager_id = None
                    user_exists = False

            update_data = {
                'updated_at': datetime.utcnow()
            }

            if status is not None:  # Если статус передан, обновляем его
                update_data['status'] = status

            if manager_id and user_exists:
                update_data['manager_id'] = manager_id

            if manager_notes is not None:  # Если комментарий передан, обновляем его
                update_data['manager_notes'] = manager_notes

            await session.execute(
                update(Order)
                .where(Order.id == order_id)
                .values(**update_data)
            )
            await session.commit()

            print(f"✅ Статус заказа {order_id} обновлен: {status if status else 'только комментарий'}")
            return user_exists

        except Exception as e:
            print(f"❌ Ошибка при обновлении статуса заказа {order_id}: {e}")
            await session.rollback()
            return False

    @staticmethod
    async def get_order_with_user(session: AsyncSession, order_id: int):
        """Получает заказ с информацией о пользователе"""
        # Получаем заказ
        order_result = await session.execute(
            select(Order).where(Order.id == order_id)
        )
        order = order_result.scalar_one_or_none()

        if not order:
            return None

        # Получаем пользователя
        user_result = await session.execute(
            select(User).where(User.id == order.user_id)
        )
        user = user_result.scalar_one_or_none()

        return (order, user) if user else (order, None)

    @staticmethod
    async def get_orders_stats(session: AsyncSession):
        """Получает статистику по заказам"""
        try:
            # Общее количество заказов
            total_orders = await session.execute(select(func.count(Order.id)))
            total = total_orders.scalar() or 0

            # Заказы по статусам
            status_stats = await session.execute(
                select(Order.status, func.count(Order.id))
                .group_by(Order.status)
            )
            status_counts = dict(status_stats.all()) if status_stats else {}

            # Заказы за последние 7 дней
            week_ago = datetime.utcnow() - timedelta(days=7)
            recent_orders = await session.execute(
                select(func.count(Order.id))
                .where(Order.created_at >= week_ago)
            )
            recent_count = recent_orders.scalar() or 0

            return {
                'total_orders': total,
                'status_counts': status_counts,
                'recent_orders': recent_count
            }
        except Exception:
            return {
                'total_orders': 0,
                'status_counts': {},
                'recent_orders': 0
            }