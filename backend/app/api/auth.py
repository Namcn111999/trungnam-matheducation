from fastapi import APIRouter, HTTPException, status
from sqlalchemy import or_, select

from app.core.database import utcnow
from app.core.deps import DB, CurrentUser
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models import User
from app.schemas.common import Message
from app.schemas.user import ChangePasswordIn, LoginIn, MeOut, RefreshIn, RegisterIn, TokenOut, UpdateMeIn

router = APIRouter(prefix="/auth", tags=["Tài khoản"])


def issue_tokens(user: User) -> TokenOut:
    return TokenOut(
        access_token=create_access_token(user.id, user.token_version),
        refresh_token=create_refresh_token(user.id, user.token_version),
    )


def ensure_unique(db, email: str | None = None, phone: str | None = None, exclude_id: int | None = None):
    if email:
        q = select(User.id).where(User.email == email.lower())
        if exclude_id:
            q = q.where(User.id != exclude_id)
        if db.scalar(q):
            raise HTTPException(status.HTTP_409_CONFLICT, "Email đã được sử dụng")
    if phone:
        q = select(User.id).where(User.phone == phone)
        if exclude_id:
            q = q.where(User.id != exclude_id)
        if db.scalar(q):
            raise HTTPException(status.HTTP_409_CONFLICT, "Số điện thoại đã được sử dụng")


def me_out(user: User) -> MeOut:
    out = MeOut.model_validate(user)
    out.parent_code = user.parent_code if user.role == "student" else None
    return out


@router.post("/register", response_model=TokenOut, status_code=201)
def register(data: RegisterIn, db: DB):
    ensure_unique(db, data.email, data.phone)
    user = User(
        email=data.email.lower(),
        phone=data.phone,
        password_hash=hash_password(data.password),
        full_name=data.full_name.strip(),
        role=data.role,
        grade=data.grade,
        school=data.school,
    )
    db.add(user)
    db.commit()
    return issue_tokens(user)


@router.post("/login", response_model=TokenOut)
def login(data: LoginIn, db: DB):
    ident = data.login.strip().lower()
    user = db.scalar(select(User).where(or_(User.email == ident, User.phone == ident)))
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sai tài khoản hoặc mật khẩu")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Tài khoản đã bị khoá")
    user.last_login_at = utcnow()
    db.commit()
    return issue_tokens(user)


@router.post("/refresh", response_model=TokenOut)
def refresh(data: RefreshIn, db: DB):
    payload = decode_token(data.refresh_token, "refresh")
    user = db.get(User, int(payload["sub"])) if payload else None
    if not user or not user.is_active or user.token_version != payload.get("ver"):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Phiên đăng nhập không hợp lệ")
    return issue_tokens(user)


@router.post("/logout-all", response_model=Message)
def logout_all(user: CurrentUser, db: DB):
    user.token_version += 1
    db.commit()
    return Message(message="Đã đăng xuất khỏi tất cả thiết bị")


@router.get("/me", response_model=MeOut)
def get_me(user: CurrentUser):
    return me_out(user)


@router.patch("/me", response_model=MeOut)
def update_me(data: UpdateMeIn, user: CurrentUser, db: DB):
    changes = data.model_dump(exclude_unset=True)
    if "phone" in changes:
        ensure_unique(db, phone=changes["phone"], exclude_id=user.id)
    for k, v in changes.items():
        setattr(user, k, v)
    db.commit()
    return me_out(user)


@router.post("/change-password", response_model=TokenOut)
def change_password(data: ChangePasswordIn, user: CurrentUser, db: DB):
    if not verify_password(data.old_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mật khẩu cũ không đúng")
    user.password_hash = hash_password(data.new_password)
    user.token_version += 1  # đăng xuất các thiết bị khác
    db.commit()
    return issue_tokens(user)
