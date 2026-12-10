"""Bunny Stream: tạo video, cấp quyền upload trực tiếp (TUS) và link xem có ký token."""

import hashlib
import time

import httpx
from fastapi import HTTPException

from app.core.config import settings
from app.models.enums import VideoStatus

API_BASE = "https://video.bunnycdn.com"
TUS_ENDPOINT = "https://video.bunnycdn.com/tusupload"

# Trạng thái video object của Bunny: 0 created, 1 uploaded, 2 processing, 3 transcoding, 4 finished, 5 error, 6 upload failed
_STATUS_MAP = {
    0: VideoStatus.UPLOADING,
    1: VideoStatus.PROCESSING,
    2: VideoStatus.PROCESSING,
    3: VideoStatus.PROCESSING,
    4: VideoStatus.READY,
    5: VideoStatus.FAILED,
    6: VideoStatus.FAILED,
}


def _require_config():
    if not (settings.BUNNY_LIBRARY_ID and settings.BUNNY_API_KEY):
        raise HTTPException(503, "Chưa cấu hình Bunny Stream (BUNNY_LIBRARY_ID, BUNNY_API_KEY)")


def _headers() -> dict:
    return {"AccessKey": settings.BUNNY_API_KEY, "Accept": "application/json", "Content-Type": "application/json"}


def create_video(title: str) -> str:
    _require_config()
    r = httpx.post(
        f"{API_BASE}/library/{settings.BUNNY_LIBRARY_ID}/videos", json={"title": title}, headers=_headers(), timeout=30
    )
    if r.status_code >= 400:
        raise HTTPException(502, f"Bunny Stream lỗi khi tạo video: {r.text[:200]}")
    return r.json()["guid"]


def get_video(guid: str) -> dict:
    _require_config()
    r = httpx.get(f"{API_BASE}/library/{settings.BUNNY_LIBRARY_ID}/videos/{guid}", headers=_headers(), timeout=30)
    if r.status_code >= 400:
        raise HTTPException(502, f"Bunny Stream lỗi khi đọc video: {r.text[:200]}")
    return r.json()


def delete_video(guid: str) -> None:
    if not (settings.BUNNY_LIBRARY_ID and settings.BUNNY_API_KEY):
        return
    httpx.delete(f"{API_BASE}/library/{settings.BUNNY_LIBRARY_ID}/videos/{guid}", headers=_headers(), timeout=30)


def map_status(bunny_status: int | None) -> VideoStatus:
    return _STATUS_MAP.get(bunny_status, VideoStatus.PROCESSING)


def tus_signature(library_id: str, api_key: str, expires: int, video_id: str) -> str:
    return hashlib.sha256(f"{library_id}{api_key}{expires}{video_id}".encode()).hexdigest()


def tus_credentials(video_guid: str) -> dict:
    """Thông tin để frontend upload thẳng lên Bunny bằng tus-js-client (không lộ API key)."""
    _require_config()
    expires = int(time.time()) + settings.BUNNY_UPLOAD_TTL_SECONDS
    return {
        "endpoint": TUS_ENDPOINT,
        "headers": {
            "AuthorizationSignature": tus_signature(settings.BUNNY_LIBRARY_ID, settings.BUNNY_API_KEY, expires, video_guid),
            "AuthorizationExpire": expires,
            "VideoId": video_guid,
            "LibraryId": settings.BUNNY_LIBRARY_ID,
        },
    }


def embed_url(video_guid: str) -> dict:
    """Link iframe để phát video. Nếu bật token authentication thì link chỉ dùng được trong thời hạn."""
    base = f"https://iframe.mediadelivery.net/embed/{settings.BUNNY_LIBRARY_ID}/{video_guid}"
    if not settings.BUNNY_TOKEN_SECURITY_KEY:
        return {"embed_url": base, "expires": None}
    expires = int(time.time()) + settings.BUNNY_EMBED_TTL_SECONDS
    token = hashlib.sha256(f"{settings.BUNNY_TOKEN_SECURITY_KEY}{video_guid}{expires}".encode()).hexdigest()
    return {"embed_url": f"{base}?token={token}&expires={expires}", "expires": expires}
