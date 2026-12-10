import random
from datetime import timedelta

from fastapi import APIRouter, HTTPException
from sqlalchemy import func, or_, select

from app.core.config import settings
from app.core.database import utcnow
from app.core.deps import DB, CurrentUser, Page, StaffUser, TeacherUser
from app.models import (
    Attempt,
    AttemptAnswer,
    Course,
    Enrollment,
    Exam,
    ExamQuestion,
    Lesson,
    MediaFile,
    Question,
    QuestionChoice,
    User,
)
from app.models.enums import AttemptStatus, Difficulty, ExamMode, QuestionType, Role
from app.schemas.common import Message, PageOut
from app.schemas.exam import (
    AnswerOut,
    AttemptDetail,
    AttemptOut,
    AttemptQuestion,
    ExamForStudent,
    ExamIn,
    ExamItemIn,
    ExamItemOut,
    ExamManageOut,
    ExamOut,
    ExamUpdate,
    GenerateExamIn,
    GradeIn,
    PendingGradeOut,
    QuestionForStudent,
    QuestionIn,
    QuestionOut,
    QuickPracticeIn,
    SaveAnswersIn,
)
from app.services.access import (
    can_edit_course,
    can_learn_course,
    can_view_lesson,
    forbidden,
    is_course_staff,
    lesson_with_course,
    not_found,
)
from app.services.grading import exam_points, finalize_attempt, recompute
from app.services.notify import notify

bank = APIRouter(prefix="/questions", tags=["Ngân hàng câu hỏi"])
manage = APIRouter(prefix="/teacher", tags=["Giáo viên - Đề thi & chấm bài"])
student = APIRouter(tags=["Luyện thi"])


# =============================================================== Ngân hàng câu hỏi
def _visible_questions(user: User):
    stmt = select(Question)
    if user.role != Role.ADMIN:
        stmt = stmt.where(or_(Question.author_id == user.id, Question.is_shared.is_(True)))
    return stmt


def _question_for_edit(db, user, question_id: int) -> Question:
    q = db.get(Question, question_id)
    if not q:
        raise not_found("Câu hỏi")
    if q.author_id != user.id and user.role != Role.ADMIN:
        raise forbidden("Chỉ người tạo được sửa câu hỏi")
    return q


def _apply_question(q: Question, data: QuestionIn) -> None:
    for k, v in data.model_dump(exclude={"choices"}).items():
        setattr(q, k, v)
    q.choices = [QuestionChoice(content=c.content, is_correct=c.is_correct, position=i) for i, c in enumerate(data.choices)] \
        if data.type in (QuestionType.SINGLE_CHOICE, QuestionType.MULTIPLE_CHOICE) else []


@bank.get("", response_model=PageOut[QuestionOut])
def list_questions(
    user: StaffUser, db: DB, page: Page, grade: int | None = None, topic: str | None = None,
    difficulty: Difficulty | None = None, type: QuestionType | None = None, q: str | None = None, mine: bool = False,
):
    stmt = _visible_questions(user)
    if mine:
        stmt = stmt.where(Question.author_id == user.id)
    if grade:
        stmt = stmt.where(Question.grade == grade)
    if topic:
        stmt = stmt.where(Question.topic == topic)
    if difficulty:
        stmt = stmt.where(Question.difficulty == difficulty)
    if type:
        stmt = stmt.where(Question.type == type)
    if q:
        stmt = stmt.where(func.lower(Question.content).like(f"%{q.lower()}%"))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    items = db.scalars(stmt.order_by(Question.id.desc()).offset(page.offset).limit(page.size)).all()
    return PageOut(items=items, total=total, page=page.page, size=page.size)


@bank.get("/topics", response_model=list[dict])
def question_topics(user: CurrentUser, db: DB, grade: int | None = None):
    """Danh sách chủ đề kèm số câu (học sinh dùng để chọn luyện nhanh)."""
    stmt = select(Question.grade, Question.topic, func.count(Question.id)).where(Question.is_shared.is_(True))
    if grade:
        stmt = stmt.where(Question.grade == grade)
    rows = db.execute(stmt.group_by(Question.grade, Question.topic).order_by(Question.grade, Question.topic)).all()
    return [{"grade": g, "topic": t, "count": n} for g, t, n in rows]


@bank.post("", response_model=QuestionOut, status_code=201)
def create_question(data: QuestionIn, user: TeacherUser, db: DB):
    q = Question(author_id=user.id)
    _apply_question(q, data)
    db.add(q)
    db.commit()
    return q


@bank.post("/import", response_model=dict, status_code=201)
def import_questions(data: list[QuestionIn], user: TeacherUser, db: DB):
    """Nhập nhiều câu một lần (frontend có thể đọc từ file Excel rồi gửi lên)."""
    if len(data) > 500:
        raise HTTPException(400, "Tối đa 500 câu mỗi lần")
    for item in data:
        q = Question(author_id=user.id)
        _apply_question(q, item)
        db.add(q)
    db.commit()
    return {"created": len(data)}


@bank.get("/{question_id}", response_model=QuestionOut)
def get_question(question_id: int, user: StaffUser, db: DB):
    q = db.get(Question, question_id)
    if not q or (q.author_id != user.id and not q.is_shared and user.role != Role.ADMIN):
        raise not_found("Câu hỏi")
    return q


@bank.put("/{question_id}", response_model=QuestionOut)
def update_question(question_id: int, data: QuestionIn, user: TeacherUser, db: DB):
    q = _question_for_edit(db, user, question_id)
    if db.scalar(select(AttemptAnswer.id).where(AttemptAnswer.question_id == q.id).limit(1)) and q.type != data.type:
        raise HTTPException(400, "Câu hỏi đã có người làm, không đổi được loại câu")
    _apply_question(q, data)
    db.commit()
    return q


@bank.delete("/{question_id}", response_model=Message)
def delete_question(question_id: int, user: TeacherUser, db: DB):
    q = _question_for_edit(db, user, question_id)
    if db.scalar(select(ExamQuestion.id).where(ExamQuestion.question_id == q.id).limit(1)):
        raise HTTPException(400, "Câu hỏi đang nằm trong đề thi, hãy gỡ khỏi đề trước")
    db.delete(q)
    db.commit()
    return Message(message="Đã xoá câu hỏi")


# =============================================================== Quản lý đề thi
def _exam_summary(db, exam: Exam, cls=ExamOut):
    out = cls.model_validate(exam)
    out.question_count = len(exam.items)
    out.total_points = sum(i.points for i in exam.items)
    return out


def _manage_out(db, exam: Exam) -> ExamManageOut:
    out = _exam_summary(db, exam, ExamManageOut)
    out.items = [ExamItemOut.model_validate(i) for i in exam.items]
    return out


def _can_manage_exam(db, user: User, exam: Exam, grading: bool = False) -> bool:
    if user.role == Role.ADMIN or exam.author_id == user.id:
        return True
    if exam.course_id:
        course = db.get(Course, exam.course_id)
        return is_course_staff(db, user, course) if grading else can_edit_course(db, user, course)
    return False


def _exam_for_edit(db, user, exam_id: int) -> Exam:
    exam = db.get(Exam, exam_id)
    if not exam or exam.is_personal:
        raise not_found("Đề thi")
    if not _can_manage_exam(db, user, exam):
        raise forbidden()
    return exam


def _check_course(db, user, course_id: int | None):
    if course_id is None:
        return
    course = db.get(Course, course_id)
    if not course or not can_edit_course(db, user, course):
        raise forbidden("Bạn không quản lý khoá học này")


def _set_items(db, user, exam: Exam, items: list[ExamItemIn]):
    ids = [i.question_id for i in items]
    if len(set(ids)) != len(ids):
        raise HTTPException(400, "Có câu hỏi bị trùng trong đề")
    found = {q.id: q for q in db.scalars(_visible_questions(user).where(Question.id.in_(ids)))} if ids else {}
    missing = set(ids) - set(found)
    if missing:
        raise HTTPException(400, f"Không dùng được các câu hỏi: {sorted(missing)}")
    exam.items = [ExamQuestion(question_id=i.question_id, points=i.points, position=n) for n, i in enumerate(items)]


@manage.get("/exams", response_model=PageOut[ExamOut])
def my_exams(user: TeacherUser, db: DB, page: Page, course_id: int | None = None):
    stmt = select(Exam).where(Exam.is_personal.is_(False))
    if user.role != Role.ADMIN:
        stmt = stmt.where(Exam.author_id == user.id)
    if course_id:
        stmt = stmt.where(Exam.course_id == course_id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    exams = db.scalars(stmt.order_by(Exam.id.desc()).offset(page.offset).limit(page.size)).all()
    return PageOut(items=[_exam_summary(db, e) for e in exams], total=total, page=page.page, size=page.size)


@manage.post("/exams", response_model=ExamManageOut, status_code=201)
def create_exam(data: ExamIn, user: TeacherUser, db: DB):
    _check_course(db, user, data.course_id)
    exam = Exam(author_id=user.id, **data.model_dump(exclude={"items"}))
    _set_items(db, user, exam, data.items)
    db.add(exam)
    db.commit()
    return _manage_out(db, exam)


@manage.post("/exams/generate", response_model=ExamManageOut, status_code=201)
def generate_exam(data: GenerateExamIn, user: TeacherUser, db: DB):
    """Sinh đề ngẫu nhiên theo ma trận: mỗi dòng là (chủ đề, mức độ, số câu, điểm/câu)."""
    _check_course(db, user, data.course_id)
    chosen: list[ExamItemIn] = []
    used: set[int] = set()
    for rule in data.rules:
        stmt = _visible_questions(user).where(Question.grade == data.grade)
        if rule.topic:
            stmt = stmt.where(Question.topic == rule.topic)
        if rule.difficulty:
            stmt = stmt.where(Question.difficulty == rule.difficulty)
        if data.exclude_essay:
            stmt = stmt.where(Question.type != QuestionType.ESSAY)
        pool = [qid for qid in db.scalars(stmt.with_only_columns(Question.id)) if qid not in used]
        if len(pool) < rule.count:
            raise HTTPException(400, f"Không đủ câu hỏi cho '{rule.topic or 'mọi chủ đề'}' "
                                     f"({rule.difficulty or 'mọi mức'}): cần {rule.count}, có {len(pool)}")
        for qid in random.sample(pool, rule.count):
            used.add(qid)
            chosen.append(ExamItemIn(question_id=qid, points=rule.points))
    exam = Exam(author_id=user.id, title=data.title, grade=data.grade, mode=data.mode,
                duration_minutes=data.duration_minutes, course_id=data.course_id)
    _set_items(db, user, exam, chosen)
    db.add(exam)
    db.commit()
    return _manage_out(db, exam)


@manage.get("/exams/{exam_id}", response_model=ExamManageOut)
def get_exam_manage(exam_id: int, user: TeacherUser, db: DB):
    return _manage_out(db, _exam_for_edit(db, user, exam_id))


@manage.patch("/exams/{exam_id}", response_model=ExamManageOut)
def update_exam(exam_id: int, data: ExamUpdate, user: TeacherUser, db: DB):
    exam = _exam_for_edit(db, user, exam_id)
    changes = data.model_dump(exclude_unset=True)
    if "course_id" in changes:
        _check_course(db, user, changes["course_id"])
    items = changes.pop("items", None)
    if items is not None:
        if db.scalar(select(Attempt.id).where(Attempt.exam_id == exam.id).limit(1)):
            raise HTTPException(400, "Đề đã có học sinh làm, không thể đổi câu hỏi. Hãy nhân bản đề mới.")
        _set_items(db, user, exam, [ExamItemIn(**i) for i in items])
    for k, v in changes.items():
        setattr(exam, k, v)
    if exam.is_published and not exam.items:
        raise HTTPException(400, "Đề chưa có câu hỏi")
    db.commit()
    return _manage_out(db, exam)


@manage.post("/exams/{exam_id}/duplicate", response_model=ExamManageOut, status_code=201)
def duplicate_exam(exam_id: int, user: TeacherUser, db: DB):
    src = _exam_for_edit(db, user, exam_id)
    cols = {c.name: getattr(src, c.name) for c in Exam.__table__.columns
            if c.name not in ("id", "created_at", "updated_at", "author_id", "is_published", "title")}
    exam = Exam(**cols, author_id=user.id, title=f"{src.title} (bản sao)", is_published=False)
    exam.items = [ExamQuestion(question_id=i.question_id, points=i.points, position=i.position) for i in src.items]
    db.add(exam)
    db.commit()
    return _manage_out(db, exam)


@manage.delete("/exams/{exam_id}", response_model=Message)
def delete_exam(exam_id: int, user: TeacherUser, db: DB):
    exam = _exam_for_edit(db, user, exam_id)
    if db.scalar(select(Attempt.id).where(Attempt.exam_id == exam.id).limit(1)):
        exam.is_published = False
        db.commit()
        return Message(message="Đề đã có bài làm nên chỉ được ẩn đi")
    db.delete(exam)
    db.commit()
    return Message(message="Đã xoá đề")


@manage.get("/exams/{exam_id}/attempts", response_model=list[PendingGradeOut])
def exam_results(exam_id: int, user: StaffUser, db: DB):
    exam = db.get(Exam, exam_id)
    if not exam or not _can_manage_exam(db, user, exam, grading=True):
        raise forbidden()
    attempts = db.scalars(select(Attempt).where(Attempt.exam_id == exam.id, Attempt.status != AttemptStatus.IN_PROGRESS)
                          .order_by(Attempt.submitted_at.desc())).all()
    return [_pending_out(a) for a in attempts]


def _pending_out(a: Attempt) -> PendingGradeOut:
    return PendingGradeOut(attempt=AttemptOut.model_validate(a), exam_title=a.exam.title, student_name=a.user.full_name,
                           pending_questions=sum(1 for x in a.answers if x.score is None))


@manage.get("/grading/pending", response_model=list[PendingGradeOut])
def pending_grading(user: StaffUser, db: DB):
    """Bài tự luận đang chờ chấm trong các đề/khoá học bạn phụ trách."""
    attempts = db.scalars(select(Attempt).where(Attempt.status == AttemptStatus.SUBMITTED).order_by(Attempt.submitted_at)).all()
    return [_pending_out(a) for a in attempts if _can_manage_exam(db, user, a.exam, grading=True)]


@manage.get("/attempts/{attempt_id}", response_model=AttemptDetail)
def attempt_for_grading(attempt_id: int, user: StaffUser, db: DB):
    attempt = db.get(Attempt, attempt_id)
    if not attempt or not _can_manage_exam(db, user, attempt.exam, grading=True):
        raise forbidden()
    return attempt_detail(db, attempt, reveal=True)


@manage.post("/attempts/{attempt_id}/grade", response_model=AttemptDetail)
def grade_attempt(attempt_id: int, data: GradeIn, user: StaffUser, db: DB):
    attempt = db.get(Attempt, attempt_id)
    if not attempt or not _can_manage_exam(db, user, attempt.exam, grading=True):
        raise forbidden()
    if attempt.status == AttemptStatus.IN_PROGRESS:
        raise HTTPException(400, "Học sinh chưa nộp bài")
    points = exam_points(db, attempt.exam_id)
    answers = {a.question_id: a for a in attempt.answers}
    for item in data.items:
        ans = answers.get(item.question_id)
        if ans is None:
            raise HTTPException(400, f"Câu {item.question_id} không có trong bài làm")
        if item.score > points.get(item.question_id, 0):
            raise HTTPException(400, f"Điểm câu {item.question_id} vượt quá điểm tối đa {points.get(item.question_id)}")
        ans.score = item.score
        ans.is_correct = item.score >= points.get(item.question_id, 0)
        ans.feedback = item.feedback
        ans.graded_by_id = user.id
        ans.graded_at = utcnow()
    was_pending = attempt.status == AttemptStatus.SUBMITTED
    recompute(attempt, points)
    if was_pending and attempt.status == AttemptStatus.GRADED:
        notify(db, attempt.user_id, "attempt_graded", f"Bài '{attempt.exam.title}' đã được chấm",
               f"Điểm: {attempt.score_10}/10", f"/attempts/{attempt.id}")
    db.commit()
    return attempt_detail(db, attempt, reveal=True)


# =============================================================== Học sinh làm bài
def _exam_access(db, user: User, exam: Exam) -> tuple[bool, str | None]:
    """Học sinh có được làm đề này không (không tính giới hạn lượt / thời gian)."""
    if exam.is_personal:
        return exam.author_id == user.id, None if exam.author_id == user.id else "Đề cá nhân"
    if _can_manage_exam(db, user, exam, grading=True):
        return True, None
    if not exam.is_published:
        return False, "Đề chưa mở"
    if exam.is_public:
        return True, None
    if exam.course_id and can_learn_course(db, user, db.get(Course, exam.course_id)):
        return True, None
    for lesson in db.scalars(select(Lesson).where(Lesson.exam_id == exam.id)):
        _, course = lesson_with_course(db, lesson.id)
        if can_view_lesson(db, user, lesson, course):
            return True, None
    from app.models import Assignment, ClassMember
    assigned = select(Assignment.id).join(ClassMember, ClassMember.classroom_id == Assignment.classroom_id).where(
        Assignment.exam_id == exam.id, ClassMember.student_id == user.id)
    if db.scalar(assigned.limit(1)):
        return True, None
    return False, "Bạn cần đăng ký khoá học có đề này"


def _student_exam_out(db, user, exam: Exam) -> ExamForStudent:
    out = _exam_summary(db, exam, ExamForStudent)
    attempts = db.scalars(select(Attempt).where(Attempt.exam_id == exam.id, Attempt.user_id == user.id)).all()
    done = [a for a in attempts if a.status != AttemptStatus.IN_PROGRESS]
    out.attempts_used = len(attempts)
    scores = [a.score_10 for a in done if a.score_10 is not None]
    out.best_score_10 = max(scores) if scores else None
    ok, reason = _exam_access(db, user, exam)
    now = utcnow()
    in_progress = any(a.status == AttemptStatus.IN_PROGRESS for a in attempts)
    if ok and exam.opens_at and now < exam.opens_at:
        ok, reason = False, "Đề chưa đến giờ mở"
    if ok and exam.closes_at and now > exam.closes_at:
        ok, reason = False, "Đề đã đóng"
    if ok and exam.max_attempts and len(attempts) >= exam.max_attempts and not in_progress:
        ok, reason = False, "Bạn đã hết lượt làm bài"
    out.can_start, out.reason = ok, reason
    return out


@student.get("/exams", response_model=PageOut[ExamForStudent])
def available_exams(user: CurrentUser, db: DB, page: Page, grade: int | None = None, course_id: int | None = None):
    """Đề công khai + đề của các khoá học đã đăng ký."""
    enrolled = select(Enrollment.course_id).where(Enrollment.user_id == user.id)
    stmt = select(Exam).where(Exam.is_published.is_(True), Exam.is_personal.is_(False),
                              or_(Exam.is_public.is_(True), Exam.course_id.in_(enrolled)))
    if grade:
        stmt = stmt.where(Exam.grade == grade)
    if course_id:
        stmt = stmt.where(Exam.course_id == course_id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    exams = db.scalars(stmt.order_by(Exam.id.desc()).offset(page.offset).limit(page.size)).all()
    return PageOut(items=[_student_exam_out(db, user, e) for e in exams], total=total, page=page.page, size=page.size)


@student.get("/exams/{exam_id}", response_model=ExamForStudent)
def exam_info(exam_id: int, user: CurrentUser, db: DB):
    exam = db.get(Exam, exam_id)
    if not exam or not _exam_access(db, user, exam)[0]:
        raise not_found("Đề thi")
    return _student_exam_out(db, user, exam)


def _start(db, user, exam: Exam) -> Attempt:
    current = db.scalar(select(Attempt).where(Attempt.exam_id == exam.id, Attempt.user_id == user.id,
                                              Attempt.status == AttemptStatus.IN_PROGRESS))
    if current:
        return _auto_close(db, current)
    info = _student_exam_out(db, user, exam)
    if not info.can_start:
        raise HTTPException(403, info.reason or "Không thể bắt đầu")
    if not exam.items:
        raise HTTPException(400, "Đề chưa có câu hỏi")
    order = [i.question_id for i in exam.items]
    if exam.shuffle_questions:
        random.shuffle(order)
    now = utcnow()
    deadline = now + timedelta(minutes=exam.duration_minutes) if exam.duration_minutes else None
    if exam.closes_at and (deadline is None or deadline > exam.closes_at):
        deadline = exam.closes_at
    attempt = Attempt(exam_id=exam.id, user_id=user.id, question_order=order, started_at=now, deadline_at=deadline,
                      max_score=sum(i.points for i in exam.items))
    db.add(attempt)
    db.commit()
    return attempt


@student.post("/exams/{exam_id}/start", response_model=AttemptDetail)
def start_exam(exam_id: int, user: CurrentUser, db: DB):
    """Bắt đầu làm bài (hoặc tiếp tục lượt đang dở)."""
    exam = db.get(Exam, exam_id)
    if not exam:
        raise not_found("Đề thi")
    return attempt_detail(db, _start(db, user, exam))


@student.post("/practice/quick", response_model=AttemptDetail)
def quick_practice(data: QuickPracticeIn, user: CurrentUser, db: DB):
    stmt = select(Question.id).where(Question.is_shared.is_(True), Question.grade == data.grade,
                                     Question.type != QuestionType.ESSAY)
    if data.topic:
        stmt = stmt.where(Question.topic == data.topic)
    if data.difficulty:
        stmt = stmt.where(Question.difficulty == data.difficulty)
    pool = list(db.scalars(stmt))
    if not pool:
        raise HTTPException(404, "Chưa có câu hỏi phù hợp")
    picked = random.sample(pool, min(data.count, len(pool)))
    title = f"Luyện nhanh lớp {data.grade}" + (f" - {data.topic}" if data.topic else "")
    exam = Exam(author_id=user.id, title=title, grade=data.grade, mode=ExamMode.PRACTICE, is_personal=True,
                is_published=True, show_answers=True)
    exam.items = [ExamQuestion(question_id=qid, points=1, position=i) for i, qid in enumerate(picked)]
    db.add(exam)
    db.commit()
    return attempt_detail(db, _start(db, user, exam))


def _my_attempt(db, user, attempt_id: int) -> Attempt:
    attempt = db.get(Attempt, attempt_id)
    if not attempt:
        raise not_found("Bài làm")
    if attempt.user_id != user.id:
        # phụ huynh / giáo viên xem qua API khác
        from app.services.access import is_parent_of
        if not (user.role == Role.PARENT and is_parent_of(db, user, attempt.user_id)) and user.role != Role.ADMIN:
            raise forbidden()
    return attempt


def _expired(attempt: Attempt) -> bool:
    return bool(attempt.deadline_at and utcnow() > attempt.deadline_at + timedelta(seconds=settings.EXAM_SUBMIT_GRACE_SECONDS))


def _auto_close(db, attempt: Attempt) -> Attempt:
    if attempt.status == AttemptStatus.IN_PROGRESS and _expired(attempt):
        finalize_attempt(db, attempt)
        db.commit()
    return attempt


def attempt_detail(db, attempt: Attempt, reveal: bool | None = None) -> AttemptDetail:
    exam = attempt.exam
    finished = attempt.status != AttemptStatus.IN_PROGRESS
    if reveal is None:
        reveal = finished and exam.show_answers
    points = exam_points(db, exam.id)
    answers = {a.question_id: a for a in attempt.answers}
    questions = []
    for pos, qid in enumerate(attempt.question_order):
        q = db.get(Question, qid)
        if q is None:
            continue
        ans = answers.get(qid)
        aq = AttemptQuestion(position=pos, points=points.get(qid, 0), question=QuestionForStudent.model_validate(q),
                             answer=AnswerOut.model_validate(ans) if ans else None)
        if aq.answer and not finished:
            aq.answer.is_correct = aq.answer.score = None
        if reveal:
            aq.correct_choice_ids = [c.id for c in q.choices if c.is_correct]
            aq.numeric_answer = q.numeric_answer
            aq.explanation = q.explanation
        questions.append(aq)
    base = AttemptOut.model_validate(attempt).model_dump()
    if not finished:
        base["score"] = None
    return AttemptDetail(**base, exam_title=exam.title, questions=questions)


@student.get("/attempts/{attempt_id}", response_model=AttemptDetail)
def get_attempt(attempt_id: int, user: CurrentUser, db: DB):
    attempt = _auto_close(db, _my_attempt(db, user, attempt_id))
    return attempt_detail(db, attempt)


@student.put("/attempts/{attempt_id}/answers", response_model=dict)
def save_answers(attempt_id: int, data: SaveAnswersIn, user: CurrentUser, db: DB):
    """Lưu nháp câu trả lời (frontend nên gọi định kỳ / khi chọn đáp án)."""
    attempt = _my_attempt(db, user, attempt_id)
    if attempt.user_id != user.id:
        raise forbidden()
    _auto_close(db, attempt)
    if attempt.status != AttemptStatus.IN_PROGRESS:
        raise HTTPException(409, "Bài đã nộp hoặc đã hết giờ")
    allowed = set(attempt.question_order)
    existing = {a.question_id: a for a in attempt.answers}
    for item in data.answers:
        if item.question_id not in allowed:
            raise HTTPException(400, f"Câu {item.question_id} không thuộc đề")
        q = db.get(Question, item.question_id)
        if item.selected_choice_ids:
            valid = {c.id for c in q.choices}
            if not set(item.selected_choice_ids) <= valid:
                raise HTTPException(400, f"Lựa chọn không hợp lệ ở câu {item.question_id}")
            if q.type == QuestionType.SINGLE_CHOICE and len(item.selected_choice_ids) > 1:
                raise HTTPException(400, f"Câu {item.question_id} chỉ chọn một đáp án")
        if item.image_file_ids:
            owned = set(db.scalars(select(MediaFile.id).where(MediaFile.id.in_(item.image_file_ids),
                                                              MediaFile.owner_id == user.id)))
            if owned != set(item.image_file_ids):
                raise HTTPException(400, "Ảnh bài làm không hợp lệ")
        ans = existing.get(item.question_id)
        if ans is None:
            ans = AttemptAnswer(question_id=item.question_id)
            attempt.answers.append(ans)
            existing[item.question_id] = ans
        ans.selected_choice_ids = item.selected_choice_ids
        ans.text_answer = item.text_answer
        ans.image_file_ids = item.image_file_ids
    db.commit()
    return {"saved": len(data.answers), "deadline_at": attempt.deadline_at}


@student.post("/attempts/{attempt_id}/submit", response_model=AttemptDetail)
def submit_attempt(attempt_id: int, user: CurrentUser, db: DB):
    attempt = _my_attempt(db, user, attempt_id)
    if attempt.user_id != user.id:
        raise forbidden()
    if attempt.status == AttemptStatus.IN_PROGRESS:
        finalize_attempt(db, attempt)
        if attempt.status == AttemptStatus.SUBMITTED:
            exam = attempt.exam
            course = db.get(Course, exam.course_id) if exam.course_id else None
            graders = {exam.author_id} | ({course.teacher_id} if course else set())
            for gid in graders - {user.id}:
                notify(db, gid, "grading_needed", "Có bài tự luận cần chấm", f"{user.full_name} - {exam.title}",
                       f"/teacher/attempts/{attempt.id}")
        db.commit()
    return attempt_detail(db, attempt)


@student.get("/me/attempts", response_model=PageOut[AttemptOut])
def my_attempts(user: CurrentUser, db: DB, page: Page, exam_id: int | None = None):
    stmt = select(Attempt).where(Attempt.user_id == user.id)
    if exam_id:
        stmt = stmt.where(Attempt.exam_id == exam_id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    items = db.scalars(stmt.order_by(Attempt.id.desc()).offset(page.offset).limit(page.size)).all()
    return PageOut(items=items, total=total, page=page.page, size=page.size)
