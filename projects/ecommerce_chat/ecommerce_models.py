from pydantic import BaseModel, EmailStr, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
import uuid
class UserRole(str, Enum):
    CUSTOMER = "customer"
    ADMIN = "admin"
    SUPPORT = "support"
class OrderPriority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"
class PaymentStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"
class Payment(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    order_id: str = Field(..., description="ID замовлення")
    amount: Decimal = Field(..., ge=0.01, decimal_places=2, description="Сума платежу")
    currency: str = Field(default="UAH", description="Валюта")
    payment_method: str = Field(..., description="Спосіб оплати")
    status: PaymentStatus = Field(default=PaymentStatus.PENDING)
    transaction_id: Optional[str] = Field(None, description="ID транзакції в платіжній системі")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    processed_at: Optional[datetime] = Field(None, description="Час обробки платежу")
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            Decimal: lambda v: float(v)
        }
class OrderExtended(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    product_name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000, description="Опис продукту")
    category: Optional[str] = Field(None, description="Категорія продукту")
    quantity: int = Field(default=1, ge=1)
    unit_price: Decimal = Field(..., ge=0.01, decimal_places=2)
    discount_percent: Optional[Decimal] = Field(None, ge=0, le=100, decimal_places=2)
    tax_percent: Optional[Decimal] = Field(default=Decimal("20.00"), ge=0, le=100, decimal_places=2)
    status: str = Field(default="pending")
    priority: OrderPriority = Field(default=OrderPriority.NORMAL)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expected_delivery: Optional[datetime] = Field(None, description="Очікувана дата доставки")
    subtotal: Optional[Decimal] = Field(None, description="Сума без знижки та податку")
    discount_amount: Optional[Decimal] = Field(None, description="Сума знижки")
    tax_amount: Optional[Decimal] = Field(None, description="Сума податку")
    total_price: Optional[Decimal] = Field(None, description="Загальна сума")
    payment: Optional[Payment] = Field(None, description="Інформація про платіж")
    @validator('product_name')
    def validate_product_name(cls, v):
        if not v.strip():
            raise ValueError('Назва продукту не може бути порожньою')
        return v.strip()
    def calculate_totals(self):
        self.subtotal = Decimal(str(self.quantity)) * self.unit_price
        if self.discount_percent:
            self.discount_amount = self.subtotal * (self.discount_percent / 100)
        else:
            self.discount_amount = Decimal("0.00")
        amount_after_discount = self.subtotal - self.discount_amount
        if self.tax_percent:
            self.tax_amount = amount_after_discount * (self.tax_percent / 100)
        else:
            self.tax_amount = Decimal("0.00")
        self.total_price = amount_after_discount + self.tax_amount
        return self
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            Decimal: lambda v: float(v)
        }
class UserExtended(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr = Field(...)
    phone: Optional[str] = Field(None, description="Номер телефону")
    role: UserRole = Field(default=UserRole.CUSTOMER)
    is_active: bool = Field(default=True)
    address_line1: Optional[str] = Field(None, max_length=200)
    address_line2: Optional[str] = Field(None, max_length=200)
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    country: str = Field(default="Ukraine", max_length=100)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_login: Optional[datetime] = Field(None)
    orders: List[OrderExtended] = Field(default=[])
    total_orders_count: Optional[int] = Field(None)
    total_orders_value: Optional[Decimal] = Field(None)
    average_order_value: Optional[Decimal] = Field(None)
    def calculate_statistics(self):
        self.total_orders_count = len(self.orders)
        if self.orders:
            for order in self.orders:
                order.calculate_totals()
            total_value = sum(order.total_price or 0 for order in self.orders)
            self.total_orders_value = total_value
            self.average_order_value = total_value / len(self.orders) if self.orders else Decimal("0.00")
        else:
            self.total_orders_value = Decimal("0.00")
            self.average_order_value = Decimal("0.00")
        return self
    @validator('name')
    def validate_name(cls, v):
        if not v.strip():
            raise ValueError('Ім\'я не може бути порожнім')
        return v.strip()
    @validator('phone')
    def validate_phone(cls, v):
        if v and not v.replace('+', '').replace('-', '').replace(' ', '').replace('(', '').replace(')', '').isdigit():
            raise ValueError('Неправильний формат телефону')
        return v
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            Decimal: lambda v: float(v)
        }
class SalesStatistics(BaseModel):
    period: str = Field(..., description="Період статистики")
    total_orders: int = Field(default=0)
    total_revenue: Decimal = Field(default=Decimal("0.00"))
    average_order_value: Decimal = Field(default=Decimal("0.00"))
    top_products: List[Dict[str, Any]] = Field(default=[])
    orders_by_status: Dict[str, int] = Field(default={})
    revenue_by_month: Dict[str, Decimal] = Field(default={})
    class Config:
        json_encoders = {
            Decimal: lambda v: float(v)
        }
class ChatAnalytics(BaseModel):
    total_messages: int = Field(default=0)
    active_users: int = Field(default=0)
    messages_by_type: Dict[str, int] = Field(default={})
    messages_by_hour: Dict[str, int] = Field(default={})
    most_active_users: List[Dict[str, Any]] = Field(default=[])
    average_response_time: Optional[float] = Field(None, description="Середній час відповіді в секундах")
class SystemSettings(BaseModel):
    site_name: str = Field(default="E-Commerce Chat")
    currency: str = Field(default="UAH")
    tax_rate: Decimal = Field(default=Decimal("20.00"), ge=0, le=100)
    max_chat_history: int = Field(default=1000, ge=10, le=10000)
    enable_notifications: bool = Field(default=True)
    maintenance_mode: bool = Field(default=False)
    smtp_server: Optional[str] = Field(None)
    smtp_port: Optional[int] = Field(None)
    smtp_username: Optional[str] = Field(None)
    smtp_password: Optional[str] = Field(None)
    session_timeout: int = Field(default=3600, ge=300, le=86400, description="Час сесії в секундах")
    max_login_attempts: int = Field(default=5, ge=1, le=20)
    password_min_length: int = Field(default=8, ge=6, le=50)
    require_email_verification: bool = Field(default=True)
    class Config:
        json_encoders = {
            Decimal: lambda v: float(v)
        }
class SystemNotification(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str = Field(..., max_length=200)
    message: str = Field(..., max_length=1000)
    type: str = Field(default="info", description="info, warning, error, success")
    user_id: Optional[str] = Field(None, description="Для персональних повідомлень")
    is_read: bool = Field(default=False)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[datetime] = Field(None, description="Коли повідомлення втрачає актуальність")
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
def validate_credit_card(card_number: str) -> bool:
    if not card_number.replace(' ', '').replace('-', '').isdigit():
        return False
    card_number = card_number.replace(' ', '').replace('-', '')
    def luhn_checksum(card_num):
        def digits_of(n):
            return [int(d) for d in str(n)]
        digits = digits_of(card_num)
        odd_digits = digits[-1::-2]
        even_digits = digits[-2::-2]
        checksum = sum(odd_digits)
        for d in even_digits:
            checksum += sum(digits_of(d*2))
        return checksum % 10
    return luhn_checksum(card_number) == 0
def generate_order_number() -> str:
    import time
    timestamp = str(int(time.time()))[-6:]
    random_part = str(uuid.uuid4()).split('-')[0][:4].upper()
    return f"ORD-{timestamp}-{random_part}"
def calculate_delivery_date(order_priority: OrderPriority) -> datetime:
    from datetime import timedelta
    now = datetime.now(timezone.utc)
    if order_priority == OrderPriority.URGENT:
        return now + timedelta(days=1)
    elif order_priority == OrderPriority.HIGH:
        return now + timedelta(days=2)
    elif order_priority == OrderPriority.NORMAL:
        return now + timedelta(days=5)
    else:
        return now + timedelta(days=7)
DEFAULT_CURRENCY = "UAH"
DEFAULT_TAX_RATE = Decimal("20.00")
MAX_CHAT_MESSAGE_LENGTH = 1000
MAX_ORDER_QUANTITY = 999
MIN_ORDER_VALUE = Decimal("0.01")
class AppConfig:
    DEBUG = True
    DATABASE_URL = "sqlite:///./ecommerce_chat.db"
    REDIS_URL = "redis://localhost:6379"
    SECRET_KEY = "your-secret-key-here"
    WS_MAX_CONNECTIONS = 1000
    WS_HEARTBEAT_INTERVAL = 30
    CHAT_HISTORY_LIMIT = 100
    MESSAGE_RATE_LIMIT = 10
    MAIL_SERVER = "smtp.gmail.com"
    MAIL_PORT = 587
    MAIL_USERNAME = None
    MAIL_PASSWORD = None
    MAIL_USE_TLS = True
