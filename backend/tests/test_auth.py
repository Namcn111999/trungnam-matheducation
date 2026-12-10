from app.models.enums import Role


def test_register_login_refresh_and_profile(client):
    r = client.post("/api/v1/auth/register", json={"email": "Hs@Test.vn", "password": "matkhau123",
                                                    "full_name": "Nguyễn Văn A", "phone": "0912345678", "grade": 9})
    assert r.status_code == 201, r.text
    tokens = r.json()
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"}).json()
    assert me["email"] == "hs@test.vn" and me["role"] == "student" and len(me["parent_code"]) == 8

    # đăng nhập bằng số điện thoại
    r = client.post("/api/v1/auth/login", json={"login": "0912345678", "password": "matkhau123"})
    assert r.status_code == 200
    assert client.post("/api/v1/auth/login", json={"login": "hs@test.vn", "password": "sai"}).status_code == 401

    r = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert r.status_code == 200
    # access token không dùng thay refresh token được
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["access_token"]}).status_code == 401

    # đổi mật khẩu -> token cũ hết hiệu lực
    h = {"Authorization": f"Bearer {tokens['access_token']}"}
    new = client.post("/api/v1/auth/change-password", headers=h, json={"old_password": "matkhau123", "new_password": "moi12345"})
    assert new.status_code == 200
    assert client.get("/api/v1/auth/me", headers=h).status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {new.json()['access_token']}"}).status_code == 200


def test_cannot_self_register_as_teacher(client):
    r = client.post("/api/v1/auth/register", json={"email": "x@test.vn", "password": "matkhau123",
                                                    "full_name": "X Y", "role": "teacher"})
    assert r.status_code == 422


def test_duplicate_email(client):
    body = {"email": "a@test.vn", "password": "matkhau123", "full_name": "A B"}
    assert client.post("/api/v1/auth/register", json=body).status_code == 201
    assert client.post("/api/v1/auth/register", json=body).status_code == 409


def test_admin_user_management_and_role_guard(client, make_user):
    _, admin_h = make_user(Role.ADMIN)
    _, student_h = make_user(Role.STUDENT)
    assert client.get("/api/v1/admin/users", headers=student_h).status_code == 403
    r = client.post("/api/v1/admin/users", headers=admin_h, json={"email": "gv@test.vn", "password": "matkhau123",
                                                                  "full_name": "Giáo viên", "role": "teacher"})
    assert r.status_code == 201
    uid = r.json()["id"]
    assert client.get("/api/v1/admin/users?role=teacher", headers=admin_h).json()["total"] == 1
    assert client.patch(f"/api/v1/admin/users/{uid}", headers=admin_h, json={"is_active": False}).json()["is_active"] is False
    assert client.post("/api/v1/auth/login", json={"login": "gv@test.vn", "password": "matkhau123"}).status_code == 403
