"""Nội dung bán lẻ & học liệu: gói Pro, tài liệu, sách – mục lục – lời giải."""

from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, UTCDateTime, utcnow
from app.models.enums import AccessLevel, NodeKind
from app.models.user import TimestampMixin, User, enum_type


# ----------------------------------------------------------------- gói thành viên
class Plan(TimestampMixin, Base):
    """Gói Pro cá nhân / gia đình. Admin đặt giá."""

    __tablename__ = "plans"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)  # pro_month, pro_year, family_year
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(String(500))
    price: Mapped[int] = mapped_column(Integer)
    sale_price: Mapped[int | None] = mapped_column(Integer)
    duration_days: Mapped[int] = mapped_column(Integer)
    max_students: Mapped[int] = mapped_column(Integer, default=1)  # gói gia đình: số con được dùng chung
    features: Mapped[list | None] = mapped_column(JSON)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    position: Mapped[int] = mapped_column(Integer, default=0)

    @property
    def effective_price(self) -> int:
        return self.sale_price if self.sale_price is not None else self.price


class Subscription(Base):
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)  # người mua
    plan_id: Mapped[int] = mapped_column(ForeignKey("plans.id"))
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.id", ondelete="SET NULL"))
    starts_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime, index=True)
    student_ids: Mapped[list | None] = mapped_column(JSON)  # gói gia đình: các con được hưởng

    plan: Mapped[Plan] = relationship()


# ----------------------------------------------------------------- tài liệu
class Document(TimestampMixin, Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)
    grade: Mapped[int | None] = mapped_column(Integer, index=True)
    category: Mapped[str] = mapped_column(String(80), index=True)  # Đề thi, Chuyên đề, Phiếu bài tập, HSG…
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    file_id: Mapped[int | None] = mapped_column(ForeignKey("media_files.id", ondelete="SET NULL"))
    preview_text: Mapped[str | None] = mapped_column(Text)  # nội dung xem trước (markdown + LaTeX)
    pages: Mapped[int] = mapped_column(Integer, default=0)
    access: Mapped[AccessLevel] = mapped_column(enum_type(AccessLevel), default=AccessLevel.LOGIN)
    price: Mapped[int] = mapped_column(Integer, default=0)  # mua lẻ (access = paid)
    downloads: Mapped[int] = mapped_column(Integer, default=0)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, index=True)

    author: Mapped[User] = relationship()


class DocumentPurchase(Base):
    __tablename__ = "document_purchases"
    __table_args__ = (UniqueConstraint("user_id", "document_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"))
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


# ----------------------------------------------------------------- sách – mục lục – lời giải
class Book(TimestampMixin, Base):
    """vd. Toán 7 – Kết nối tri thức – Tập 1. URL: /lop-7/ket-noi-tri-thuc/sgk-tap-1"""

    __tablename__ = "books"
    __table_args__ = (UniqueConstraint("grade", "series_slug", "slug"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    grade: Mapped[int] = mapped_column(Integer, index=True)
    series: Mapped[str] = mapped_column(String(80))  # Kết nối tri thức / Chân trời sáng tạo / Cánh diều / Chuyên đề
    series_slug: Mapped[str] = mapped_column(String(80))
    title: Mapped[str] = mapped_column(String(200))
    slug: Mapped[str] = mapped_column(String(120))  # sgk-tap-1, sbt-tap-1
    kind: Mapped[str] = mapped_column(String(20), default="sgk")  # sgk | sbt | chuyen-de
    cover_url: Mapped[str | None] = mapped_column(String(500))
    description: Mapped[str | None] = mapped_column(Text)
    position: Mapped[int] = mapped_column(Integer, default=0)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True)

    @property
    def path(self) -> str:
        return f"lop-{self.grade}/{self.series_slug}/{self.slug}"


class BookNode(Base):
    """Cây mục lục: chương → bài → mục/bài tập. `path` là đường dẫn SEO đầy đủ."""

    __tablename__ = "book_nodes"
    __table_args__ = (UniqueConstraint("book_id", "path"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"), index=True)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("book_nodes.id", ondelete="CASCADE"), index=True)
    kind: Mapped[NodeKind] = mapped_column(enum_type(NodeKind))
    title: Mapped[str] = mapped_column(String(255))
    slug: Mapped[str] = mapped_column(String(150))
    path: Mapped[str] = mapped_column(String(400), index=True)  # bai-1/bai-1-3-trang-9 (tương đối trong sách)
    page: Mapped[int | None] = mapped_column(Integer)
    position: Mapped[int] = mapped_column(Integer, default=0)
    summary: Mapped[str | None] = mapped_column(Text)  # tóm tắt lý thuyết của bài

    book: Mapped[Book] = relationship()


class Solution(TimestampMixin, Base):
    __tablename__ = "solutions"

    id: Mapped[int] = mapped_column(primary_key=True)
    node_id: Mapped[int] = mapped_column(ForeignKey("book_nodes.id", ondelete="CASCADE"), unique=True)
    problem: Mapped[str] = mapped_column(Text)  # đề bài (markdown + LaTeX)
    answer: Mapped[str] = mapped_column(Text)  # lời giải chi tiết
    hint: Mapped[str | None] = mapped_column(Text)  # gợi ý (luôn hiển thị miễn phí)
    video_guid: Mapped[str | None] = mapped_column(String(64))
    access: Mapped[AccessLevel] = mapped_column(enum_type(AccessLevel), default=AccessLevel.FREE)
    author_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    views: Mapped[int] = mapped_column(Integer, default=0)

    node: Mapped[BookNode] = relationship()


class SolutionView(Base):
    """Đếm lượt xem lời giải 'login' trong ngày để áp hạn mức miễn phí."""

    __tablename__ = "solution_views"
    __table_args__ = (UniqueConstraint("user_id", "solution_id", "day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    solution_id: Mapped[int] = mapped_column(ForeignKey("solutions.id", ondelete="CASCADE"))
    day: Mapped[date] = mapped_column(Date, index=True)
