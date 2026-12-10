from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.enums import Role
from app.schemas.common import ORM

PHONE_PATTERN = r"^(0|\+84)\d{9,10}$"


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    full_name: str = Field(min_length=2, max_length=150)
    phone: str | None = Field(default=None, pattern=PHONE_PATTERN)
    role: Role = Role.STUDENT  # chỉ cho phép tự đăng ký student hoặc parent
    grade: int | None = Field(default=None, ge=1, le=12)
    school: str | None = None

    @field_validator("role")
    @classmethod
    def only_public_roles(cls, v: Role) -> Role:
        if v not in (Role.STUDENT, Role.PARENT):
            raise ValueError("Chỉ được tự đăng ký tài khoản học sinh hoặc phụ huynh")
        return v


class LoginIn(BaseModel):
    login: str = Field(description="Email hoặc số điện thoại")
    password: str


class RefreshIn(BaseModel):
    refresh_token: str


class TokenOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserPublic(ORM):
    id: int
    full_name: str
    avatar_url: str | None
    role: Role
    bio: str | None = None


class UserOut(ORM):
    id: int
    email: str
    phone: str | None
    full_name: str
    avatar_url: str | None
    bio: str | None
    role: Role
    grade: int | None
    school: str | None
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None


class MeOut(UserOut):
    parent_code: str | None = None  # mã để phụ huynh liên kết (chỉ học sinh)


class UpdateMeIn(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    phone: str | None = Field(default=None, pattern=PHONE_PATTERN)
    avatar_url: str | None = None
    bio: str | None = None
    grade: int | None = Field(default=None, ge=1, le=12)
    school: str | None = None


class ChangePasswordIn(BaseModel):
    old_password: str
    new_password: str = Field(min_length=8, max_length=72)


class AdminCreateUserIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    full_name: str = Field(min_length=2, max_length=150)
    phone: str | None = Field(default=None, pattern=PHONE_PATTERN)
    role: Role
    grade: int | None = Field(default=None, ge=1, le=12)


class AdminUpdateUserIn(BaseModel):
    full_name: str | None = None
    phone: str | None = Field(default=None, pattern=PHONE_PATTERN)
    role: Role | None = None
    is_active: bool | None = None
    grade: int | None = Field(default=None, ge=1, le=12)
    new_password: str | None = Field(default=None, min_length=8, max_length=72)


class LinkChildIn(BaseModel):
    parent_code: str = Field(min_length=4, max_length=12)
