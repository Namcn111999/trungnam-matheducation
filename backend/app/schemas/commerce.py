from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from app.models.enums import DiscountType, OrderStatus, PaymentProvider
from app.schemas.common import ORM

ONLINE_PROVIDERS = (PaymentProvider.PAYOS, PaymentProvider.VNPAY, PaymentProvider.MOMO, PaymentProvider.MOCK)


class CheckoutIn(BaseModel):
    course_ids: list[int] = Field(min_length=1)
    provider: PaymentProvider = PaymentProvider.PAYOS
    coupon_code: str | None = None
    beneficiary_id: int | None = None  # phụ huynh mua cho con
    bank_code: str | None = None  # VNPay: VNPAYQR, VNBANK, INTCARD…

    @model_validator(mode="after")
    def online_only(self):
        if self.provider not in ONLINE_PROVIDERS:
            raise ValueError("Cổng thanh toán không hợp lệ")
        return self


class PayIn(BaseModel):
    provider: PaymentProvider = PaymentProvider.PAYOS
    bank_code: str | None = None


class CouponCheckIn(BaseModel):
    code: str
    course_ids: list[int] = Field(min_length=1)


class CouponCheckOut(BaseModel):
    code: str
    subtotal: int
    discount: int
    total: int


class OrderItemOut(ORM):
    course_id: int
    price: int
    title: str | None = None
    slug: str | None = None


class OrderOut(ORM):
    id: int
    code: str
    buyer_id: int
    beneficiary_id: int
    subtotal: int
    discount: int
    total: int
    status: OrderStatus
    provider: PaymentProvider | None
    paid_at: datetime | None
    expires_at: datetime | None
    created_at: datetime
    items: list[OrderItemOut] = []


class CheckoutOut(BaseModel):
    order: OrderOut
    checkout_url: str | None = None  # None nếu đơn 0đ (đã ghi danh luôn)
    extra: dict = {}  # PayOS: qr_code (chuỗi VietQR để tự vẽ QR), MoMo: deeplink…


class CouponIn(BaseModel):
    code: str = Field(min_length=3, max_length=40)
    discount_type: DiscountType
    value: int = Field(gt=0)
    max_discount: int | None = Field(default=None, gt=0)
    min_order: int = Field(default=0, ge=0)
    max_uses: int | None = Field(default=None, gt=0)
    course_id: int | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    is_active: bool = True

    @model_validator(mode="after")
    def check_percent(self):
        if self.discount_type == DiscountType.PERCENT and self.value > 100:
            raise ValueError("Phần trăm giảm tối đa 100")
        return self


class CouponUpdate(BaseModel):
    value: int | None = Field(default=None, gt=0)
    max_discount: int | None = None
    min_order: int | None = Field(default=None, ge=0)
    max_uses: int | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    is_active: bool | None = None


class CouponOut(ORM):
    id: int
    code: str
    discount_type: DiscountType
    value: int
    max_discount: int | None
    min_order: int
    max_uses: int | None
    used_count: int
    course_id: int | None
    starts_at: datetime | None
    ends_at: datetime | None
    is_active: bool


class ManualEnrollIn(BaseModel):
    user_id: int
    course_id: int
    access_days: int | None = Field(default=None, ge=1)
    note: str | None = None


class MarkPaidIn(BaseModel):
    note: str | None = None
