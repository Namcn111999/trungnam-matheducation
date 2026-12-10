from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import delete, func, or_, select

from app.core.config import settings
from app.core.database import utcnow
from app.core.deps import DB, AdminUser, OptionalUser, Page, StaffUser, TeacherUser
from app.models import Chapter, Course, CourseStaff, Enrollment, Exam, Lesson, LessonAttachment, MediaFile, User
from app.models.enums import CourseStatus, LessonKind, Role, VideoStatus
from app.schemas.common import Message, PageOut
from app.schemas.course import (
    AttachmentIn,
    AttachmentOut,
    ChapterIn,
    ChapterOut,
    CourseCard,
    CourseCreate,
    CourseDetail,
    CourseManageOut,
    CourseUpdate,
    LessonCreate,
    LessonOut,
    LessonUpdate,
    ReorderIn,
    ReviewIn,
    StaffIn,
    VideoUploadOut,
)
from app.schemas.user import UserPublic
from app.services import bunny
from app.services.access import forbidden, get_course_for_edit, is_course_staff, lesson_with_course, not_found
from app.services.courses import course_detail, slugify, to_cards, unique_slug
from app.services.notify import notify

public = APIRouter(prefix="/courses", tags=["Khoá học (công khai)"])
manage = APIRouter(prefix="/teacher", tags=["Giáo viên - Quản lý khoá học"])
admin = APIRouter(prefix="/admin/courses", tags=["Quản trị - Duyệt khoá học"])
webhooks = APIRouter(prefix="/webhooks", tags=["Webhook"])


# ----------------------------------------------------------------- Công khai
@public.get("", response_model=PageOut[CourseCard])
def list_courses(
    db: DB, page: Page,
    grade: int | None = None, topic: str | None = None, q: str | None = None,
    featured: bool | None = None, teacher_id: int | None = None,
    sort: str = Query("newest", pattern="^(newest|popular|price_asc|price_desc)$"),
):
    stmt = select(Course).where(Course.status == CourseStatus.PUBLISHED)
    if grade:
        stmt = stmt.where(Course.grade == grade)
    if topic:
        stmt = stmt.where(Course.topic == topic)
    if teacher_id:
        stmt = stmt.where(Course.teacher_id == teacher_id)
    if featured is not None:
        stmt = stmt.where(Course.is_featured.is_(featured))
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(or_(func.lower(Course.title).like(like), func.lower(Course.short_description).like(like),
                              Course.slug.like(f"%{slugify(q)}%")))  # tìm không dấu: "phuong trinh"
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    price = func.coalesce(Course.sale_price, Course.price)
    if sort == "popular":
        sub = select(Enrollment.course_id, func.count(Enrollment.id).label("n")).group_by(Enrollment.course_id).subquery()
        stmt = stmt.outerjoin(sub, sub.c.course_id == Course.id).order_by(func.coalesce(sub.c.n, 0).desc(), Course.id.desc())
    elif sort == "price_asc":
        stmt = stmt.order_by(price.asc())
    elif sort == "price_desc":
        stmt = stmt.order_by(price.desc())
    else:
        stmt = stmt.order_by(Course.published_at.desc(), Course.id.desc())
    courses = db.scalars(stmt.offset(page.offset).limit(page.size)).all()
    return PageOut(items=to_cards(db, courses), total=total, page=page.page, size=page.size)


@public.get("/topics", response_model=list[str])
def list_topics(db: DB, grade: int | None = None):
    stmt = select(Course.topic).where(Course.status == CourseStatus.PUBLISHED, Course.topic.is_not(None)).distinct()
    if grade:
        stmt = stmt.where(Course.grade == grade)
    return sorted(db.scalars(stmt).all())


@public.get("/{slug}", response_model=CourseDetail)
def get_course(slug: str, db: DB, user: OptionalUser):
    course = db.scalar(select(Course).where(Course.slug == slug))
    if not course or (course.status != CourseStatus.PUBLISHED and not is_course_staff(db, user, course)):
        raise not_found("Khoá học")
    return course_detail(db, course, user)


# ----------------------------------------------------------------- Giáo viên: khoá học
@manage.get("/courses", response_model=PageOut[CourseCard])
def my_courses(user: StaffUser, db: DB, page: Page, status: CourseStatus | None = None):
    stmt = select(Course)
    if user.role != Role.ADMIN:
        staff_ids = select(CourseStaff.course_id).where(CourseStaff.user_id == user.id)
        stmt = stmt.where(or_(Course.teacher_id == user.id, Course.id.in_(staff_ids)))
    if status:
        stmt = stmt.where(Course.status == status)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    courses = db.scalars(stmt.order_by(Course.updated_at.desc()).offset(page.offset).limit(page.size)).all()
    return PageOut(items=to_cards(db, courses), total=total, page=page.page, size=page.size)


@manage.post("/courses", response_model=CourseManageOut, status_code=201)
def create_course(data: CourseCreate, user: TeacherUser, db: DB):
    fields = data.model_dump(exclude={"slug"})
    course = Course(**fields, slug=unique_slug(db, data.slug or data.title), teacher_id=user.id)
    db.add(course)
    db.commit()
    return course_detail(db, course, user, manage=True)


@manage.get("/courses/{course_id}", response_model=CourseManageOut)
def get_my_course(course_id: int, user: StaffUser, db: DB):
    course = db.get(Course, course_id)
    if not course:
        raise not_found("Khoá học")
    if not is_course_staff(db, user, course):
        raise forbidden()
    return course_detail(db, course, user, manage=True)


@manage.patch("/courses/{course_id}", response_model=CourseManageOut)
def update_course(course_id: int, data: CourseUpdate, user: TeacherUser, db: DB):
    course = get_course_for_edit(db, user, course_id)
    changes = data.model_dump(exclude_unset=True)
    if "is_featured" in changes and user.role != Role.ADMIN:
        changes.pop("is_featured")
    if "slug" in changes and changes["slug"]:
        changes["slug"] = unique_slug(db, changes["slug"], exclude_id=course.id)
    for k, v in changes.items():
        setattr(course, k, v)
    db.commit()
    return course_detail(db, course, user, manage=True)


@manage.delete("/courses/{course_id}", response_model=Message)
def delete_course(course_id: int, user: TeacherUser, db: DB):
    course = get_course_for_edit(db, user, course_id)
    if db.scalar(select(Enrollment.id).where(Enrollment.course_id == course.id).limit(1)):
        course.status = CourseStatus.ARCHIVED
        db.commit()
        return Message(message="Khoá học đã có học viên nên được chuyển sang lưu trữ")
    db.delete(course)
    db.commit()
    return Message(message="Đã xoá khoá học")


@manage.post("/courses/{course_id}/submit", response_model=CourseManageOut)
def submit_course(course_id: int, user: TeacherUser, db: DB):
    """Gửi duyệt (hoặc xuất bản luôn nếu là admin / không bật duyệt)."""
    course = get_course_for_edit(db, user, course_id)
    if not course.chapters or not any(ch.lessons for ch in course.chapters):
        raise HTTPException(400, "Khoá học cần ít nhất một bài học trước khi xuất bản")
    if user.role == Role.ADMIN or not settings.REQUIRE_COURSE_REVIEW:
        course.status = CourseStatus.PUBLISHED
        course.published_at = course.published_at or utcnow()
    else:
        course.status = CourseStatus.PENDING_REVIEW
        for admin_id in db.scalars(select(User.id).where(User.role == Role.ADMIN, User.is_active.is_(True))):
            notify(db, admin_id, "course_review", "Có khoá học chờ duyệt", course.title, f"/admin/courses/{course.id}")
    course.review_note = None
    db.commit()
    return course_detail(db, course, user, manage=True)


@manage.post("/courses/{course_id}/unpublish", response_model=CourseManageOut)
def unpublish_course(course_id: int, user: TeacherUser, db: DB):
    course = get_course_for_edit(db, user, course_id)
    course.status = CourseStatus.DRAFT
    db.commit()
    return course_detail(db, course, user, manage=True)


@manage.get("/courses/{course_id}/staff", response_model=list[UserPublic])
def list_staff(course_id: int, user: StaffUser, db: DB):
    course = db.get(Course, course_id)
    if not course or not is_course_staff(db, user, course):
        raise forbidden()
    return db.scalars(select(User).join(CourseStaff, CourseStaff.user_id == User.id).where(CourseStaff.course_id == course_id)).all()


@manage.post("/courses/{course_id}/staff", response_model=Message)
def add_staff(course_id: int, data: StaffIn, user: TeacherUser, db: DB):
    course = get_course_for_edit(db, user, course_id)
    member = db.get(User, data.user_id)
    if not member or member.role not in (Role.TEACHER, Role.ASSISTANT):
        raise HTTPException(400, "Chỉ thêm được giáo viên hoặc trợ giảng")
    if not db.scalar(select(CourseStaff.id).where(CourseStaff.course_id == course.id, CourseStaff.user_id == member.id)):
        db.add(CourseStaff(course_id=course.id, user_id=member.id))
        notify(db, member.id, "course_staff", "Bạn được thêm vào khoá học", course.title, f"/teacher/courses/{course.id}")
        db.commit()
    return Message(message="Đã thêm vào khoá học")


@manage.delete("/courses/{course_id}/staff/{user_id}", response_model=Message)
def remove_staff(course_id: int, user_id: int, user: TeacherUser, db: DB):
    course = get_course_for_edit(db, user, course_id)
    db.execute(delete(CourseStaff).where(CourseStaff.course_id == course.id, CourseStaff.user_id == user_id))
    db.commit()
    return Message(message="Đã gỡ khỏi khoá học")


# ----------------------------------------------------------------- Giáo viên: chương
def _chapter_for_edit(db, user, chapter_id: int) -> Chapter:
    chapter = db.get(Chapter, chapter_id)
    if not chapter:
        raise not_found("Chương")
    get_course_for_edit(db, user, chapter.course_id)
    return chapter


@manage.post("/courses/{course_id}/chapters", response_model=ChapterOut, status_code=201)
def create_chapter(course_id: int, data: ChapterIn, user: TeacherUser, db: DB):
    course = get_course_for_edit(db, user, course_id)
    pos = db.scalar(select(func.coalesce(func.max(Chapter.position), -1)).where(Chapter.course_id == course.id)) + 1
    chapter = Chapter(course_id=course.id, title=data.title, position=pos)
    db.add(chapter)
    db.commit()
    return ChapterOut(id=chapter.id, title=chapter.title, position=chapter.position, lessons=[])


@manage.patch("/chapters/{chapter_id}", response_model=ChapterOut)
def rename_chapter(chapter_id: int, data: ChapterIn, user: TeacherUser, db: DB):
    chapter = _chapter_for_edit(db, user, chapter_id)
    chapter.title = data.title
    db.commit()
    return ChapterOut(id=chapter.id, title=chapter.title, position=chapter.position, lessons=[])


@manage.delete("/chapters/{chapter_id}", response_model=Message)
def delete_chapter(chapter_id: int, user: TeacherUser, db: DB):
    chapter = _chapter_for_edit(db, user, chapter_id)
    for ls in chapter.lessons:
        if ls.video_guid:
            bunny.delete_video(ls.video_guid)
    db.delete(chapter)
    db.commit()
    return Message(message="Đã xoá chương")


@manage.post("/courses/{course_id}/chapters/reorder", response_model=Message)
def reorder_chapters(course_id: int, data: ReorderIn, user: TeacherUser, db: DB):
    course = get_course_for_edit(db, user, course_id)
    chapters = {c.id: c for c in course.chapters}
    if set(data.ids) != set(chapters):
        raise HTTPException(400, "Danh sách chương không khớp")
    for i, cid in enumerate(data.ids):
        chapters[cid].position = i
    db.commit()
    return Message(message="Đã sắp xếp lại")


# ----------------------------------------------------------------- Giáo viên: bài học
def _lesson_for_edit(db, user, lesson_id: int) -> Lesson:
    lesson, course = lesson_with_course(db, lesson_id)
    get_course_for_edit(db, user, course.id)
    return lesson


def _lesson_out(lesson: Lesson, course_id: int) -> LessonOut:
    out = LessonOut.model_validate(lesson)
    out.course_id = course_id
    out.attachments = [AttachmentOut(id=a.id, title=a.title, file_id=a.file_id) for a in lesson.attachments]
    return out


def _check_exam(db, exam_id: int | None, user):
    if exam_id is None:
        return
    exam = db.get(Exam, exam_id)
    if not exam:
        raise not_found("Đề thi")
    if exam.author_id != user.id and user.role != Role.ADMIN:
        raise forbidden("Chỉ gắn được đề thi do bạn tạo")


@manage.post("/chapters/{chapter_id}/lessons", response_model=LessonOut, status_code=201)
def create_lesson(chapter_id: int, data: LessonCreate, user: TeacherUser, db: DB):
    chapter = _chapter_for_edit(db, user, chapter_id)
    _check_exam(db, data.exam_id, user)
    pos = db.scalar(select(func.coalesce(func.max(Lesson.position), -1)).where(Lesson.chapter_id == chapter.id)) + 1
    lesson = Lesson(chapter_id=chapter.id, position=pos, **data.model_dump())
    db.add(lesson)
    db.commit()
    return _lesson_out(lesson, chapter.course_id)


@manage.get("/lessons/{lesson_id}", response_model=LessonOut)
def get_lesson_for_edit(lesson_id: int, user: TeacherUser, db: DB):
    lesson = _lesson_for_edit(db, user, lesson_id)
    return _lesson_out(lesson, lesson.chapter.course_id)


@manage.patch("/lessons/{lesson_id}", response_model=LessonOut)
def update_lesson(lesson_id: int, data: LessonUpdate, user: TeacherUser, db: DB):
    lesson = _lesson_for_edit(db, user, lesson_id)
    changes = data.model_dump(exclude_unset=True)
    if "exam_id" in changes:
        _check_exam(db, changes["exam_id"], user)
    new_chapter_id = changes.pop("chapter_id", None)
    if new_chapter_id and new_chapter_id != lesson.chapter_id:
        target = _chapter_for_edit(db, user, new_chapter_id)
        if target.course_id != lesson.chapter.course_id:
            raise HTTPException(400, "Chỉ chuyển được sang chương trong cùng khoá học")
        lesson.chapter_id = target.id
        lesson.position = db.scalar(select(func.coalesce(func.max(Lesson.position), -1)).where(Lesson.chapter_id == target.id)) + 1
    for k, v in changes.items():
        setattr(lesson, k, v)
    if lesson.kind == LessonKind.EXAM and not lesson.exam_id:
        raise HTTPException(400, "Bài học dạng đề thi cần exam_id")
    db.commit()
    db.refresh(lesson)
    return _lesson_out(lesson, lesson.chapter.course_id)


@manage.delete("/lessons/{lesson_id}", response_model=Message)
def delete_lesson(lesson_id: int, user: TeacherUser, db: DB):
    lesson = _lesson_for_edit(db, user, lesson_id)
    if lesson.video_guid:
        bunny.delete_video(lesson.video_guid)
    db.delete(lesson)
    db.commit()
    return Message(message="Đã xoá bài học")


@manage.post("/chapters/{chapter_id}/lessons/reorder", response_model=Message)
def reorder_lessons(chapter_id: int, data: ReorderIn, user: TeacherUser, db: DB):
    chapter = _chapter_for_edit(db, user, chapter_id)
    lessons = {ls.id: ls for ls in chapter.lessons}
    if set(data.ids) != set(lessons):
        raise HTTPException(400, "Danh sách bài học không khớp")
    for i, lid in enumerate(data.ids):
        lessons[lid].position = i
    db.commit()
    return Message(message="Đã sắp xếp lại")


@manage.post("/lessons/{lesson_id}/attachments", response_model=AttachmentOut, status_code=201)
def add_attachment(lesson_id: int, data: AttachmentIn, user: TeacherUser, db: DB):
    lesson = _lesson_for_edit(db, user, lesson_id)
    media = db.get(MediaFile, data.file_id)
    if not media or (media.owner_id != user.id and user.role != Role.ADMIN):
        raise not_found("File")
    att = LessonAttachment(lesson_id=lesson.id, file_id=media.id, title=data.title or media.filename)
    db.add(att)
    db.commit()
    return AttachmentOut(id=att.id, title=att.title, file_id=att.file_id)


@manage.delete("/attachments/{attachment_id}", response_model=Message)
def remove_attachment(attachment_id: int, user: TeacherUser, db: DB):
    att = db.get(LessonAttachment, attachment_id)
    if not att:
        raise not_found("Tài liệu")
    _lesson_for_edit(db, user, att.lesson_id)
    db.delete(att)
    db.commit()
    return Message(message="Đã gỡ tài liệu")


# ----------------------------------------------------------------- Video (Bunny Stream)
@manage.post("/lessons/{lesson_id}/video", response_model=VideoUploadOut)
def start_video_upload(lesson_id: int, user: TeacherUser, db: DB):
    """Tạo video trên Bunny và trả thông tin để frontend upload trực tiếp bằng tus-js-client.
    Gọi lại để thay video mới (video cũ sẽ bị xoá)."""
    lesson = _lesson_for_edit(db, user, lesson_id)
    old = lesson.video_guid
    guid = bunny.create_video(f"[{lesson.id}] {lesson.title}")
    lesson.video_guid = guid
    lesson.video_status = VideoStatus.UPLOADING
    lesson.kind = LessonKind.VIDEO
    db.commit()
    if old:
        bunny.delete_video(old)
    return VideoUploadOut(video_guid=guid, tus=bunny.tus_credentials(guid))


def sync_video(db, lesson: Lesson) -> Lesson:
    info = bunny.get_video(lesson.video_guid)
    lesson.video_status = bunny.map_status(info.get("status"))
    if info.get("length"):
        lesson.duration_seconds = int(info["length"])
    db.commit()
    return lesson


@manage.post("/lessons/{lesson_id}/video/sync", response_model=LessonOut)
def sync_video_status(lesson_id: int, user: TeacherUser, db: DB):
    lesson = _lesson_for_edit(db, user, lesson_id)
    if not lesson.video_guid:
        raise HTTPException(400, "Bài học chưa có video")
    sync_video(db, lesson)
    return _lesson_out(lesson, lesson.chapter.course_id)


@manage.delete("/lessons/{lesson_id}/video", response_model=Message)
def remove_video(lesson_id: int, user: TeacherUser, db: DB):
    lesson = _lesson_for_edit(db, user, lesson_id)
    if lesson.video_guid:
        bunny.delete_video(lesson.video_guid)
    lesson.video_guid = None
    lesson.video_status = VideoStatus.NONE
    lesson.duration_seconds = 0
    db.commit()
    return Message(message="Đã xoá video")


@webhooks.post("/bunny")
def bunny_webhook(payload: dict, db: DB):
    """Bunny gọi khi video mã hoá xong. Không tin dữ liệu gửi đến: đọc lại trạng thái từ API của Bunny."""
    guid = payload.get("VideoGuid")
    if guid:
        lesson = db.scalar(select(Lesson).where(Lesson.video_guid == guid))
        if lesson:
            try:
                sync_video(db, lesson)
            except HTTPException:
                pass
    return {"ok": True}


# ----------------------------------------------------------------- Admin duyệt
@admin.get("/pending", response_model=list[CourseCard])
def pending_courses(_: AdminUser, db: DB):
    courses = db.scalars(select(Course).where(Course.status == CourseStatus.PENDING_REVIEW).order_by(Course.updated_at)).all()
    return to_cards(db, courses)


@admin.post("/{course_id}/approve", response_model=CourseManageOut)
def approve_course(course_id: int, admin_user: AdminUser, db: DB):
    course = db.get(Course, course_id)
    if not course:
        raise not_found("Khoá học")
    course.status = CourseStatus.PUBLISHED
    course.published_at = course.published_at or utcnow()
    course.review_note = None
    notify(db, course.teacher_id, "course_approved", "Khoá học đã được duyệt", course.title, f"/courses/{course.slug}")
    db.commit()
    return course_detail(db, course, admin_user, manage=True)


@admin.post("/{course_id}/reject", response_model=CourseManageOut)
def reject_course(course_id: int, data: ReviewIn, admin_user: AdminUser, db: DB):
    course = db.get(Course, course_id)
    if not course:
        raise not_found("Khoá học")
    course.status = CourseStatus.DRAFT
    course.review_note = data.note
    notify(db, course.teacher_id, "course_rejected", "Khoá học cần chỉnh sửa", data.note, f"/teacher/courses/{course.id}")
    db.commit()
    return course_detail(db, course, admin_user, manage=True)
