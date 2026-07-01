"""
Pydantic models for the Order Management API.
"""

from datetime import datetime
from enum import Enum
from pydantic import BaseModel, EmailStr


class OrderStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class UserCreate(BaseModel):
    name: str
    email: EmailStr


class User(BaseModel):
    id: int
    name: str
    email: str
    created_at: datetime


class OrderItem(BaseModel):
    product_name: str
    quantity: int
    unit_price: float


class OrderCreate(BaseModel):
    user_id: int
    items: list[OrderItem]


class Order(BaseModel):
    id: int
    user_id: int
    items: list[OrderItem]
    total: float
    status: OrderStatus
    created_at: datetime
