import hmac
import time
import uuid
from datetime import datetime
from pathlib import PurePosixPath

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel
from sqlalchemy import select

from app.core.config import settings
from app.core.deps import DB, CurrentUser
from app.core.database import utcnow
from app.models import LessonAttachment, MediaFile
from app.models.enums import MediaKind, Role
from app.schemas.common import ORM
from app.services.access import can_view_lesson, forbidden, lesson_with_course, not_found
from app.services.storage import LocalStorage, get_storage, sign_local

router = APIRouter(prefix="/media", tags=["Upload ảnh & tài liệu"])

IMAGE_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}
DOCUMENT_TYPES = {
    "application/pdf": ".pdf",
    "application/msword": ".doc",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/vnd.ms-excel": ".xls",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
    "application/vnd.ms-powerpoint": ".ppt",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": ".pptx",
    "application/zip": ".zip",
}


class MediaOut(ORM):
    id: int
    kind: MediaKind
    filename: str
    content_type: str
    size: int
    is_public: bool
    created_at: datetime
    url: str | None = None  # có với file công khai


class PresignIn(BaseModel):
    filename: str
    content_type: str
    is_public: bool = False


class PresignOut(BaseModel):
    media: MediaOut
    upload_url: str
    method: str = "PUT"
    headers: dict


def _kind_and_ext(content_type: str) -> tuple[MediaKind, str]:
    if content_type in IMAGE_TYPES:
        return MediaKind.IMAGE, IMAGE_TYPES[content_type]
    if content_type in DOCUMENT_TYPES:
        return MediaKind.DOCUMENT, DOCUMENT_TYPES[content_type]
    raise HTTPException(415, "Định dạng file không được hỗ trợ (chỉ ảnh, PDF, Word, Excel, PowerPoint, ZIP)")


def _new_key(kind: MediaKind, ext: str, is_public: bool) -> str:
    folder = "public" if is_public else "private"
    return f"{folder}/{kind.value}/{utcnow():%Y/%m}/{uuid.uuid4().hex}{ext}"


def media_out(m: MediaFile) -> MediaOut:
    out = MediaOut.model_validate(m)
    if m.is_public:
        out.url = get_storage().public_url(m.storage_key)
    return out


@router.post("/upload", response_model=MediaOut, status_code=201)
async def upload(user: CurrentUser, db: DB, file: UploadFile = File(...), is_public: bool = Form(False)):
    """Upload ảnh (avatar, ảnh bìa, ảnh câu hỏi, ảnh chụp bài làm) hoặc tài liệu bài giảng."""
    kind, ext = _kind_and_ext(file.content_type or "")
    if is_public and user.role == Role.STUDENT and kind != MediaKind.IMAGE:
        raise forbidden("Học sinh chỉ được upload ảnh công khai")
    data = await file.read(settings.MAX_UPLOAD_MB * 1024 * 1024 + 1)
    if len(data) > settings.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"File vượt quá {settings.MAX_UPLOAD_MB}MB")
    key = _new_key(kind, ext, is_public)
    get_storage().save(key, data, file.content_type)
    media = MediaFile(
        owner_id=user.id, kind=kind, storage_key=key, filename=PurePosixPath(file.filename or "file").name[:255],
        content_type=file.content_type, size=len(data), is_public=is_public,
    )
    db.add(media)
    db.commit()
    return media_out(media)


@router.post("/presign", response_model=PresignOut, status_code=201)
def presign(data: PresignIn, user: CurrentUser, db: DB):
    """Cấp URL để trình duyệt upload thẳng lên R2/S3 (dùng cho file lớn). Chỉ có khi STORAGE_BACKEND=s3."""
    if user.role == Role.STUDENT:
        raise forbidden()
    kind, ext = _kind_and_ext(data.content_type)
    key = _new_key(kind, ext, data.is_public)
    url = get_storage().presigned_put(key, data.content_type)
    if not url:
        raise HTTPException(400, "Kho lưu trữ hiện tại không hỗ trợ presign, hãy dùng /media/upload")
    media = MediaFile(owner_id=user.id, kind=kind, storage_key=key, filename=data.filename[:255],
                      content_type=data.content_type, size=0, is_public=data.is_public)
    db.add(media)
    db.commit()
    return PresignOut(media=media_out(media), upload_url=url, headers={"Content-Type": data.content_type})


def can_read_media(db, user, media: MediaFile) -> bool:
    if media.is_public or media.owner_id == user.id or user.role == Role.ADMIN:
        return True
    if media.kind == MediaKind.IMAGE and user.role in (Role.TEACHER, Role.ASSISTANT):
        return True  # ảnh bài làm của học sinh để chấm
    for att in db.scalars(select(LessonAttachment).where(LessonAttachment.file_id == media.id)):
        lesson, course = lesson_with_course(db, att.lesson_id)
        if can_view_lesson(db, user, lesson, course):
            return True
    if media.kind == MediaKind.DOCUMENT and user.role in (Role.TEACHER, Role.ASSISTANT):
        return True  # file bài nộp của học sinh
    return False


@router.get("/{media_id}", response_model=MediaOut)
def get_media(media_id: int, user: CurrentUser, db: DB):
    media = db.get(MediaFile, media_id)
    if not media:
        raise not_found("File")
    if not can_read_media(db, user, media):
        raise forbidden()
    return media_out(media)


@router.get("/{media_id}/download")
def download(media_id: int, user: CurrentUser, db: DB, redirect: bool = True):
    """Trả link tải có thời hạn (mặc định chuyển hướng luôn)."""
    media = db.get(MediaFile, media_id)
    if not media:
        raise not_found("File")
    if not can_read_media(db, user, media):
        raise forbidden("Bạn cần đăng ký khoá học để tải tài liệu này")
    storage = get_storage()
    url = storage.public_url(media.storage_key) if media.is_public else storage.private_url(media.storage_key, media.filename)
    if redirect:
        return RedirectResponse(url, status_code=302)
    return {"url": url}


@router.delete("/{media_id}", status_code=204)
def delete_media(media_id: int, user: CurrentUser, db: DB):
    media = db.get(MediaFile, media_id)
    if not media:
        raise not_found("File")
    if media.owner_id != user.id and user.role != Role.ADMIN:
        raise forbidden()
    get_storage().delete(media.storage_key)
    db.delete(media)
    db.commit()


@router.get("/local/{key:path}", include_in_schema=False)
def serve_local_private(key: str, expires: int, sig: str):
    storage = get_storage()
    if not isinstance(storage, LocalStorage):
        raise not_found("File")
    if expires < time.time() or not hmac.compare_digest(sig, sign_local(key, expires)):
        raise forbidden("Link tải đã hết hạn")
    path = storage.path(key).resolve()
    if storage.root.resolve() not in path.parents or not path.exists():
        raise not_found("File")
    return FileResponse(path)
