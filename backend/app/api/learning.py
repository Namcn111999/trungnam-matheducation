from datetime import datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select, update

from app.core.database import utcnow
from app.core.deps import DB, CurrentUser, OptionalUser, Page
from app.models import Course, Enrollment, LessonComment, LessonProgress, Notification
from app.models.enums import Role, VideoStatus
from app.schemas.common import ORM, Message, PageOut
from app.schemas.course import AttachmentOut, CourseCard, LessonOut, PlayOut
from app.schemas.user import UserPublic
from app.services import bunny
from app.services.access import ensure_lesson_access, forbidden, is_course_staff, not_found
from app.services.courses import course_lesson_ids, progress_percent, to_cards
from app.services.notify import notify

router = APIRouter(tags=["Học tập"])


# ----------------------------------------------------------------- Bài học
@router.get("/lessons/{lesson_id}", response_model=LessonOut)
def view_lesson(lesson_id: int, db: DB, user: OptionalUser):
    lesson, course = ensure_lesson_access(db, user, lesson_id)
    out = LessonOut.model_validate(lesson)
    out.course_id = course.id
    out.attachments = [AttachmentOut(id=a.id, title=a.title, file_id=a.file_id) for a in lesson.attachments]
    ids = course_lesson_ids(db, course.id)
    i = ids.index(lesson.id)
    out.prev_lesson_id = ids[i - 1] if i > 0 else None
    out.next_lesson_id = ids[i + 1] if i + 1 < len(ids) else None
    if user:
        prog = db.scalar(select(LessonProgress).where(LessonProgress.user_id == user.id, LessonProgress.lesson_id == lesson.id))
        out.completed = bool(prog and prog.completed)
        out.last_position = prog.last_position if prog else 0
    return out


@router.get("/lessons/{lesson_id}/play", response_model=PlayOut)
def play_lesson(lesson_id: int, db: DB, user: OptionalUser):
    """Link phát video có ký token, hết hạn sau vài giờ — không chia sẻ được lâu dài."""
    lesson, _ = ensure_lesson_access(db, user, lesson_id)
    if not lesson.video_guid:
        raise HTTPException(404, "Bài học không có video")
    if lesson.video_status != VideoStatus.READY:
        raise HTTPException(409, "Video đang được xử lý, vui lòng quay lại sau")
    return PlayOut(**bunny.embed_url(lesson.video_guid))


class ProgressIn(BaseModel):
    watched_seconds: int | None = Field(default=None, ge=0)
    last_position: int | None = Field(default=None, ge=0)
    completed: bool | None = None


class ProgressOut(ORM):
    lesson_id: int
    watched_seconds: int
    last_position: int
    completed: bool
    course_progress_percent: float = 0


@router.post("/lessons/{lesson_id}/progress", response_model=ProgressOut)
def save_progress(lesson_id: int, data: ProgressIn, user: CurrentUser, db: DB):
    lesson, course = ensure_lesson_access(db, user, lesson_id)
    prog = db.scalar(select(LessonProgress).where(LessonProgress.user_id == user.id, LessonProgress.lesson_id == lesson.id))
    if not prog:
        prog = LessonProgress(user_id=user.id, lesson_id=lesson.id, watched_seconds=0, last_position=0, completed=False)
        db.add(prog)
    if data.watched_seconds is not None:
        prog.watched_seconds = max(prog.watched_seconds, data.watched_seconds)
    if data.last_position is not None:
        prog.last_position = data.last_position
    # tự đánh dấu hoàn thành khi xem >= 90% video
    auto_done = lesson.duration_seconds and prog.watched_seconds >= 0.9 * lesson.duration_seconds
    if (data.completed or auto_done) and not prog.completed:
        prog.completed = True
        prog.completed_at = utcnow()
    elif data.completed is False:
        prog.completed = False
        prog.completed_at = None
    db.commit()
    out = ProgressOut.model_validate(prog)
    out.course_progress_percent = progress_percent(db, user.id, course.id)
    return out


# ----------------------------------------------------------------- Khoá học của tôi
class MyCourse(BaseModel):
    course: CourseCard
    enrolled_at: datetime
    expires_at: datetime | None
    progress_percent: float
    last_lesson_id: int | None


@router.get("/me/courses", response_model=list[MyCourse])
def my_enrolled_courses(user: CurrentUser, db: DB):
    enrollments = db.scalars(select(Enrollment).where(Enrollment.user_id == user.id).order_by(Enrollment.created_at.desc())).all()
    cards = {c.id: c for c in to_cards(db, [e.course for e in enrollments])}
    result = []
    for e in enrollments:
        ids = course_lesson_ids(db, e.course_id)
        last = db.scalar(
            select(LessonProgress.lesson_id).where(LessonProgress.user_id == user.id, LessonProgress.lesson_id.in_(ids))
            .order_by(LessonProgress.updated_at.desc()).limit(1)
        ) if ids else None
        result.append(MyCourse(course=cards[e.course_id], enrolled_at=e.created_at, expires_at=e.expires_at,
                               progress_percent=progress_percent(db, user.id, e.course_id), last_lesson_id=last))
    return result


# ----------------------------------------------------------------- Hỏi đáp
class CommentIn(BaseModel):
    content: str = Field(min_length=1, max_length=5000)
    parent_id: int | None = None


class CommentOut(ORM):
    id: int
    lesson_id: int
    parent_id: int | None
    content: str
    is_pinned: bool
    is_resolved: bool
    created_at: datetime
    user: UserPublic
    replies: list["CommentOut"] = []


CommentOut.model_rebuild()


class CommentModerateIn(BaseModel):
    is_pinned: bool | None = None
    is_resolved: bool | None = None


@router.get("/lessons/{lesson_id}/comments", response_model=PageOut[CommentOut])
def list_comments(lesson_id: int, user: CurrentUser, db: DB, page: Page):
    ensure_lesson_access(db, user, lesson_id)
    base = select(LessonComment).where(LessonComment.lesson_id == lesson_id, LessonComment.parent_id.is_(None))
    total = db.scalar(select(func.count()).select_from(base.subquery()))
    roots = db.scalars(base.order_by(LessonComment.is_pinned.desc(), LessonComment.created_at.desc())
                       .offset(page.offset).limit(page.size)).all()
    replies = db.scalars(select(LessonComment).where(LessonComment.parent_id.in_([r.id for r in roots]))
                         .order_by(LessonComment.created_at)).all() if roots else []
    by_parent: dict[int, list] = {}
    for r in replies:
        by_parent.setdefault(r.parent_id, []).append(CommentOut.model_validate(r))
    items = []
    for r in roots:
        c = CommentOut.model_validate(r)
        c.replies = by_parent.get(r.id, [])
        items.append(c)
    return PageOut(items=items, total=total, page=page.page, size=page.size)


@router.post("/lessons/{lesson_id}/comments", response_model=CommentOut, status_code=201)
def post_comment(lesson_id: int, data: CommentIn, user: CurrentUser, db: DB):
    lesson, course = ensure_lesson_access(db, user, lesson_id)
    parent = None
    if data.parent_id:
        parent = db.get(LessonComment, data.parent_id)
        if not parent or parent.lesson_id != lesson.id or parent.parent_id is not None:
            raise HTTPException(400, "Bình luận gốc không hợp lệ")
    comment = LessonComment(lesson_id=lesson.id, user_id=user.id, parent_id=data.parent_id, content=data.content)
    db.add(comment)
    link = f"/learn/{course.slug}/lessons/{lesson.id}#comments"
    if parent and parent.user_id != user.id:
        notify(db, parent.user_id, "qa_reply", f"{user.full_name} đã trả lời câu hỏi của bạn", data.content[:200], link)
    elif not parent and course.teacher_id != user.id:
        notify(db, course.teacher_id, "qa_question", f"Câu hỏi mới trong bài: {lesson.title}", data.content[:200], link)
    db.commit()
    return CommentOut.model_validate(comment)


@router.patch("/comments/{comment_id}", response_model=CommentOut)
def moderate_comment(comment_id: int, data: CommentModerateIn, user: CurrentUser, db: DB):
    comment = db.get(LessonComment, comment_id)
    if not comment:
        raise not_found("Bình luận")
    _, course = ensure_lesson_access(db, user, comment.lesson_id)
    staff = is_course_staff(db, user, course)
    if data.is_pinned is not None:
        if not staff:
            raise forbidden()
        comment.is_pinned = data.is_pinned
    if data.is_resolved is not None:
        if not staff and comment.user_id != user.id:
            raise forbidden()
        comment.is_resolved = data.is_resolved
    db.commit()
    return CommentOut.model_validate(comment)


@router.delete("/comments/{comment_id}", response_model=Message)
def delete_comment(comment_id: int, user: CurrentUser, db: DB):
    comment = db.get(LessonComment, comment_id)
    if not comment:
        raise not_found("Bình luận")
    _, course = ensure_lesson_access(db, user, comment.lesson_id)
    if comment.user_id != user.id and not is_course_staff(db, user, course):
        raise forbidden()
    db.delete(comment)
    db.commit()
    return Message(message="Đã xoá")


# ----------------------------------------------------------------- Thông báo
class NotificationOut(ORM):
    id: int
    type: str
    title: str
    body: str | None
    link: str | None
    is_read: bool
    created_at: datetime


class AnnounceIn(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    body: str | None = None
    link: str | None = None
    role: Role | None = None  # None = gửi tất cả
    course_id: int | None = None  # chỉ gửi học viên khoá này


@router.get("/notifications", response_model=PageOut[NotificationOut])
def list_notifications(user: CurrentUser, db: DB, page: Page, unread_only: bool = False):
    stmt = select(Notification).where(Notification.user_id == user.id)
    if unread_only:
        stmt = stmt.where(Notification.is_read.is_(False))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    items = db.scalars(stmt.order_by(Notification.id.desc()).offset(page.offset).limit(page.size)).all()
    return PageOut(items=items, total=total, page=page.page, size=page.size)


@router.get("/notifications/unread-count", response_model=dict)
def unread_count(user: CurrentUser, db: DB):
    n = db.scalar(select(func.count(Notification.id)).where(Notification.user_id == user.id, Notification.is_read.is_(False)))
    return {"count": n}


@router.post("/notifications/{notification_id}/read", response_model=Message)
def mark_read(notification_id: int, user: CurrentUser, db: DB):
    db.execute(update(Notification).where(Notification.id == notification_id, Notification.user_id == user.id).values(is_read=True))
    db.commit()
    return Message(message="ok")


@router.post("/notifications/read-all", response_model=Message)
def mark_all_read(user: CurrentUser, db: DB):
    db.execute(update(Notification).where(Notification.user_id == user.id).values(is_read=True))
    db.commit()
    return Message(message="ok")


@router.post("/notifications/announce", response_model=dict)
def announce(data: AnnounceIn, user: CurrentUser, db: DB):
    """Admin gửi thông báo hàng loạt; giáo viên gửi cho học viên khoá của mình."""
    from app.models import User

    if data.course_id:
        course = db.get(Course, data.course_id)
        if not course or not is_course_staff(db, user, course) or user.role == Role.ASSISTANT:
            raise forbidden()
        ids = list(db.scalars(select(Enrollment.user_id).where(Enrollment.course_id == course.id)))
    else:
        if user.role != Role.ADMIN:
            raise forbidden()
        stmt = select(User.id).where(User.is_active.is_(True))
        if data.role:
            stmt = stmt.where(User.role == data.role)
        ids = list(db.scalars(stmt))
    for uid in ids:
        notify(db, uid, "announcement", data.title, data.body, data.link)
    db.commit()
    return {"sent": len(ids)}
