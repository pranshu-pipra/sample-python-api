"""
Simple in-memory database for the sample API.
In a real app this would be SQLAlchemy / PostgreSQL.
"""

from datetime import datetime
from app.models import (
    User,
    UserCreate,
    Order,
    OrderCreate,
    OrderStatus,
)


class InMemoryDB:
    """Simple in-memory store for demo purposes."""

    def __init__(self):
        self._users: dict[int, User] = {}
        self._orders: dict[int, Order] = {}
        self._next_user_id = 1
        self._next_order_id = 1

    def create_user(self, data: UserCreate) -> User:
        user = User(
            id=self._next_user_id,
            name=data.name,
            email=data.email,
            created_at=datetime.utcnow(),
        )
        self._users[user.id] = user
        self._next_user_id += 1
        return user

    def get_user(self, user_id: int) -> User | None:
        return self._users.get(user_id)

    def list_users(self) -> list[User]:
        return list(self._users.values())

    def create_order(self, data: OrderCreate) -> Order:
        total = sum(item.quantity * item.unit_price for item in data.items)

        order = Order(
            id=self._next_order_id,
            user_id=data.user_id,
            items=data.items,
            total=round(total, 2),
            status=OrderStatus.PENDING,
            created_at=datetime.utcnow(),
        )
        self._orders[order.id] = order
        self._next_order_id += 1
        return order

    def get_order(self, order_id: int) -> Order | None:
        return self._orders.get(order_id)

    def list_orders(self) -> list[Order]:
        return list(self._orders.values())

    def update_order_status(self, order_id: int, status: OrderStatus) -> Order | None:
        order = self._orders.get(order_id)
        if order:
            order.status = status
        return order


# Global database instance
db = InMemoryDB()
