"""Lớp học, bài tập giao về, nộp bài, hỏi đáp, giáo án."""

from datetime import datetime

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, UTCDateTime, utcnow
from app.models.enums import AssignmentKind, QaStatus, SubmissionStatus
from app.models.user import TimestampMixin, User, enum_type


class Classroom(TimestampMixin, Base):
    __tablename__ = "classrooms"

    id: Mapped[int] = mapped_column(primary_key=True)
    teacher_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    grade: Mapped[int] = mapped_column(Integer)
    description: Mapped[str | None] = mapped_column(String(500))
    join_code: Mapped[str] = mapped_column(String(10), unique=True, index=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False)

    teacher: Mapped[User] = relationship()
    members: Mapped[list["ClassMember"]] = relationship(back_populates="classroom", cascade="all, delete-orphan")


class ClassMember(Base):
    __tablename__ = "class_members"
    __table_args__ = (UniqueConstraint("classroom_id", "student_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    classroom_id: Mapped[int] = mapped_column(ForeignKey("classrooms.id", ondelete="CASCADE"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    joined_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    classroom: Mapped[Classroom] = relationship(back_populates="members")
    student: Mapped[User] = relationship()


class Assignment(TimestampMixin, Base):
    __tablename__ = "assignments"

    id: Mapped[int] = mapped_column(primary_key=True)
    classroom_id: Mapped[int] = mapped_column(ForeignKey("classrooms.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(255))
    instructions: Mapped[str | None] = mapped_column(Text)
    kind: Mapped[AssignmentKind] = mapped_column(enum_type(AssignmentKind))
    exam_id: Mapped[int | None] = mapped_column(ForeignKey("exams.id", ondelete="SET NULL"))
    attachment_ids: Mapped[list | None] = mapped_column(JSON)
    due_at: Mapped[datetime | None] = mapped_column(UTCDateTime, index=True)
    max_score: Mapped[float] = mapped_column(Float, default=10)
    allow_late: Mapped[bool] = mapped_column(Boolean, default=True)

    classroom: Mapped[Classroom] = relationship()


class Submission(Base):
    __tablename__ = "submissions"
    __table_args__ = (UniqueConstraint("assignment_id", "student_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    assignment_id: Mapped[int] = mapped_column(ForeignKey("assignments.id", ondelete="CASCADE"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    text: Mapped[str | None] = mapped_column(Text)
    file_ids: Mapped[list | None] = mapped_column(JSON)  # ảnh chụp bài làm
    attempt_id: Mapped[int | None] = mapped_column(ForeignKey("attempts.id", ondelete="SET NULL"))
    status: Mapped[SubmissionStatus] = mapped_column(enum_type(SubmissionStatus), default=SubmissionStatus.SUBMITTED)
    is_late: Mapped[bool] = mapped_column(Boolean, default=False)
    score: Mapped[float | None] = mapped_column(Float)
    feedback: Mapped[str | None] = mapped_column(Text)
    submitted_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    graded_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    graded_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))

    student: Mapped[User] = relationship(foreign_keys=[student_id])
    assignment: Mapped[Assignment] = relationship()


class QaThread(TimestampMixin, Base):
    """Hỏi đáp: học sinh đặt câu hỏi (kèm ảnh), giáo viên/trợ giảng/học sinh khác trả lời."""

    __tablename__ = "qa_threads"

    id: Mapped[int] = mapped_column(primary_key=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    grade: Mapped[int | None] = mapped_column(Integer, index=True)
    topic: Mapped[str | None] = mapped_column(String(120))
    title: Mapped[str] = mapped_column(String(255))
    content: Mapped[str] = mapped_column(Text)
    image_ids: Mapped[list | None] = mapped_column(JSON)
    classroom_id: Mapped[int | None] = mapped_column(ForeignKey("classrooms.id", ondelete="SET NULL"), index=True)
    status: Mapped[QaStatus] = mapped_column(enum_type(QaStatus), default=QaStatus.OPEN, index=True)
    accepted_reply_id: Mapped[int | None] = mapped_column(Integer)
    reply_count: Mapped[int] = mapped_column(Integer, default=0)

    author: Mapped[User] = relationship()


class QaReply(TimestampMixin, Base):
    __tablename__ = "qa_replies"

    id: Mapped[int] = mapped_column(primary_key=True)
    thread_id: Mapped[int] = mapped_column(ForeignKey("qa_threads.id", ondelete="CASCADE"), index=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    content: Mapped[str] = mapped_column(Text)
    image_ids: Mapped[list | None] = mapped_column(JSON)

    author: Mapped[User] = relationship()


class LessonPlan(TimestampMixin, Base):
    """Giáo án theo mẫu Phụ lục IV – Công văn 5512."""

    __tablename__ = "lesson_plans"

    id: Mapped[int] = mapped_column(primary_key=True)
    teacher_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(255))
    grade: Mapped[int] = mapped_column(Integer, index=True)
    topic: Mapped[str | None] = mapped_column(String(150))
    periods: Mapped[int] = mapped_column(Integer, default=1)  # số tiết
    sections: Mapped[dict] = mapped_column(JSON)  # {objectives:{knowledge,competence,qualities}, equipment, activities:[…]}
    source_text: Mapped[str | None] = mapped_column(Text)  # văn bản gốc giáo viên dán vào
    is_shared: Mapped[bool] = mapped_column(Boolean, default=False)
