import re
import unicodedata

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Chapter, Course, Enrollment, Lesson, LessonProgress, User
from app.schemas.course import ChapterOut, CourseCard, CourseDetail, CourseManageOut, LessonBrief
from app.schemas.user import UserPublic
from app.services.access import active_enrollment, is_course_staff


def slugify(text: str) -> str:
    text = text.replace("đ", "d").replace("Đ", "D")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text[:180] or "khoa-hoc"


def unique_slug(db: Session, base: str, exclude_id: int | None = None) -> str:
    base = slugify(base)
    slug, i = base, 2
    while True:
        q = select(Course.id).where(Course.slug == slug)
        if exclude_id:
            q = q.where(Course.id != exclude_id)
        if not db.scalar(q):
            return slug
        slug = f"{base}-{i}"
        i += 1


def course_lesson_ids(db: Session, course_id: int) -> list[int]:
    return list(db.scalars(
        select(Lesson.id).join(Chapter).where(Chapter.course_id == course_id).order_by(Chapter.position, Lesson.position)
    ))


def counts_for(db: Session, course_ids: list[int]) -> tuple[dict, dict]:
    if not course_ids:
        return {}, {}
    lessons = dict(db.execute(
        select(Chapter.course_id, func.count(Lesson.id)).join(Lesson).where(Chapter.course_id.in_(course_ids))
        .group_by(Chapter.course_id)
    ).all())
    students = dict(db.execute(
        select(Enrollment.course_id, func.count(Enrollment.id)).where(Enrollment.course_id.in_(course_ids))
        .group_by(Enrollment.course_id)
    ).all())
    return lessons, students


def to_cards(db: Session, courses: list[Course]) -> list[CourseCard]:
    lessons, students = counts_for(db, [c.id for c in courses])
    out = []
    for c in courses:
        card = CourseCard.model_validate(c)
        card.teacher = UserPublic.model_validate(c.teacher)
        card.lesson_count = lessons.get(c.id, 0)
        card.student_count = students.get(c.id, 0)
        out.append(card)
    return out


def progress_percent(db: Session, user_id: int, course_id: int) -> float:
    ids = course_lesson_ids(db, course_id)
    if not ids:
        return 0.0
    done = db.scalar(select(func.count(LessonProgress.id)).where(
        LessonProgress.user_id == user_id, LessonProgress.lesson_id.in_(ids), LessonProgress.completed.is_(True)
    ))
    return round(done / len(ids) * 100, 1)


def course_detail(db: Session, course: Course, user: User | None, manage: bool = False) -> CourseDetail:
    card = to_cards(db, [course])[0]
    cls = CourseManageOut if manage else CourseDetail
    data = {k: getattr(course, k) for k in cls.model_fields if k not in ("chapters", "teacher") and hasattr(course, k)}
    data.update(teacher=card.teacher, lesson_count=card.lesson_count, student_count=card.student_count)
    detail = cls.model_validate(data)
    completed: set[int] = set()
    if user:
        detail.can_manage = is_course_staff(db, user, course)
        detail.is_enrolled = active_enrollment(db, user.id, course.id) is not None
        if detail.is_enrolled:
            completed = set(db.scalars(select(LessonProgress.lesson_id).where(
                LessonProgress.user_id == user.id, LessonProgress.completed.is_(True)
            )))
            detail.progress_percent = progress_percent(db, user.id, course.id)
    chapters = []
    for ch in course.chapters:
        lessons = []
        for ls in ch.lessons:
            brief = LessonBrief.model_validate(ls)
            if detail.is_enrolled:
                brief.completed = ls.id in completed
            lessons.append(brief)
        chapters.append(ChapterOut(id=ch.id, title=ch.title, position=ch.position, lessons=lessons))
    detail.chapters = chapters
    return detail
