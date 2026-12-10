"""Các hàm kiểm tra quyền truy cập dùng chung."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import utcnow
from app.models import Chapter, Course, CourseStaff, Enrollment, Lesson, ParentLink, User
from app.models.enums import CourseStatus, Role


def not_found(what: str = "Dữ liệu") -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, f"{what} không tồn tại")


def forbidden(msg: str = "Bạn không có quyền thực hiện thao tác này") -> HTTPException:
    return HTTPException(status.HTTP_403_FORBIDDEN, msg)


def is_course_staff(db: Session, user: User | None, course: Course) -> bool:
    if user is None:
        return False
    if user.role == Role.ADMIN or course.teacher_id == user.id:
        return True
    if user.role in (Role.TEACHER, Role.ASSISTANT):
        return db.scalar(
            select(CourseStaff.id).where(CourseStaff.course_id == course.id, CourseStaff.user_id == user.id)
        ) is not None
    return False


def can_edit_course(db: Session, user: User, course: Course) -> bool:
    """Trợ giảng chỉ chấm bài/trả lời hỏi đáp, không sửa nội dung."""
    if user.role == Role.ASSISTANT:
        return False
    return is_course_staff(db, user, course)


def get_course_for_edit(db: Session, user: User, course_id: int) -> Course:
    course = db.get(Course, course_id)
    if not course:
        raise not_found("Khoá học")
    if not can_edit_course(db, user, course):
        raise forbidden()
    return course


def active_enrollment(db: Session, user_id: int, course_id: int) -> Enrollment | None:
    enr = db.scalar(select(Enrollment).where(Enrollment.user_id == user_id, Enrollment.course_id == course_id))
    if enr and enr.expires_at and enr.expires_at < utcnow():
        return None
    return enr


def can_learn_course(db: Session, user: User | None, course: Course) -> bool:
    if user is None:
        return False
    if is_course_staff(db, user, course):
        return True
    if active_enrollment(db, user.id, course.id) is not None:
        return True
    if course.included_in_pro:
        from app.services.entitlements import is_pro
        return is_pro(db, user)
    return False


def lesson_with_course(db: Session, lesson_id: int) -> tuple[Lesson, Course]:
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise not_found("Bài học")
    chapter = db.get(Chapter, lesson.chapter_id)
    return lesson, db.get(Course, chapter.course_id)


def can_view_lesson(db: Session, user: User | None, lesson: Lesson, course: Course) -> bool:
    if is_course_staff(db, user, course):
        return True
    if course.status != CourseStatus.PUBLISHED:
        return False
    if lesson.is_preview:
        return True
    return can_learn_course(db, user, course)


def ensure_lesson_access(db: Session, user: User | None, lesson_id: int) -> tuple[Lesson, Course]:
    lesson, course = lesson_with_course(db, lesson_id)
    if not can_view_lesson(db, user, lesson, course):
        if user is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Vui lòng đăng nhập để học bài này")
        raise forbidden("Bạn cần đăng ký khoá học để xem bài này")
    return lesson, course


def is_parent_of(db: Session, parent: User, student_id: int) -> bool:
    return db.scalar(
        select(ParentLink.id).where(ParentLink.parent_id == parent.id, ParentLink.student_id == student_id)
    ) is not None


def ensure_can_view_student(db: Session, viewer: User, student_id: int) -> User:
    """Học sinh xem chính mình, phụ huynh xem con đã liên kết, admin xem tất cả."""
    student = db.get(User, student_id)
    if not student or student.role != Role.STUDENT:
        raise not_found("Học sinh")
    if viewer.id == student_id or viewer.role == Role.ADMIN:
        return student
    if viewer.role == Role.PARENT and is_parent_of(db, viewer, student_id):
        return student
    raise forbidden()
