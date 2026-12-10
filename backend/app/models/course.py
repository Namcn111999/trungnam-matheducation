from datetime import datetime

from sqlalchemy import BigInteger, Boolean, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, UTCDateTime, utcnow
from app.models.enums import CourseStatus, LessonKind, MediaKind, VideoStatus
from app.models.user import TimestampMixin, User, enum_type


class MediaFile(Base):
    """Ảnh, tài liệu PDF/Word… đã upload. Video bài giảng nằm trên Bunny Stream, không lưu ở đây."""

    __tablename__ = "media_files"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[MediaKind] = mapped_column(enum_type(MediaKind))
    storage_key: Mapped[str] = mapped_column(String(500), unique=True)
    filename: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str] = mapped_column(String(120))
    size: Mapped[int] = mapped_column(BigInteger, default=0)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


class Course(TimestampMixin, Base):
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(255))
    short_description: Mapped[str | None] = mapped_column(String(500))
    description: Mapped[str | None] = mapped_column(Text)  # markdown, hỗ trợ công thức LaTeX
    thumbnail_url: Mapped[str | None] = mapped_column(String(500))
    intro_video_guid: Mapped[str | None] = mapped_column(String(64))
    grade: Mapped[int] = mapped_column(Integer, index=True)  # 1..12
    topic: Mapped[str | None] = mapped_column(String(120), index=True)  # vd "Ôn thi vào 10", "Toán tư duy"
    price: Mapped[int] = mapped_column(Integer, default=0)  # VND
    sale_price: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[CourseStatus] = mapped_column(enum_type(CourseStatus), default=CourseStatus.DRAFT, index=True)
    review_note: Mapped[str | None] = mapped_column(Text)  # ghi chú của admin khi từ chối
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    access_days: Mapped[int | None] = mapped_column(Integer)  # None = học trọn đời
    included_in_pro: Mapped[bool] = mapped_column(Boolean, default=False)  # thành viên Pro học miễn phí
    teacher_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    published_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    teacher: Mapped[User] = relationship()
    chapters: Mapped[list["Chapter"]] = relationship(
        back_populates="course", cascade="all, delete-orphan", order_by="Chapter.position"
    )

    @property
    def effective_price(self) -> int:
        if self.sale_price is not None and self.sale_price < self.price:
            return self.sale_price
        return self.price


class CourseStaff(Base):
    """Giáo viên phụ / trợ giảng được quyền quản lý, chấm bài trong khoá học."""

    __tablename__ = "course_staff"
    __table_args__ = (UniqueConstraint("course_id", "user_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    user: Mapped[User] = relationship()


class Chapter(Base):
    __tablename__ = "chapters"

    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(255))
    position: Mapped[int] = mapped_column(Integer, default=0)

    course: Mapped[Course] = relationship(back_populates="chapters")
    lessons: Mapped[list["Lesson"]] = relationship(
        back_populates="chapter", cascade="all, delete-orphan", order_by="Lesson.position"
    )


class Lesson(TimestampMixin, Base):
    __tablename__ = "lessons"

    id: Mapped[int] = mapped_column(primary_key=True)
    chapter_id: Mapped[int] = mapped_column(ForeignKey("chapters.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(255))
    position: Mapped[int] = mapped_column(Integer, default=0)
    kind: Mapped[LessonKind] = mapped_column(enum_type(LessonKind), default=LessonKind.VIDEO)
    content: Mapped[str | None] = mapped_column(Text)  # lý thuyết / ví dụ mẫu (markdown + LaTeX)
    is_preview: Mapped[bool] = mapped_column(Boolean, default=False)  # học thử miễn phí
    video_guid: Mapped[str | None] = mapped_column(String(64), index=True)
    video_status: Mapped[VideoStatus] = mapped_column(enum_type(VideoStatus), default=VideoStatus.NONE)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    exam_id: Mapped[int | None] = mapped_column(ForeignKey("exams.id", ondelete="SET NULL"))

    chapter: Mapped[Chapter] = relationship(back_populates="lessons")
    attachments: Mapped[list["LessonAttachment"]] = relationship(
        back_populates="lesson", cascade="all, delete-orphan", order_by="LessonAttachment.id"
    )


class LessonAttachment(Base):
    __tablename__ = "lesson_attachments"

    id: Mapped[int] = mapped_column(primary_key=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), index=True)
    file_id: Mapped[int] = mapped_column(ForeignKey("media_files.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(255))

    lesson: Mapped[Lesson] = relationship(back_populates="attachments")
    file: Mapped[MediaFile] = relationship()
