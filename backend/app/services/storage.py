"""Lưu trữ file: ổ đĩa cục bộ (phát triển) hoặc S3-compatible như Cloudflare R2 (chạy thật)."""

import hashlib
import hmac
import time
from pathlib import Path

from app.core.config import settings


class LocalStorage:
    def __init__(self, root: str):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def save(self, key: str, data: bytes, content_type: str) -> None:
        path = self.root / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def delete(self, key: str) -> None:
        (self.root / key).unlink(missing_ok=True)

    def path(self, key: str) -> Path:
        return self.root / key

    def public_url(self, key: str) -> str:
        return f"{settings.PUBLIC_API_URL}/static/{key}"

    def private_url(self, key: str, filename: str, ttl: int = 600) -> str:
        expires = int(time.time()) + ttl
        sig = sign_local(key, expires)
        return f"{settings.PUBLIC_API_URL}/api/v1/media/local/{key}?expires={expires}&sig={sig}"

    def presigned_put(self, key: str, content_type: str, ttl: int = 900) -> str | None:
        return None  # không hỗ trợ, dùng API upload trực tiếp


def sign_local(key: str, expires: int) -> str:
    return hmac.new(settings.SECRET_KEY.encode(), f"{key}:{expires}".encode(), hashlib.sha256).hexdigest()


class S3Storage:
    def __init__(self):
        import boto3

        self.bucket = settings.S3_BUCKET
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.S3_ENDPOINT_URL,
            aws_access_key_id=settings.S3_ACCESS_KEY,
            aws_secret_access_key=settings.S3_SECRET_KEY,
            region_name=settings.S3_REGION,
        )

    def save(self, key: str, data: bytes, content_type: str) -> None:
        self.client.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType=content_type)

    def delete(self, key: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=key)

    def public_url(self, key: str) -> str:
        base = (settings.S3_PUBLIC_BASE_URL or "").rstrip("/")
        return f"{base}/{key}"

    def private_url(self, key: str, filename: str, ttl: int = 600) -> str:
        return self.client.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": self.bucket,
                "Key": key,
                "ResponseContentDisposition": f'attachment; filename="{filename}"',
            },
            ExpiresIn=ttl,
        )

    def presigned_put(self, key: str, content_type: str, ttl: int = 900) -> str:
        return self.client.generate_presigned_url(
            "put_object", Params={"Bucket": self.bucket, "Key": key, "ContentType": content_type}, ExpiresIn=ttl
        )


_storage = None


def get_storage():
    global _storage
    if _storage is None:
        _storage = S3Storage() if settings.STORAGE_BACKEND == "s3" else LocalStorage(settings.LOCAL_STORAGE_DIR)
    return _storage
