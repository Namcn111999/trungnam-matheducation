from fastapi import APIRouter
from sqlalchemy import func, or_, select

from app.api.auth import ensure_unique
from app.core.deps import DB, AdminUser, Page
from app.core.security import hash_password
from app.models import User
from app.models.enums import Role
from app.schemas.common import PageOut
from app.schemas.user import AdminCreateUserIn, AdminUpdateUserIn, UserOut
from app.services.access import not_found

router = APIRouter(prefix="/admin/users", tags=["Quản trị - Người dùng"])


@router.get("", response_model=PageOut[UserOut])
def list_users(_: AdminUser, db: DB, page: Page, role: Role | None = None, q: str | None = None):
    stmt = select(User)
    if role:
        stmt = stmt.where(User.role == role)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(or_(func.lower(User.full_name).like(like), User.email.like(like), User.phone.like(like)))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    items = db.scalars(stmt.order_by(User.id.desc()).offset(page.offset).limit(page.size)).all()
    return PageOut(items=items, total=total, page=page.page, size=page.size)


@router.post("", response_model=UserOut, status_code=201)
def create_user(data: AdminCreateUserIn, _: AdminUser, db: DB):
    """Admin tạo tài khoản giáo viên, trợ giảng, học sinh… """
    ensure_unique(db, data.email, data.phone)
    user = User(
        email=data.email.lower(),
        phone=data.phone,
        password_hash=hash_password(data.password),
        full_name=data.full_name,
        role=data.role,
        grade=data.grade,
    )
    db.add(user)
    db.commit()
    return user


@router.get("/{user_id}", response_model=UserOut)
def get_user(user_id: int, _: AdminUser, db: DB):
    user = db.get(User, user_id)
    if not user:
        raise not_found("Người dùng")
    return user


@router.patch("/{user_id}", response_model=UserOut)
def update_user(user_id: int, data: AdminUpdateUserIn, admin: AdminUser, db: DB):
    user = db.get(User, user_id)
    if not user:
        raise not_found("Người dùng")
    changes = data.model_dump(exclude_unset=True)
    if "phone" in changes:
        ensure_unique(db, phone=changes["phone"], exclude_id=user.id)
    new_password = changes.pop("new_password", None)
    if new_password:
        user.password_hash = hash_password(new_password)
        user.token_version += 1
    if changes.get("is_active") is False or ("role" in changes and changes["role"] != user.role):
        user.token_version += 1  # buộc đăng nhập lại khi bị khoá/đổi quyền
    for k, v in changes.items():
        setattr(user, k, v)
    db.commit()
    return user
