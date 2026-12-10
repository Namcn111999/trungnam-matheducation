from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from app.models.enums import AttemptStatus, Difficulty, ExamMode, QuestionType
from app.schemas.common import ORM


# ----------------------------------------------------------------- Câu hỏi
class ChoiceIn(BaseModel):
    content: str = Field(min_length=1)
    is_correct: bool = False


class QuestionIn(BaseModel):
    grade: int = Field(ge=1, le=12)
    topic: str = Field(min_length=1, max_length=150)
    difficulty: Difficulty = Difficulty.MEDIUM
    type: QuestionType
    content: str = Field(min_length=1)
    explanation: str | None = None
    numeric_answer: str | None = None
    tolerance: float = Field(default=0, ge=0)
    is_shared: bool = True
    tags: list[str] | None = None
    choices: list[ChoiceIn] = []

    @model_validator(mode="after")
    def validate_answer(self):
        correct = sum(c.is_correct for c in self.choices)
        if self.type == QuestionType.SINGLE_CHOICE and (len(self.choices) < 2 or correct != 1):
            raise ValueError("Câu một đáp án cần ít nhất 2 lựa chọn và đúng 1 đáp án đúng")
        if self.type == QuestionType.MULTIPLE_CHOICE and (len(self.choices) < 2 or correct < 1):
            raise ValueError("Câu nhiều đáp án cần ít nhất 2 lựa chọn và ít nhất 1 đáp án đúng")
        if self.type == QuestionType.NUMERIC:
            if not self.numeric_answer:
                raise ValueError("Câu điền đáp số cần numeric_answer")
            from app.services.grading import parse_number
            if parse_number(self.numeric_answer) is None:
                raise ValueError("numeric_answer phải là số (vd 2,5 hoặc 3/4)")
        return self


class ChoiceOut(ORM):
    id: int
    content: str
    position: int


class ChoiceFullOut(ChoiceOut):
    is_correct: bool


class QuestionOut(ORM):
    """Dùng cho giáo viên: có đáp án."""
    id: int
    author_id: int
    grade: int
    topic: str
    difficulty: Difficulty
    type: QuestionType
    content: str
    explanation: str | None
    numeric_answer: str | None
    tolerance: float
    is_shared: bool
    tags: list[str] | None
    choices: list[ChoiceFullOut]
    created_at: datetime


class QuestionForStudent(ORM):
    """Khi làm bài: không lộ đáp án."""
    id: int
    type: QuestionType
    content: str
    choices: list[ChoiceOut]


# ----------------------------------------------------------------- Đề thi
class ExamItemIn(BaseModel):
    question_id: int
    points: float = Field(default=1, gt=0)


class ExamIn(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    course_id: int | None = None
    grade: int | None = Field(default=None, ge=1, le=12)
    mode: ExamMode = ExamMode.PRACTICE
    duration_minutes: int | None = Field(default=None, ge=1, le=600)
    max_attempts: int | None = Field(default=None, ge=1)
    shuffle_questions: bool = False
    show_answers: bool = True
    pass_score: float | None = Field(default=None, ge=0, le=10)
    is_public: bool = False
    opens_at: datetime | None = None
    closes_at: datetime | None = None
    items: list[ExamItemIn] = []


class ExamUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    course_id: int | None = None
    grade: int | None = Field(default=None, ge=1, le=12)
    mode: ExamMode | None = None
    duration_minutes: int | None = Field(default=None, ge=1, le=600)
    max_attempts: int | None = Field(default=None, ge=1)
    shuffle_questions: bool | None = None
    show_answers: bool | None = None
    pass_score: float | None = Field(default=None, ge=0, le=10)
    is_public: bool | None = None
    is_published: bool | None = None
    opens_at: datetime | None = None
    closes_at: datetime | None = None
    items: list[ExamItemIn] | None = None  # gửi lên thì thay toàn bộ danh sách câu


class GenerateRule(BaseModel):
    topic: str | None = None
    difficulty: Difficulty | None = None
    count: int = Field(ge=1, le=100)
    points: float = Field(default=1, gt=0)


class GenerateExamIn(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    grade: int = Field(ge=1, le=12)
    rules: list[GenerateRule] = Field(min_length=1)
    mode: ExamMode = ExamMode.PRACTICE
    duration_minutes: int | None = Field(default=None, ge=1, le=600)
    course_id: int | None = None
    exclude_essay: bool = False


class QuickPracticeIn(BaseModel):
    """Học sinh tự tạo đề luyện nhanh từ ngân hàng câu hỏi (chỉ câu chấm tự động)."""
    grade: int = Field(ge=1, le=12)
    topic: str | None = None
    difficulty: Difficulty | None = None
    count: int = Field(default=10, ge=1, le=50)


class ExamItemOut(ORM):
    question_id: int
    position: int
    points: float


class ExamOut(ORM):
    id: int
    title: str
    description: str | None
    author_id: int
    course_id: int | None
    grade: int | None
    mode: ExamMode
    duration_minutes: int | None
    max_attempts: int | None
    shuffle_questions: bool
    show_answers: bool
    pass_score: float | None
    is_published: bool
    is_public: bool
    is_personal: bool
    opens_at: datetime | None
    closes_at: datetime | None
    created_at: datetime
    question_count: int = 0
    total_points: float = 0


class ExamManageOut(ExamOut):
    items: list[ExamItemOut] = []


class ExamForStudent(ExamOut):
    attempts_used: int = 0
    best_score_10: float | None = None
    can_start: bool = True
    reason: str | None = None


# ----------------------------------------------------------------- Làm bài
class AnswerIn(BaseModel):
    question_id: int
    selected_choice_ids: list[int] | None = None
    text_answer: str | None = Field(default=None, max_length=10000)
    image_file_ids: list[int] | None = None


class SaveAnswersIn(BaseModel):
    answers: list[AnswerIn]


class AnswerOut(ORM):
    question_id: int
    selected_choice_ids: list[int] | None
    text_answer: str | None
    image_file_ids: list[int] | None
    is_correct: bool | None = None
    score: float | None = None
    feedback: str | None = None


class AttemptQuestion(BaseModel):
    position: int
    points: float
    question: QuestionForStudent
    answer: AnswerOut | None = None
    # chỉ có sau khi nộp và đề cho xem đáp án
    correct_choice_ids: list[int] | None = None
    numeric_answer: str | None = None
    explanation: str | None = None


class AttemptOut(ORM):
    id: int
    exam_id: int
    user_id: int
    status: AttemptStatus
    started_at: datetime
    deadline_at: datetime | None
    submitted_at: datetime | None
    score: float | None
    max_score: float
    score_10: float | None


class AttemptDetail(AttemptOut):
    exam_title: str
    questions: list[AttemptQuestion]


class GradeItemIn(BaseModel):
    question_id: int
    score: float = Field(ge=0)
    feedback: str | None = None


class GradeIn(BaseModel):
    items: list[GradeItemIn] = Field(min_length=1)


class PendingGradeOut(BaseModel):
    attempt: AttemptOut
    exam_title: str
    student_name: str
    pending_questions: int
