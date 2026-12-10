from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, select

from app.core.deps import DB, CurrentUser, ParentUser
from app.core.security import random_code
from app.models import ParentLink, User
from app.models.enums import Role
from app.schemas.common import Message
from app.schemas.user import LinkChildIn, UserPublic
from app.services.access import forbidden, not_found
from app.services.notify import notify

router = APIRouter(tags=["Phụ huynh"])


class ChildOut(UserPublic):
    grade: int | None = None
    school: str | None = None


@router.get("/parents/children", response_model=list[ChildOut])
def my_children(parent: ParentUser, db: DB):
    return db.scalars(
        select(User).join(ParentLink, ParentLink.student_id == User.id).where(ParentLink.parent_id == parent.id)
    ).all()


@router.post("/parents/children", response_model=ChildOut, status_code=201)
def link_child(data: LinkChildIn, parent: ParentUser, db: DB):
    """Phụ huynh nhập mã liên kết hiển thị trong trang cá nhân của con."""
    student = db.scalar(select(User).where(User.parent_code == data.parent_code.strip().upper()))
    if not student or student.role != Role.STUDENT:
        raise not_found("Mã học sinh")
    exists = db.scalar(select(ParentLink).where(ParentLink.parent_id == parent.id, ParentLink.student_id == student.id))
    if exists:
        raise HTTPException(409, "Đã liên kết với học sinh này")
    db.add(ParentLink(parent_id=parent.id, student_id=student.id))
    notify(db, student.id, "parent_linked", "Phụ huynh đã liên kết tài khoản",
           f"{parent.full_name} có thể theo dõi tiến độ học của bạn.")
    db.commit()
    return student


@router.delete("/parents/children/{student_id}", response_model=Message)
def unlink_child(student_id: int, parent: ParentUser, db: DB):
    db.execute(delete(ParentLink).where(ParentLink.parent_id == parent.id, ParentLink.student_id == student_id))
    db.commit()
    return Message(message="Đã huỷ liên kết")


@router.get("/students/me/parents", response_model=list[UserPublic])
def my_parents(user: CurrentUser, db: DB):
    return db.scalars(
        select(User).join(ParentLink, ParentLink.parent_id == User.id).where(ParentLink.student_id == user.id)
    ).all()


@router.post("/students/me/parent-code", response_model=dict)
def regenerate_parent_code(user: CurrentUser, db: DB):
    """Đổi mã liên kết (mã cũ hết hiệu lực, các liên kết hiện có vẫn giữ)."""
    if user.role != Role.STUDENT:
        raise forbidden()
    user.parent_code = random_code(8)
    db.commit()
    return {"parent_code": user.parent_code}


@router.delete("/students/me/parents/{parent_id}", response_model=Message)
def remove_parent(parent_id: int, user: CurrentUser, db: DB):
    db.execute(delete(ParentLink).where(ParentLink.parent_id == parent_id, ParentLink.student_id == user.id))
    db.commit()
    return Message(message="Đã huỷ liên kết")
