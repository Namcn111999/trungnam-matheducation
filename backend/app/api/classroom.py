"""Lớp học – giao bài – nộp bài – chấm bài – hỏi đáp."""

import secrets
from datetime import datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select

from app.core.database import utcnow
from app.core.deps import DB, CurrentUser, Page, StaffUser, TeacherUser
from app.models import (
    Assignment, Attempt, ClassMember, Classroom, Exam, MediaFile, ParentLink, QaReply, QaThread, Submission, User,
)
from app.models.enums import AssignmentKind, AttemptStatus, QaStatus, Role, SubmissionStatus
from app.schemas.common import Message, ORM, PageOut
from app.services.access import forbidden, is_parent_of, not_found
from app.services.notify import notify

router = APIRouter(tags=["Lớp học & Bài tập"])
qa = APIRouter(prefix="/qa", tags=["Hỏi đáp"])

CODE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"


# ----------------------------------------------------------------- schemas
class ClassIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    grade: int = Field(ge=1, le=12)
    description: str | None = None


class ClassOut(ORM):
    id: int
    name: str
    grade: int
    description: str | None
    join_code: str
    teacher_id: int
    teacher_name: str | None = None
    member_count: int = 0
    open_assignments: int = 0
    is_archived: bool


class MemberOut(BaseModel):
    student_id: int
    full_name: str
    email: str
    joined_at: datetime
    submitted: int = 0
    avg_score: float | None = None


class AssignmentIn(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    instructions: str | None = None
    kind: AssignmentKind
    exam_id: int | None = None
    attachment_ids: list[int] | None = None
    due_at: datetime | None = None
    max_score: float = Field(default=10, gt=0, le=100)
    allow_late: bool = True


class AssignmentOut(ORM):
    id: int
    classroom_id: int
    classroom_name: str | None = None
    title: str
    instructions: str | None
    kind: AssignmentKind
    exam_id: int | None
    attachment_ids: list[int] | None
    due_at: datetime | None
    max_score: float
    allow_late: bool
    created_at: datetime
    submitted_count: int = 0
    member_count: int = 0
    my_status: str | None = None  # todo | submitted | graded | returned | late
    my_score: float | None = None


class SubmitIn(BaseModel):
    text: str | None = None
    file_ids: list[int] | None = None
    attempt_id: int | None = None


class SubmissionOut(ORM):
    id: int
    assignment_id: int
    student_id: int
    student_name: str | None = None
    text: str | None
    file_ids: list[int] | None
    attempt_id: int | None
    status: SubmissionStatus
    is_late: bool
    score: float | None
    feedback: str | None
    submitted_at: datetime
    graded_at: datetime | None


class GradeIn(BaseModel):
    score: float | None = Field(default=None, ge=0)
    feedback: str | None = None
    return_for_redo: bool = False


# ----------------------------------------------------------------- helpers
def _class_out(db, c: Classroom) -> ClassOut:
    out = ClassOut.model_validate(c)
    out.teacher_name = c.teacher.full_name
    out.member_count = db.scalar(select(func.count()).select_from(ClassMember).where(ClassMember.classroom_id == c.id))
    out.open_assignments = db.scalar(select(func.count()).select_from(Assignment).where(
        Assignment.classroom_id == c.id, or_(Assignment.due_at.is_(None), Assignment.due_at > utcnow())))
    return out


def _own_class(db, user: User, class_id: int) -> Classroom:
    c = db.get(Classroom, class_id)
    if not c:
        raise not_found("Lớp")
    if user.role != Role.ADMIN and c.teacher_id != user.id:
        raise forbidden()
    return c


def _is_member(db, student_id: int, class_id: int) -> bool:
    return db.scalar(select(ClassMember.id).where(ClassMember.classroom_id == class_id,
                                                  ClassMember.student_id == student_id)) is not None


def _assignment_out(db, a: Assignment, student: User | None = None) -> AssignmentOut:
    out = AssignmentOut.model_validate(a)
    out.classroom_name = a.classroom.name
    out.submitted_count = db.scalar(select(func.count()).select_from(Submission).where(Submission.assignment_id == a.id))
    out.member_count = db.scalar(select(func.count()).select_from(ClassMember).where(ClassMember.classroom_id == a.classroom_id))
    if student is not None:
        sub = db.scalar(select(Submission).where(Submission.assignment_id == a.id, Submission.student_id == student.id))
        if sub:
            out.my_status, out.my_score = sub.status.value, sub.score
        else:
            out.my_status = "late" if a.due_at and a.due_at < utcnow() else "todo"
    return out


def _check_files(db, user: User, ids: list[int] | None) -> None:
    for fid in ids or []:
        m = db.get(MediaFile, fid)
        if not m or m.owner_id != user.id:
            raise HTTPException(400, "File đính kèm không hợp lệ")


# ----------------------------------------------------------------- giáo viên: lớp
@router.get("/teacher/classes", response_model=list[ClassOut])
def teacher_classes(user: TeacherUser, db: DB):
    stmt = select(Classroom).where(Classroom.is_archived.is_(False))
    if user.role != Role.ADMIN:
        stmt = stmt.where(Classroom.teacher_id == user.id)
    return [_class_out(db, c) for c in db.scalars(stmt.order_by(Classroom.id.desc()))]


@router.post("/teacher/classes", response_model=ClassOut, status_code=201)
def create_class(data: ClassIn, user: TeacherUser, db: DB):
    while True:
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))
        if not db.scalar(select(Classroom.id).where(Classroom.join_code == code)):
            break
    c = Classroom(**data.model_dump(), teacher_id=user.id, join_code=code)
    db.add(c)
    db.commit()
    return _class_out(db, c)


@router.patch("/teacher/classes/{class_id}", response_model=ClassOut)
def update_class(class_id: int, data: ClassIn, user: TeacherUser, db: DB):
    c = _own_class(db, user, class_id)
    for k, v in data.model_dump().items():
        setattr(c, k, v)
    db.commit()
    return _class_out(db, c)


@router.post("/teacher/classes/{class_id}/archive", response_model=Message)
def archive_class(class_id: int, user: TeacherUser, db: DB):
    _own_class(db, user, class_id).is_archived = True
    db.commit()
    return Message(message="Đã lưu trữ lớp")


@router.get("/teacher/classes/{class_id}/members", response_model=list[MemberOut])
def class_members(class_id: int, user: TeacherUser, db: DB):
    c = _own_class(db, user, class_id)
    out = []
    for m in c.members:
        subs = db.scalars(select(Submission).join(Assignment).where(Assignment.classroom_id == c.id,
                                                                    Submission.student_id == m.student_id)).all()
        scored = [s.score for s in subs if s.score is not None]
        out.append(MemberOut(student_id=m.student_id, full_name=m.student.full_name, email=m.student.email,
                             joined_at=m.joined_at, submitted=len(subs),
                             avg_score=round(sum(scored) / len(scored), 2) if scored else None))
    return out


@router.delete("/teacher/classes/{class_id}/members/{student_id}", response_model=Message)
def remove_member(class_id: int, student_id: int, user: TeacherUser, db: DB):
    _own_class(db, user, class_id)
    m = db.scalar(select(ClassMember).where(ClassMember.classroom_id == class_id, ClassMember.student_id == student_id))
    if m:
        db.delete(m)
        db.commit()
    return Message(message="Đã xoá khỏi lớp")


# ----------------------------------------------------------------- học sinh: lớp
@router.post("/classes/join", response_model=ClassOut)
def join_class(data: dict, user: CurrentUser, db: DB):
    if user.role != Role.STUDENT:
        raise HTTPException(400, "Chỉ tài khoản học sinh vào lớp được")
    code = str(data.get("code", "")).strip().upper()
    c = db.scalar(select(Classroom).where(Classroom.join_code == code, Classroom.is_archived.is_(False)))
    if not c:
        raise HTTPException(404, "Mã lớp không đúng")
    if not _is_member(db, user.id, c.id):
        db.add(ClassMember(classroom_id=c.id, student_id=user.id))
        notify(db, c.teacher_id, "class_join", f"{user.full_name} đã vào lớp {c.name}", None, f"/giao-vien/lop/{c.id}")
        db.commit()
    return _class_out(db, c)


@router.get("/classes", response_model=list[ClassOut])
def my_classes(user: CurrentUser, db: DB, student_id: int | None = None):
    sid = student_id or user.id
    if sid != user.id and not (user.role == Role.PARENT and is_parent_of(db, user, sid)):
        raise forbidden()
    rows = db.scalars(select(Classroom).join(ClassMember).where(ClassMember.student_id == sid)).all()
    return [_class_out(db, c) for c in rows]


# ----------------------------------------------------------------- bài tập
@router.post("/teacher/classes/{class_id}/assignments", response_model=AssignmentOut, status_code=201)
def create_assignment(class_id: int, data: AssignmentIn, user: TeacherUser, db: DB):
    c = _own_class(db, user, class_id)
    if data.kind == AssignmentKind.EXAM:
        exam = db.get(Exam, data.exam_id) if data.exam_id else None
        if not exam or (exam.author_id != user.id and user.role != Role.ADMIN and not exam.is_public):
            raise HTTPException(400, "Chọn đề thi hợp lệ")
        exam.is_published = True
    _check_files(db, user, data.attachment_ids)
    a = Assignment(classroom_id=c.id, **data.model_dump())
    db.add(a)
    db.flush()
    for m in c.members:
        notify(db, m.student_id, "assignment", f"Bài tập mới: {a.title}", c.name, f"/hoc-sinh/bai-tap/{a.id}")
    db.commit()
    return _assignment_out(db, a)


@router.get("/teacher/classes/{class_id}/assignments", response_model=list[AssignmentOut])
def class_assignments(class_id: int, user: TeacherUser, db: DB):
    _own_class(db, user, class_id)
    rows = db.scalars(select(Assignment).where(Assignment.classroom_id == class_id).order_by(Assignment.id.desc())).all()
    return [_assignment_out(db, a) for a in rows]


@router.delete("/teacher/assignments/{assignment_id}", response_model=Message)
def delete_assignment(assignment_id: int, user: TeacherUser, db: DB):
    a = db.get(Assignment, assignment_id)
    if not a:
        raise not_found("Bài tập")
    _own_class(db, user, a.classroom_id)
    db.delete(a)
    db.commit()
    return Message(message="Đã xoá bài tập")


@router.get("/assignments", response_model=list[AssignmentOut])
def my_assignments(user: CurrentUser, db: DB, student_id: int | None = None, status: str | None = None):
    """Học sinh: bài được giao. Phụ huynh: truyền student_id của con."""
    sid = student_id or user.id
    if sid != user.id and not (user.role == Role.PARENT and is_parent_of(db, user, sid)):
        raise forbidden()
    student = db.get(User, sid)
    class_ids = select(ClassMember.classroom_id).where(ClassMember.student_id == sid)
    rows = db.scalars(select(Assignment).where(Assignment.classroom_id.in_(class_ids))
                      .order_by(Assignment.due_at.is_(None), Assignment.due_at)).all()
    out = [_assignment_out(db, a, student) for a in rows]
    return [o for o in out if not status or o.my_status == status]


@router.get("/assignments/{assignment_id}", response_model=dict)
def assignment_detail(assignment_id: int, user: CurrentUser, db: DB):
    a = db.get(Assignment, assignment_id)
    if not a:
        raise not_found("Bài tập")
    teacher = user.role == Role.ADMIN or a.classroom.teacher_id == user.id
    if not teacher and not _is_member(db, user.id, a.classroom_id):
        raise forbidden()
    sub = db.scalar(select(Submission).where(Submission.assignment_id == a.id, Submission.student_id == user.id))
    return {"assignment": _assignment_out(db, a, None if teacher else user).model_dump(mode="json"),
            "submission": SubmissionOut.model_validate(sub).model_dump(mode="json") if sub else None}


@router.post("/assignments/{assignment_id}/submit", response_model=SubmissionOut)
def submit_assignment(assignment_id: int, data: SubmitIn, user: CurrentUser, db: DB):
    a = db.get(Assignment, assignment_id)
    if not a or not _is_member(db, user.id, a.classroom_id):
        raise not_found("Bài tập")
    late = bool(a.due_at and a.due_at < utcnow())
    if late and not a.allow_late:
        raise HTTPException(400, "Đã quá hạn nộp bài")
    _check_files(db, user, data.file_ids)
    score = None
    if a.kind == AssignmentKind.EXAM:
        att = db.get(Attempt, data.attempt_id) if data.attempt_id else None
        if not att or att.user_id != user.id or att.exam_id != a.exam_id or att.status == AttemptStatus.IN_PROGRESS:
            raise HTTPException(400, "Hãy nộp bài thi trước khi nộp bài tập")
        if att.score_10 is not None:
            score = round(att.score_10 * a.max_score / 10, 2)
    elif not data.text and not data.file_ids:
        raise HTTPException(400, "Bài nộp đang trống")
    sub = db.scalar(select(Submission).where(Submission.assignment_id == a.id, Submission.student_id == user.id))
    if sub and sub.status == SubmissionStatus.GRADED:
        raise HTTPException(400, "Bài đã được chấm")
    if not sub:
        sub = Submission(assignment_id=a.id, student_id=user.id)
        db.add(sub)
    sub.text, sub.file_ids, sub.attempt_id = data.text, data.file_ids, data.attempt_id
    sub.submitted_at, sub.is_late = utcnow(), late
    if score is not None and (att.status == AttemptStatus.GRADED):
        sub.status, sub.score, sub.graded_at = SubmissionStatus.GRADED, score, utcnow()
    else:
        sub.status = SubmissionStatus.SUBMITTED
        notify(db, a.classroom.teacher_id, "submission", f"{user.full_name} đã nộp: {a.title}", None,
               f"/giao-vien/cham-bai?assignment={a.id}")
    db.commit()
    return sub


@router.get("/teacher/assignments/{assignment_id}/submissions", response_model=list[SubmissionOut])
def list_submissions(assignment_id: int, user: StaffUser, db: DB):
    a = db.get(Assignment, assignment_id)
    if not a:
        raise not_found("Bài tập")
    if user.role != Role.ADMIN and a.classroom.teacher_id != user.id:
        raise forbidden()
    rows = db.scalars(select(Submission).where(Submission.assignment_id == a.id).order_by(Submission.submitted_at)).all()
    out = []
    for s in rows:
        o = SubmissionOut.model_validate(s)
        o.student_name = s.student.full_name
        out.append(o)
    return out


@router.get("/teacher/submissions/pending", response_model=list[dict])
def pending_submissions(user: StaffUser, db: DB):
    stmt = select(Submission).join(Assignment).join(Classroom).where(Submission.status == SubmissionStatus.SUBMITTED)
    if user.role != Role.ADMIN:
        stmt = stmt.where(Classroom.teacher_id == user.id)
    rows = db.scalars(stmt.order_by(Submission.submitted_at)).all()
    return [{"id": s.id, "assignment_id": s.assignment_id, "assignment_title": s.assignment.title,
             "classroom": s.assignment.classroom.name, "student_name": s.student.full_name,
             "submitted_at": s.submitted_at, "is_late": s.is_late, "max_score": s.assignment.max_score,
             "text": s.text, "file_ids": s.file_ids} for s in rows]


@router.post("/teacher/submissions/{submission_id}/grade", response_model=SubmissionOut)
def grade_submission(submission_id: int, data: GradeIn, user: StaffUser, db: DB):
    s = db.get(Submission, submission_id)
    if not s:
        raise not_found("Bài nộp")
    a = s.assignment
    if user.role != Role.ADMIN and a.classroom.teacher_id != user.id:
        raise forbidden()
    if data.return_for_redo:
        s.status = SubmissionStatus.RETURNED
        s.feedback = data.feedback
        notify(db, s.student_id, "submission_returned", f"Cần làm lại: {a.title}", data.feedback, f"/hoc-sinh/bai-tap/{a.id}")
    else:
        if data.score is None or data.score > a.max_score:
            raise HTTPException(400, f"Điểm từ 0 đến {a.max_score:g}")
        s.status, s.score, s.feedback = SubmissionStatus.GRADED, data.score, data.feedback
        s.graded_at, s.graded_by = utcnow(), user.id
        notify(db, s.student_id, "submission_graded", f"Đã chấm: {a.title} — {data.score:g}/{a.max_score:g}",
               data.feedback, f"/hoc-sinh/bai-tap/{a.id}")
        for pid in db.scalars(select(ParentLink.parent_id).where(ParentLink.student_id == s.student_id)):
            notify(db, pid, "child_graded", f"Con được {data.score:g}/{a.max_score:g} bài {a.title}", None, "/phu-huynh")
    db.commit()
    return s


# ----------------------------------------------------------------- hỏi đáp
class ThreadIn(BaseModel):
    title: str = Field(min_length=5, max_length=255)
    content: str = Field(min_length=5)
    grade: int | None = Field(default=None, ge=1, le=12)
    topic: str | None = None
    image_ids: list[int] | None = None
    classroom_id: int | None = None


class ReplyIn(BaseModel):
    content: str = Field(min_length=2)
    image_ids: list[int] | None = None


def _thread_out(t: QaThread) -> dict:
    return {"id": t.id, "title": t.title, "content": t.content, "grade": t.grade, "topic": t.topic,
            "image_ids": t.image_ids, "status": t.status, "reply_count": t.reply_count,
            "accepted_reply_id": t.accepted_reply_id, "created_at": t.created_at,
            "author": {"id": t.author.id, "full_name": t.author.full_name, "role": t.author.role}}


@qa.get("", response_model=PageOut[dict])
def list_threads(user: CurrentUser, db: DB, page: Page, grade: int | None = None, status: QaStatus | None = None,
                 q: str | None = None, mine: bool = False):
    stmt = select(QaThread)
    if grade:
        stmt = stmt.where(QaThread.grade == grade)
    if status:
        stmt = stmt.where(QaThread.status == status)
    if q:
        stmt = stmt.where(QaThread.title.ilike(f"%{q}%"))
    if mine:
        stmt = stmt.where(QaThread.author_id == user.id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(QaThread.id.desc()).offset(page.offset).limit(page.size)).all()
    return PageOut(items=[_thread_out(t) for t in rows], total=total, page=page.page, size=page.size)


@qa.post("", response_model=dict, status_code=201)
def create_thread(data: ThreadIn, user: CurrentUser, db: DB):
    _check_files(db, user, data.image_ids)
    t = QaThread(author_id=user.id, **data.model_dump())
    db.add(t)
    db.flush()
    if data.classroom_id:
        c = db.get(Classroom, data.classroom_id)
        if c and _is_member(db, user.id, c.id):
            notify(db, c.teacher_id, "qa_new", f"Câu hỏi mới: {t.title}", None, f"/hoi-dap/{t.id}")
    db.commit()
    return _thread_out(t)


@qa.get("/{thread_id}", response_model=dict)
def get_thread(thread_id: int, user: CurrentUser, db: DB):
    t = db.get(QaThread, thread_id)
    if not t:
        raise not_found("Câu hỏi")
    replies = db.scalars(select(QaReply).where(QaReply.thread_id == t.id).order_by(QaReply.id)).all()
    return {**_thread_out(t), "replies": [
        {"id": r.id, "content": r.content, "image_ids": r.image_ids, "created_at": r.created_at,
         "author": {"id": r.author.id, "full_name": r.author.full_name, "role": r.author.role}} for r in replies]}


@qa.post("/{thread_id}/replies", response_model=dict, status_code=201)
def reply_thread(thread_id: int, data: ReplyIn, user: CurrentUser, db: DB):
    t = db.get(QaThread, thread_id)
    if not t or t.status == QaStatus.CLOSED:
        raise not_found("Câu hỏi")
    _check_files(db, user, data.image_ids)
    r = QaReply(thread_id=t.id, author_id=user.id, **data.model_dump())
    db.add(r)
    t.reply_count += 1
    if user.role in (Role.TEACHER, Role.ASSISTANT, Role.ADMIN):
        t.status = QaStatus.ANSWERED
    if user.id != t.author_id:
        notify(db, t.author_id, "qa_reply", f"{user.full_name} đã trả lời: {t.title}", None, f"/hoi-dap/{t.id}")
    db.commit()
    return {"id": r.id}


@qa.post("/{thread_id}/accept/{reply_id}", response_model=Message)
def accept_reply(thread_id: int, reply_id: int, user: CurrentUser, db: DB):
    t = db.get(QaThread, thread_id)
    if not t or (t.author_id != user.id and user.role != Role.ADMIN):
        raise forbidden()
    t.accepted_reply_id, t.status = reply_id, QaStatus.ANSWERED
    db.commit()
    return Message(message="Đã chọn câu trả lời hay nhất")
