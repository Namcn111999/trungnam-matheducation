from fractions import Fraction

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import utcnow
from app.models import Attempt, AttemptAnswer, ExamQuestion, Question
from app.models.enums import AttemptStatus, QuestionType


def parse_number(text: str | None) -> float | None:
    """Hiểu được '2,5', '2.5', '-3/4', ' 1 000 ', '1,5e2'."""
    if text is None:
        return None
    s = str(text).strip().replace(" ", "").replace(" ", "")
    if not s:
        return None
    s = s.replace(",", ".")
    try:
        if "/" in s:
            return float(Fraction(s))
        return float(s)
    except (ValueError, ZeroDivisionError):
        return None


def grade_auto(question: Question, answer: AttemptAnswer | None, points: float) -> tuple[bool | None, float | None]:
    """Chấm tự động. Trả (None, None) với câu tự luận (chờ giáo viên chấm)."""
    if question.type == QuestionType.ESSAY:
        return None, None
    if answer is None:
        return False, 0.0
    if question.type in (QuestionType.SINGLE_CHOICE, QuestionType.MULTIPLE_CHOICE):
        correct = {c.id for c in question.choices if c.is_correct}
        chosen = set(answer.selected_choice_ids or [])
        ok = bool(chosen) and chosen == correct
        return ok, points if ok else 0.0
    if question.type == QuestionType.NUMERIC:
        expected, got = parse_number(question.numeric_answer), parse_number(answer.text_answer)
        ok = expected is not None and got is not None and abs(expected - got) <= max(question.tolerance, 1e-9)
        return ok, points if ok else 0.0
    return None, None


def exam_points(db: Session, exam_id: int) -> dict[int, float]:
    return dict(db.execute(select(ExamQuestion.question_id, ExamQuestion.points).where(ExamQuestion.exam_id == exam_id)).all())


def recompute(attempt: Attempt, points: dict[int, float]) -> None:
    attempt.max_score = sum(points.get(qid, 0) for qid in attempt.question_order)
    pending = any(a.score is None for a in attempt.answers)
    attempt.score = round(sum(a.score or 0 for a in attempt.answers), 4)
    attempt.status = AttemptStatus.SUBMITTED if pending else AttemptStatus.GRADED


def finalize_attempt(db: Session, attempt: Attempt) -> Attempt:
    """Nộp bài: tạo câu trả lời trống cho câu bỏ qua, chấm tự động, tính điểm."""
    if attempt.status != AttemptStatus.IN_PROGRESS:
        return attempt
    points = exam_points(db, attempt.exam_id)
    existing = {a.question_id: a for a in attempt.answers}
    for qid in attempt.question_order:
        if qid not in existing:
            ans = AttemptAnswer(question_id=qid)
            attempt.answers.append(ans)
            existing[qid] = ans
    for qid, ans in existing.items():
        question = db.get(Question, qid)
        ans.is_correct, ans.score = grade_auto(question, ans if (ans.selected_choice_ids or ans.text_answer) else None,
                                               points.get(qid, 0))
        if question.type == QuestionType.ESSAY and not (ans.text_answer or ans.image_file_ids):
            ans.is_correct, ans.score = False, 0.0  # bỏ trống tự luận: 0 điểm, không cần chấm
    attempt.submitted_at = utcnow()
    recompute(attempt, points)
    return attempt
