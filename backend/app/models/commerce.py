from datetime import datetime

from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, UTCDateTime, utcnow
from app.models.course import Course
from app.models.enums import BankTxnStatus, DiscountType, OrderStatus, PaymentProvider, TransactionStatus
from app.models.user import TimestampMixin, User, enum_type


class Coupon(TimestampMixin, Base):
    __tablename__ = "coupons"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    discount_type: Mapped[DiscountType] = mapped_column(enum_type(DiscountType))
    value: Mapped[int] = mapped_column(Integer)  # % (1..100) hoặc số tiền VND
    max_discount: Mapped[int | None] = mapped_column(Integer)  # trần giảm cho loại %
    min_order: Mapped[int] = mapped_column(Integer, default=0)
    max_uses: Mapped[int | None] = mapped_column(Integer)
    used_count: Mapped[int] = mapped_column(Integer, default=0)
    course_id: Mapped[int | None] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"))
    starts_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    ends_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Order(TimestampMixin, Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    buyer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)  # người trả tiền (có thể là phụ huynh)
    beneficiary_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)  # học sinh được ghi danh
    subtotal: Mapped[int] = mapped_column(Integer)
    discount: Mapped[int] = mapped_column(Integer, default=0)
    total: Mapped[int] = mapped_column(Integer)
    coupon_id: Mapped[int | None] = mapped_column(ForeignKey("coupons.id", ondelete="SET NULL"))
    status: Mapped[OrderStatus] = mapped_column(enum_type(OrderStatus), default=OrderStatus.PENDING, index=True)
    provider: Mapped[PaymentProvider | None] = mapped_column(enum_type(PaymentProvider))
    paid_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    expires_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    note: Mapped[str | None] = mapped_column(String(500))
    student_ids: Mapped[list | None] = mapped_column(JSON)  # gói gia đình: các con được hưởng
    # Nội dung chuyển khoản VietQR (vd. TNM26K7Q2M), duy nhất toàn hệ thống
    memo_code: Mapped[str | None] = mapped_column(String(20), unique=True, index=True)

    buyer: Mapped[User] = relationship(foreign_keys=[buyer_id])
    beneficiary: Mapped[User] = relationship(foreign_keys=[beneficiary_id])
    items: Mapped[list["OrderItem"]] = relationship(back_populates="order", cascade="all, delete-orphan")
    coupon: Mapped[Coupon | None] = relationship()


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    course_id: Mapped[int | None] = mapped_column(ForeignKey("courses.id"))
    plan_id: Mapped[int | None] = mapped_column(ForeignKey("plans.id"))
    document_id: Mapped[int | None] = mapped_column(ForeignKey("documents.id"))
    title: Mapped[str | None] = mapped_column(String(255))  # lưu tên tại thời điểm mua
    price: Mapped[int] = mapped_column(Integer)

    order: Mapped[Order] = relationship(back_populates="items")
    course: Mapped[Course | None] = relationship()


class PaymentTransaction(Base):
    """Mỗi lần tạo link thanh toán là một giao dịch (khách có thể thử lại bằng cổng khác)."""

    __tablename__ = "payment_transactions"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    provider: Mapped[PaymentProvider] = mapped_column(enum_type(PaymentProvider))
    ref_code: Mapped[str] = mapped_column(String(40), unique=True, index=True)  # mã gửi sang cổng (orderCode/TxnRef/orderId)
    provider_txn_id: Mapped[str | None] = mapped_column(String(100))
    amount: Mapped[int] = mapped_column(Integer)
    status: Mapped[TransactionStatus] = mapped_column(enum_type(TransactionStatus), default=TransactionStatus.PENDING)
    checkout_url: Mapped[str | None] = mapped_column(String(1000))
    raw_response: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, onupdate=utcnow)

    order: Mapped[Order] = relationship()


class Enrollment(Base):
    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("user_id", "course_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.id", ondelete="SET NULL"))
    source: Mapped[str] = mapped_column(String(20), default="order")  # order | free | manual
    expires_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    user: Mapped[User] = relationship()
    course: Mapped[Course] = relationship()


class PaymentSettings(Base):
    """Cấu hình tài khoản nhận tiền (một dòng duy nhất, id = 1).
    Đổi số tài khoản không có hiệu lực ngay mà chờ PENDING_HOURS để chống chiếm quyền admin rồi đổi tài khoản."""

    __tablename__ = "payment_settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    bank_bin: Mapped[str | None] = mapped_column(String(10))  # mã BIN NAPAS, vd. 970436 (Vietcombank)
    bank_name: Mapped[str | None] = mapped_column(String(100))
    account_no: Mapped[str | None] = mapped_column(String(30))
    account_name: Mapped[str | None] = mapped_column(String(100))
    memo_prefix: Mapped[str] = mapped_column(String(6), default="TNM")
    qr_ttl_minutes: Mapped[int] = mapped_column(Integer, default=15)
    pending_change: Mapped[dict | None] = mapped_column(JSON)  # {bank_bin, bank_name, account_no, account_name}
    pending_effective_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    updated_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, onupdate=utcnow)


class BankTransaction(Base):
    """Giao dịch tiền vào tài khoản ngân hàng, nhận từ webhook (SePay/Casso)."""

    __tablename__ = "bank_transactions"
    __table_args__ = (UniqueConstraint("source", "external_id", name="uq_bank_txn_source_external"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(20))  # sepay | casso
    external_id: Mapped[str] = mapped_column(String(100))
    account_no: Mapped[str | None] = mapped_column(String(30))
    amount: Mapped[int] = mapped_column(Integer)
    content: Mapped[str] = mapped_column(String(500), default="")
    reference: Mapped[str | None] = mapped_column(String(100))  # mã tham chiếu ngân hàng
    transacted_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    status: Mapped[BankTxnStatus] = mapped_column(enum_type(BankTxnStatus), index=True)
    reason: Mapped[str | None] = mapped_column(String(200))  # vì sao cần xem xét
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.id", ondelete="SET NULL"), index=True)
    resolved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    raw: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    order: Mapped[Order | None] = relationship()


class AuditLog(Base):
    """Nhật ký thao tác nhạy cảm của admin (tiền, quyền, cấu hình)."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    action: Mapped[str] = mapped_column(String(60), index=True)
    target: Mapped[str | None] = mapped_column(String(100))
    data: Mapped[dict | None] = mapped_column(JSON)
    ip: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, index=True)
