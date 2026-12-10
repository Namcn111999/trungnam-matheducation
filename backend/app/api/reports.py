from datetime import date, datetime, time, timedelta, timezone

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import func, select

from app.core.deps import DB, AdminUser, CurrentUser, StaffUser
from app.models import Attempt, Course, Enrollment, Exam, LessonProgress, Order, OrderItem, User
from app.models.enums import AttemptStatus, CourseStatus, OrderStatus
from app.services.access import ensure_can_view_student, forbidden, not_found, is_course_staff
from app.services.courses import course_lesson_ids, progress_percent

router = APIRouter(tags=["Báo cáo"])
VN = timezone(timedelta(hours=7))


# ----------------------------------------------------------------- Học sinh / phụ huynh
class CourseProgress(BaseModel):
    course_id: int
    title: str
    slug: str
    progress_percent: float
    completed_lessons: int
    total_lessons: int
    last_activity: datetime | None


class ExamResult(BaseModel):
    attempt_id: int
    exam_id: int
    exam_title: str
    score_10: float | None
    status: AttemptStatus
    submitted_at: datetime | None


class StudentReport(BaseModel):
    student_id: int
    full_name: str
    grade: int | None
    courses: list[CourseProgress]
    recent_results: list[ExamResult]
    average_score_10: float | None
    total_attempts: int
    lessons_completed_last_7_days: int


def build_student_report(db, student: User) -> StudentReport:
    courses = []
    for enr in db.scalars(select(Enrollment).where(Enrollment.user_id == student.id)):
        ids = course_lesson_ids(db, enr.course_id)
        done = db.scalar(select(func.count(LessonProgress.id)).where(
            LessonProgress.user_id == student.id, LessonProgress.lesson_id.in_(ids), LessonProgress.completed.is_(True))) if ids else 0
        last = db.scalar(select(func.max(LessonProgress.updated_at)).where(
            LessonProgress.user_id == student.id, LessonProgress.lesson_id.in_(ids))) if ids else None
        courses.append(CourseProgress(course_id=enr.course_id, title=enr.course.title, slug=enr.course.slug,
                                      progress_percent=progress_percent(db, student.id, enr.course_id),
                                      completed_lessons=done, total_lessons=len(ids), last_activity=last))
    attempts = db.scalars(select(Attempt).where(Attempt.user_id == student.id, Attempt.status != AttemptStatus.IN_PROGRESS)
                          .order_by(Attempt.submitted_at.desc())).all()
    scores = [a.score_10 for a in attempts if a.status == AttemptStatus.GRADED and a.score_10 is not None]
    week_ago = datetime.now(timezone.utc) - timedelta(days=7)
    recent_done = db.scalar(select(func.count(LessonProgress.id)).where(
        LessonProgress.user_id == student.id, LessonProgress.completed_at >= week_ago))
    return StudentReport(
        student_id=student.id, full_name=student.full_name, grade=student.grade, courses=courses,
        recent_results=[ExamResult(attempt_id=a.id, exam_id=a.exam_id, exam_title=a.exam.title, score_10=a.score_10,
                                   status=a.status, submitted_at=a.submitted_at) for a in attempts[:20]],
        average_score_10=round(sum(scores) / len(scores), 2) if scores else None,
        total_attempts=len(attempts), lessons_completed_last_7_days=recent_done,
    )


@router.get("/reports/me", response_model=StudentReport)
def my_report(user: CurrentUser, db: DB):
    return build_student_report(db, user)


@router.get("/reports/students/{student_id}", response_model=StudentReport)
def student_report(student_id: int, user: CurrentUser, db: DB):
    """Phụ huynh xem báo cáo của con; admin xem mọi học sinh."""
    return build_student_report(db, ensure_can_view_student(db, user, student_id))


# ----------------------------------------------------------------- Giáo viên
class StudentInCourse(BaseModel):
    user_id: int
    full_name: str
    email: str
    enrolled_at: datetime
    progress_percent: float


class CourseReport(BaseModel):
    course_id: int
    title: str
    students: int
    revenue: int
    average_progress: float
    exam_attempts: int
    average_exam_score_10: float | None
    student_list: list[StudentInCourse]


@router.get("/reports/courses/{course_id}", response_model=CourseReport)
def course_report(course_id: int, user: StaffUser, db: DB):
    course = db.get(Course, course_id)
    if not course:
        raise not_found("Khoá học")
    if not is_course_staff(db, user, course):
        raise forbidden()
    enrollments = db.scalars(select(Enrollment).where(Enrollment.course_id == course.id).order_by(Enrollment.created_at.desc())).all()
    students = [StudentInCourse(user_id=e.user_id, full_name=e.user.full_name, email=e.user.email, enrolled_at=e.created_at,
                                progress_percent=progress_percent(db, e.user_id, course.id)) for e in enrollments]
    revenue = db.scalar(select(func.coalesce(func.sum(OrderItem.price), 0)).join(Order)
                        .where(OrderItem.course_id == course.id, Order.status == OrderStatus.PAID))
    attempts = db.scalars(select(Attempt).join(Exam).where(Exam.course_id == course.id, Attempt.status == AttemptStatus.GRADED)).all()
    scores = [a.score_10 for a in attempts if a.score_10 is not None]
    return CourseReport(
        course_id=course.id, title=course.title, students=len(students), revenue=revenue,
        average_progress=round(sum(s.progress_percent for s in students) / len(students), 1) if students else 0,
        exam_attempts=len(attempts), average_exam_score_10=round(sum(scores) / len(scores), 2) if scores else None,
        student_list=students,
    )


# ----------------------------------------------------------------- Admin
class RevenuePoint(BaseModel):
    day: date
    orders: int
    revenue: int


class RevenueByCourse(BaseModel):
    course_id: int
    title: str
    sold: int
    revenue: int


class RevenueReport(BaseModel):
    date_from: date
    date_to: date
    total_revenue: int
    total_orders: int
    by_day: list[RevenuePoint]
    by_course: list[RevenueByCourse]
    by_provider: dict[str, int]


@router.get("/admin/reports/revenue", response_model=RevenueReport)
def revenue_report(_: AdminUser, db: DB, date_from: date | None = None, date_to: date | None = None):
    """Doanh thu theo ngày (giờ Việt Nam), theo khoá học và theo cổng thanh toán."""
    today = datetime.now(VN).date()
    date_to = date_to or today
    date_from = date_from or date_to - timedelta(days=29)
    start = datetime.combine(date_from, time.min, VN)
    end = datetime.combine(date_to + timedelta(days=1), time.min, VN)
    orders = db.scalars(select(Order).where(Order.status == OrderStatus.PAID, Order.paid_at >= start, Order.paid_at < end)).all()
    by_day: dict[date, list[int]] = {}
    by_provider: dict[str, int] = {}
    by_course: dict[int, list] = {}
    for o in orders:
        d = o.paid_at.astimezone(VN).date()
        by_day.setdefault(d, [0, 0])
        by_day[d][0] += 1
        by_day[d][1] += o.total
        key = o.provider.value if o.provider else "unknown"
        by_provider[key] = by_provider.get(key, 0) + o.total
        # phân bổ giảm giá theo tỉ lệ giá từng khoá
        for item in o.items:
            if not item.course_id:
                continue
            share = round(o.total * item.price / o.subtotal) if o.subtotal else 0
            row = by_course.setdefault(item.course_id, [item.title or item.course.title, 0, 0])
            row[1] += 1
            row[2] += share
    days = []
    d = date_from
    while d <= date_to:
        n, rev = by_day.get(d, [0, 0])
        days.append(RevenuePoint(day=d, orders=n, revenue=rev))
        d += timedelta(days=1)
    return RevenueReport(
        date_from=date_from, date_to=date_to, total_revenue=sum(o.total for o in orders), total_orders=len(orders),
        by_day=days, by_provider=by_provider,
        by_course=sorted([RevenueByCourse(course_id=cid, title=t, sold=n, revenue=r) for cid, (t, n, r) in by_course.items()],
                         key=lambda x: -x.revenue),
    )


@router.get("/admin/reports/overview", response_model=dict)
def overview(_: AdminUser, db: DB):
    users_by_role = dict(db.execute(select(User.role, func.count(User.id)).group_by(User.role)).all())
    courses_by_status = dict(db.execute(select(Course.status, func.count(Course.id)).group_by(Course.status)).all())
    return {
        "users": {str(r): n for r, n in users_by_role.items()},
        "courses": {str(s): n for s, n in courses_by_status.items()},
        "enrollments": db.scalar(select(func.count(Enrollment.id))),
        "paid_orders": db.scalar(select(func.count(Order.id)).where(Order.status == OrderStatus.PAID)),
        "pending_orders": db.scalar(select(func.count(Order.id)).where(Order.status == OrderStatus.PENDING)),
        "total_revenue": db.scalar(select(func.coalesce(func.sum(Order.total), 0)).where(Order.status == OrderStatus.PAID)),
        "pending_course_reviews": courses_by_status.get(CourseStatus.PENDING_REVIEW, 0),
        "essays_waiting": db.scalar(select(func.count(Attempt.id)).where(Attempt.status == AttemptStatus.SUBMITTED)),
    }
