"""Quyền theo gói Pro / mua lẻ / hạn mức miễn phí theo ngày."""

from datetime import date

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import utcnow
from app.models import DocumentPurchase, ParentLink, Plan, Subscription, SolutionView, User
from app.models.enums import AccessLevel, Role


def active_subscription(db: Session, user: User | None) -> Subscription | None:
    """Gói Pro còn hạn của chính user, hoặc gói gia đình bố/mẹ mua có tên con."""
    if user is None:
        return None
    now = utcnow()
    own = db.scalar(select(Subscription).where(Subscription.user_id == user.id, Subscription.starts_at <= now,
                                               Subscription.expires_at > now).order_by(Subscription.expires_at.desc()))
    if own:
        return own
    if user.role == Role.STUDENT:
        parent_ids = db.scalars(select(ParentLink.parent_id).where(ParentLink.student_id == user.id)).all()
        if parent_ids:
            subs = db.scalars(select(Subscription).where(Subscription.user_id.in_(parent_ids),
                                                         Subscription.starts_at <= now, Subscription.expires_at > now)).all()
            for s in subs:
                if s.student_ids and user.id in s.student_ids:
                    return s
    return None


def is_pro(db: Session, user: User | None) -> bool:
    if user is None:
        return False
    if user.role in (Role.ADMIN, Role.TEACHER, Role.ASSISTANT):
        return True
    return active_subscription(db, user) is not None


def has_document(db: Session, user: User | None, document_id: int) -> bool:
    return user is not None and db.scalar(select(DocumentPurchase.id).where(
        DocumentPurchase.user_id == user.id, DocumentPurchase.document_id == document_id)) is not None


def can_access(db: Session, user: User | None, level: AccessLevel, *, document_id: int | None = None) -> bool:
    if level == AccessLevel.FREE:
        return True
    if user is None:
        return False
    if level == AccessLevel.LOGIN:
        return True
    if is_pro(db, user):
        return True
    return level == AccessLevel.PAID and document_id is not None and has_document(db, user, document_id)


def lock_reason(level: AccessLevel, user: User | None) -> str:
    if user is None:
        return "login"
    return "pro" if level == AccessLevel.PRO else "paid"


def use_daily_solution(db: Session, user: User, solution_id: int) -> tuple[bool, int]:
    """Lời giải mức 'login': tài khoản thường xem tối đa FREE_SOLUTIONS_PER_DAY lời giải khác nhau/ngày.
    Trả về (được xem, số lượt còn lại)."""
    if is_pro(db, user):
        return True, -1
    today = date.today()
    used = db.scalar(select(func.count()).select_from(SolutionView).where(SolutionView.user_id == user.id,
                                                                          SolutionView.day == today))
    seen = db.scalar(select(SolutionView.id).where(SolutionView.user_id == user.id, SolutionView.solution_id == solution_id,
                                                   SolutionView.day == today))
    limit = settings.FREE_SOLUTIONS_PER_DAY
    if seen:
        return True, max(0, limit - used)
    if used >= limit:
        return False, 0
    db.add(SolutionView(user_id=user.id, solution_id=solution_id, day=today))
    db.commit()
    return True, limit - used - 1


def require(ok: bool, reason: str) -> None:
    if not ok:
        code = status.HTTP_401_UNAUTHORIZED if reason == "login" else status.HTTP_402_PAYMENT_REQUIRED
        msg = {"login": "Vui lòng đăng nhập", "pro": "Nội dung dành cho thành viên Pro",
               "paid": "Bạn cần mua tài liệu này hoặc nâng cấp Pro", "limit": "Bạn đã hết lượt xem miễn phí hôm nay"}
        raise HTTPException(code, msg.get(reason, reason))


def active_plans(db: Session) -> list[Plan]:
    return db.scalars(select(Plan).where(Plan.is_active.is_(True)).order_by(Plan.position)).all()
