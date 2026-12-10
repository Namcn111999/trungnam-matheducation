from datetime import datetime

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, UTCDateTime, utcnow
from app.models.enums import AttemptStatus, Difficulty, ExamMode, QuestionType
from app.models.user import TimestampMixin, User, enum_type


class Question(TimestampMixin, Base):
    """Ngân hàng câu hỏi."""

    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(primary_key=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    grade: Mapped[int] = mapped_column(Integer, index=True)
    topic: Mapped[str] = mapped_column(String(150), index=True)  # vd "Hệ phương trình", "Phân số"
    difficulty: Mapped[Difficulty] = mapped_column(enum_type(Difficulty), default=Difficulty.MEDIUM, index=True)
    type: Mapped[QuestionType] = mapped_column(enum_type(QuestionType))
    content: Mapped[str] = mapped_column(Text)  # markdown + LaTeX, có thể chèn ảnh
    explanation: Mapped[str | None] = mapped_column(Text)  # lời giải chi tiết
    numeric_answer: Mapped[str | None] = mapped_column(String(100))
    tolerance: Mapped[float] = mapped_column(Float, default=0.0)
    is_shared: Mapped[bool] = mapped_column(Boolean, default=True)  # giáo viên khác được dùng
    tags: Mapped[list | None] = mapped_column(JSON)

    author: Mapped[User] = relationship()
    choices: Mapped[list["QuestionChoice"]] = relationship(
        back_populates="question", cascade="all, delete-orphan", order_by="QuestionChoice.position"
    )


class QuestionChoice(Base):
    __tablename__ = "question_choices"

    id: Mapped[int] = mapped_column(primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), index=True)
    content: Mapped[str] = mapped_column(Text)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False)
    position: Mapped[int] = mapped_column(Integer, default=0)

    question: Mapped[Question] = relationship(back_populates="choices")


class Exam(TimestampMixin, Base):
    __tablename__ = "exams"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    course_id: Mapped[int | None] = mapped_column(ForeignKey("courses.id", ondelete="SET NULL"), index=True)
    grade: Mapped[int | None] = mapped_column(Integer, index=True)
    mode: Mapped[ExamMode] = mapped_column(enum_type(ExamMode), default=ExamMode.PRACTICE)
    duration_minutes: Mapped[int | None] = mapped_column(Integer)
    max_attempts: Mapped[int | None] = mapped_column(Integer)
    shuffle_questions: Mapped[bool] = mapped_column(Boolean, default=False)
    show_answers: Mapped[bool] = mapped_column(Boolean, default=True)  # cho xem đáp án/lời giải sau khi nộp
    pass_score: Mapped[float | None] = mapped_column(Float)  # thang 10
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)  # đề miễn phí cho mọi học sinh
    is_personal: Mapped[bool] = mapped_column(Boolean, default=False)  # đề luyện nhanh học sinh tự tạo
    opens_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    closes_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    items: Mapped[list["ExamQuestion"]] = relationship(
        back_populates="exam", cascade="all, delete-orphan", order_by="ExamQuestion.position"
    )


class ExamQuestion(Base):
    __tablename__ = "exam_questions"
    __table_args__ = (UniqueConstraint("exam_id", "question_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exams.id", ondelete="CASCADE"), index=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(Integer, default=0)
    points: Mapped[float] = mapped_column(Float, default=1.0)

    exam: Mapped[Exam] = relationship(back_populates="items")
    question: Mapped[Question] = relationship()


class Attempt(Base):
    __tablename__ = "attempts"

    id: Mapped[int] = mapped_column(primary_key=True)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exams.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    status: Mapped[AttemptStatus] = mapped_column(enum_type(AttemptStatus), default=AttemptStatus.IN_PROGRESS)
    question_order: Mapped[list] = mapped_column(JSON)  # thứ tự câu hỏi (đã xáo nếu có)
    started_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    deadline_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    submitted_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    score: Mapped[float | None] = mapped_column(Float)
    max_score: Mapped[float] = mapped_column(Float, default=0)

    exam: Mapped[Exam] = relationship()
    user: Mapped[User] = relationship()
    answers: Mapped[list["AttemptAnswer"]] = relationship(back_populates="attempt", cascade="all, delete-orphan")

    @property
    def score_10(self) -> float | None:
        if self.score is None or not self.max_score:
            return None
        return round(self.score / self.max_score * 10, 2)


class AttemptAnswer(Base):
    __tablename__ = "attempt_answers"
    __table_args__ = (UniqueConstraint("attempt_id", "question_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    attempt_id: Mapped[int] = mapped_column(ForeignKey("attempts.id", ondelete="CASCADE"), index=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"))
    selected_choice_ids: Mapped[list | None] = mapped_column(JSON)
    text_answer: Mapped[str | None] = mapped_column(Text)
    image_file_ids: Mapped[list | None] = mapped_column(JSON)  # ảnh chụp bài tự luận
    is_correct: Mapped[bool | None] = mapped_column(Boolean)
    score: Mapped[float | None] = mapped_column(Float)
    feedback: Mapped[str | None] = mapped_column(Text)
    graded_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    graded_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    attempt: Mapped[Attempt] = relationship(back_populates="answers")
    question: Mapped[Question] = relationship()
