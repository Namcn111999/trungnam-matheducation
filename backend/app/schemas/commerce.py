from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from app.models.enums import DiscountType, OrderStatus, PaymentProvider
from app.schemas.common import ORM

ONLINE_PROVIDERS = (PaymentProvider.VIETQR, PaymentProvider.PAYOS, PaymentProvider.VNPAY, PaymentProvider.MOMO, PaymentProvider.MOCK)


class CheckoutIn(BaseModel):
    course_ids: list[int] = []
    document_ids: list[int] = []
    plan_id: int | None = None
    student_ids: list[int] | None = None  # gói gia đình
    provider: PaymentProvider = PaymentProvider.VIETQR
    coupon_code: str | None = None
    beneficiary_id: int | None = None  # phụ huynh mua cho con
    bank_code: str | None = None  # VNPay: VNPAYQR, VNBANK, INTCARD…

    @model_validator(mode="after")
    def online_only(self):
        if self.provider not in ONLINE_PROVIDERS:
            raise ValueError("Cổng thanh toán không hợp lệ")
        return self


class PayIn(BaseModel):
    provider: PaymentProvider = PaymentProvider.VIETQR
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
    course_id: int | None = None
    plan_id: int | None = None
    document_id: int | None = None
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
    extra: dict = {}  # VietQR: qr_payload, account_no, memo, expires_at… PayOS: qr_code (chuỗi VietQR để tự vẽ QR), MoMo: deeplink…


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


# ----------------------------------------------------------------- VietQR / đối soát ngân hàng
class PaymentSettingsOut(ORM):
    bank_bin: str | None
    bank_name: str | None
    account_no: str | None
    account_name: str | None
    memo_prefix: str
    qr_ttl_minutes: int
    pending_change: dict | None
    pending_effective_at: datetime | None
    configured: bool = False


class BankAccountIn(BaseModel):
    bank_bin: str = Field(pattern=r"^\d{6}$")
    bank_name: str = Field(min_length=2, max_length=100)
    account_no: str = Field(pattern=r"^[0-9A-Za-z]{4,30}$")
    account_name: str = Field(min_length=2, max_length=100)


class PaymentOptionsIn(BaseModel):
    memo_prefix: str | None = Field(default=None, pattern=r"^[A-Z]{2,4}$")
    qr_ttl_minutes: int | None = Field(default=None, ge=5, le=120)


class BankTxnOut(ORM):
    id: int
    source: str
    external_id: str
    account_no: str | None
    amount: int
    content: str
    reference: str | None
    transacted_at: datetime | None
    status: str
    reason: str | None
    order_id: int | None
    order_code: str | None = None
    created_at: datetime


class AssignTxnIn(BaseModel):
    order_code: str
    note: str | None = None


class IgnoreTxnIn(BaseModel):
    note: str = Field(min_length=2, max_length=200)
