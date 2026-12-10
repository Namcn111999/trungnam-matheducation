import os
import tempfile

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("LOCAL_STORAGE_DIR", tempfile.mkdtemp())

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.database import Base, get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models import User
from app.models.enums import Role

# Mặc định test bằng SQLite trong RAM; đặt TEST_DATABASE_URL để test trên PostgreSQL thật
TEST_DB = os.environ.get("TEST_DATABASE_URL")
engine = create_engine(TEST_DB) if TEST_DB else \
    create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

# khoá giả cho cổng thanh toán để test chữ ký
settings.PAYOS_CLIENT_ID, settings.PAYOS_API_KEY, settings.PAYOS_CHECKSUM_KEY = "cid", "akey", "payos-checksum"
settings.VNPAY_TMN_CODE, settings.VNPAY_HASH_SECRET = "TMN01", "VNPAYSECRET"
settings.MOMO_PARTNER_CODE, settings.MOMO_ACCESS_KEY, settings.MOMO_SECRET_KEY = "MOMO", "mkey", "msecret"
settings.ENABLE_MOCK_PAYMENT = True


@pytest.fixture()
def db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    session = TestingSession()
    yield session
    session.close()


@pytest.fixture()
def client(db):
    def override():
        s = TestingSession()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def make_user(db):
    counter = {"n": 0}

    def _make(role: Role = Role.STUDENT, **kw):
        counter["n"] += 1
        user = User(email=kw.pop("email", f"{role.value}{counter['n']}@test.vn"), password_hash=hash_password("matkhau123"),
                    full_name=kw.pop("full_name", f"{role.value.title()} {counter['n']}"), role=role, **kw)
        db.add(user)
        db.commit()
        headers = {"Authorization": f"Bearer {create_access_token(user.id, user.token_version)}"}
        return user, headers

    return _make


@pytest.fixture()
def published_course(client, make_user):
    """Khoá học đã duyệt: 1 chương, 1 bài học thử + 1 bài thường, giá 500k (sale 399k)."""
    _, admin_h = make_user(Role.ADMIN)
    teacher, teacher_h = make_user(Role.TEACHER)
    r = client.post("/api/v1/teacher/courses", headers=teacher_h, json={
        "title": "Ôn thi vào lớp 10 - Hệ phương trình", "grade": 9, "topic": "Ôn thi vào 10",
        "price": 500000, "sale_price": 399000})
    assert r.status_code == 201, r.text
    course = r.json()
    ch = client.post(f"/api/v1/teacher/courses/{course['id']}/chapters", headers=teacher_h, json={"title": "Chương 1"}).json()
    preview = client.post(f"/api/v1/teacher/chapters/{ch['id']}/lessons", headers=teacher_h,
                          json={"title": "Giới thiệu", "kind": "text", "content": "$x+y=5$", "is_preview": True}).json()
    lesson = client.post(f"/api/v1/teacher/chapters/{ch['id']}/lessons", headers=teacher_h,
                         json={"title": "Phương pháp thế", "kind": "text", "content": "Bài giảng"}).json()
    assert client.post(f"/api/v1/teacher/courses/{course['id']}/submit", headers=teacher_h).json()["status"] == "pending_review"
    assert client.post(f"/api/v1/admin/courses/{course['id']}/approve", headers=admin_h).json()["status"] == "published"
    return {"course": course, "teacher": teacher, "teacher_h": teacher_h, "admin_h": admin_h,
            "preview_id": preview["id"], "lesson_id": lesson["id"]}
