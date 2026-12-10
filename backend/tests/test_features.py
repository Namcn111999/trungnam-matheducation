from datetime import timedelta

import pytest

from app.core.database import utcnow
from app.models import Book, Plan
from app.models.enums import Role
from app.services import arena as A
from app.services.parsers import parse_exam_text, parse_lesson_plan

API = "/api/v1"
KEY = {"Authorization": "Apikey k"}

EXAM_TEXT = """#Lớp: 9
#Chủ đề: Hệ phương trình
Câu 1 (NB). Nghiệm của hệ $x+y=3$, $x-y=1$ là
A. $(1;2)$
*B. $(2;1)$
C. $(3;0)$
D. $(0;3)$
Lời giải: Cộng vế được $2x=4$.
Câu 2 (VD): Tính $\\sqrt{144}$
Đáp số: 12
Câu 3: Chọn số nguyên tố
A. 4
B. 9
C. 7
D. 15
Đáp án: C
Câu 4 (tự luận): Giải hệ $2x+y=5$, $x-y=1$.
Lời giải: $x=2, y=1$."""

PLAN_TEXT = """TÊN BÀI DẠY: Giải hệ hai phương trình bậc nhất hai ẩn
Lớp: 9; Số tiết: 2
I. MỤC TIÊU
1. Kiến thức: Nắm được phương pháp thế, phương pháp cộng đại số.
2. Năng lực: Giải được hệ phương trình.
3. Phẩm chất: Chăm chỉ, cẩn thận.
II. THIẾT BỊ DẠY HỌC VÀ HỌC LIỆU
Máy chiếu, phiếu học tập.
III. TIẾN TRÌNH DẠY HỌC
Hoạt động 1: Mở đầu (10 phút)
a) Mục tiêu: Gợi động cơ.
b) Nội dung: Bài toán gà – chó.
c) Sản phẩm: Hệ phương trình.
d) Tổ chức thực hiện: GV chiếu bài toán, HS thảo luận.
Hoạt động 2: Hình thành kiến thức (40 phút)
a) Mục tiêu: Phương pháp thế."""


@pytest.fixture(autouse=True)
def fast(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "BANK_WEBHOOK_API_KEY", "k")
    monkeypatch.setattr(A, "SECONDS_PER_QUESTION", 1)
    monkeypatch.setattr(A, "PAUSE_SECONDS", 0.05)
    monkeypatch.setattr(A, "BOT_WAIT_SECONDS", 0.2)


def setup_bank(client, admin_h):
    client.put(f"{API}/admin/payment-settings/account", headers=admin_h, json={
        "bank_bin": "970436", "bank_name": "Vietcombank", "account_no": "1234567890", "account_name": "TRUNG NAM"})


def pay(client, out, txn_id):
    r = client.post(f"{API}/payments/bank/webhook", headers=KEY, json={
        "id": txn_id, "transferType": "in", "transferAmount": out["order"]["total"], "content": out["extra"]["memo"],
        "accountNumber": "1234567890", "transactionDate": "2026-12-11 10:00:00"})
    assert r.json()["processed"][0]["status"] == "matched", r.text


def test_parsers():
    qs, warnings = parse_exam_text(EXAM_TEXT)
    assert [q["type"] for q in qs] == ["single_choice", "numeric", "single_choice", "essay"]
    assert qs[0]["choices"][1]["is_correct"] and qs[0]["difficulty"] == "easy" and qs[1]["difficulty"] == "hard"
    assert qs[2]["choices"][2]["is_correct"] and qs[1]["numeric_answer"] == "12" and not warnings
    info, sec, warn = parse_lesson_plan(PLAN_TEXT)
    assert info == {"title": "Giải hệ hai phương trình bậc nhất hai ẩn", "grade": 9, "periods": 2}
    assert sec["objectives"]["competence"].startswith("Giải được") and len(sec["activities"]) == 2
    assert sec["activities"][0]["minutes"] == 10 and sec["activities"][0]["organization"].startswith("GV")


def test_exam_from_text_and_lesson_plan(client, make_user):
    _, th = make_user(Role.TEACHER)
    r = client.post(f"{API}/teacher/exams/from-text", headers=th, json={"text": EXAM_TEXT, "title": "Đề HPT", "publish": True,
                                                                       "is_public": True})
    assert r.status_code == 201 and r.json()["count"] == 4
    r = client.post(f"{API}/teacher/lesson-plans", headers=th, json={"title": "Giải hệ", "grade": 9, "source_text": PLAN_TEXT})
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    assert len(r.json()["sections"]["activities"]) == 2
    d = client.get(f"{API}/teacher/lesson-plans/{pid}/docx", headers=th)
    assert d.status_code == 200 and d.content[:2] == b"PK"
    ai = client.post(f"{API}/teacher/ai/assist", headers=th, json={"kind": "exam", "grade": 7, "topic": "Số hữu tỉ"})
    assert ai.json()["text"] is None and "Câu 1" in ai.json()["prompt"]


def test_pro_plan_unlocks_course_and_solution(client, db, make_user, published_course):
    admin_h = published_course["admin_h"]
    setup_bank(client, admin_h)
    plan = client.post(f"{API}/admin/plans", headers=admin_h, json={
        "code": "pro_month", "name": "Pro tháng", "price": 99000, "duration_days": 30}).json()
    cid = published_course["course"]["id"]
    client.patch(f"{API}/admin/courses/{cid}/pricing", headers=admin_h, json={"included_in_pro": True})
    # sách + lời giải Pro
    teacher_h = published_course["teacher_h"]
    book = client.post(f"{API}/teacher/books", headers=teacher_h, json={
        "grade": 7, "series": "Kết nối tri thức", "title": "Toán 7 tập 1", "slug": "sgk-tap-1"}).json()
    assert book["path"] == "lop-7/ket-noi-tri-thuc/sgk-tap-1"
    client.post(f"{API}/teacher/books/{book['id']}/import", headers=teacher_h, json={"nodes": [
        {"kind": "chapter", "title": "Chương I", "slug": "chuong-1", "children": [
            {"kind": "lesson", "title": "Bài 1", "slug": "bai-1", "children": [
                {"kind": "exercise", "title": "Bài 1.1", "slug": "bai-1-1-trang-9",
                 "solution": {"problem": "Tính $1+1$", "answer": "$2$", "access": "pro"}},
                {"kind": "exercise", "title": "Bài 1.2", "slug": "bai-1-2-trang-9",
                 "solution": {"problem": "Tính $2+2$", "answer": "$4$"}}]}]}]})
    url = f"{API}/solve/7/ket-noi-tri-thuc/sgk-tap-1/chuong-1/bai-1/bai-1-1-trang-9"
    page = client.get(url).json()
    assert page["locked"] == "login" and page["answer"] is None and page["next"]["title"] == "Bài 1.2"
    assert [c["title"] for c in page["breadcrumb"]] == ["Chương I", "Bài 1", "Bài 1.1"]
    student, sh = make_user(Role.STUDENT)
    assert client.get(url, headers=sh).json()["locked"] == "pro"
    assert client.get(f"{API}/lessons/{published_course['lesson_id']}", headers=sh).status_code == 403
    out = client.post(f"{API}/orders/checkout", headers=sh, json={"plan_id": plan["id"]}).json()
    pay(client, out, 900)
    assert client.get(url, headers=sh).json()["answer"] == "$2$"
    assert client.get(f"{API}/lessons/{published_course['lesson_id']}", headers=sh).status_code == 200
    assert client.get(f"{API}/me/membership", headers=sh).json()["is_pro"]
    tree = client.get(f"{API}/books/7/ket-noi-tri-thuc/sgk-tap-1").json()
    assert tree["nodes"][0]["children"][0]["children"][0]["access"] == "pro"
    assert len(client.get(f"{API}/sitemap/solutions").json()) == 4


def test_family_plan_covers_children(client, db, make_user, published_course):
    admin_h = published_course["admin_h"]
    setup_bank(client, admin_h)
    plan = client.post(f"{API}/admin/plans", headers=admin_h, json={
        "code": "family_year", "name": "Gia đình", "price": 999000, "duration_days": 365, "max_students": 3}).json()
    parent, ph = make_user(Role.PARENT)
    kid, kh = make_user(Role.STUDENT)
    code = client.post(f"{API}/students/me/parent-code", headers=kh).json()
    link = client.post(f"{API}/parents/children", headers=ph, json=code if isinstance(code, dict) else {"code": code})
    assert link.status_code in (200, 201), link.text
    out = client.post(f"{API}/orders/checkout", headers=ph, json={"plan_id": plan["id"], "student_ids": [kid.id]})
    assert out.status_code == 201, out.text
    pay(client, out.json(), 901)
    m = client.get(f"{API}/me/membership", headers=kh).json()
    assert m["is_pro"] and m["via_parent"]


def test_document_paid_purchase(client, make_user, published_course):
    admin_h = published_course["admin_h"]
    setup_bank(client, admin_h)
    doc = client.post(f"{API}/teacher/documents", headers=admin_h, json={
        "title": "Đề thi thử vào 10 Hà Nội", "category": "Đề thi", "grade": 9, "access": "paid", "price": 20000}).json()
    assert doc["slug"] == "de-thi-thu-vao-10-ha-noi"
    _, sh = make_user(Role.STUDENT)
    assert not client.get(f"{API}/documents/{doc['slug']}", headers=sh).json()["can_download"]
    out = client.post(f"{API}/orders/checkout", headers=sh, json={"document_ids": [doc["id"]]}).json()
    assert out["order"]["total"] == 20000
    pay(client, out, 902)
    assert client.get(f"{API}/documents/{doc['slug']}", headers=sh).json()["can_download"]


def test_classroom_flow(client, make_user):
    teacher, th = make_user(Role.TEACHER)
    student, sh = make_user(Role.STUDENT)
    c = client.post(f"{API}/teacher/classes", headers=th, json={"name": "9A1", "grade": 9}).json()
    assert client.post(f"{API}/classes/join", headers=sh, json={"code": c["join_code"].lower()}).json()["member_count"] == 1
    exam = client.post(f"{API}/teacher/exams/from-text", headers=th, json={"text": EXAM_TEXT.split("Câu 4")[0],
                                                                         "title": "Kiểm tra 15 phút"}).json()
    a = client.post(f"{API}/teacher/classes/{c['id']}/assignments", headers=th, json={
        "title": "Kiểm tra 15'", "kind": "exam", "exam_id": exam["exam_id"],
        "due_at": (utcnow() + timedelta(days=1)).isoformat()}).json()
    up = client.post(f"{API}/teacher/classes/{c['id']}/assignments", headers=th, json={
        "title": "Bài về nhà trang 9", "kind": "upload"}).json()
    mine = client.get(f"{API}/assignments", headers=sh).json()
    assert {x["my_status"] for x in mine} == {"todo"}
    att = client.post(f"{API}/exams/{exam['exam_id']}/start", headers=sh)
    assert att.status_code == 200, att.text
    att_id = att.json()["id"]
    client.post(f"{API}/attempts/{att_id}/submit", headers=sh)
    s = client.post(f"{API}/assignments/{a['id']}/submit", headers=sh, json={"attempt_id": att_id}).json()
    assert s["status"] == "graded" and s["score"] == 0
    client.post(f"{API}/assignments/{up['id']}/submit", headers=sh, json={"text": "x = 2"})
    pending = client.get(f"{API}/teacher/submissions/pending", headers=th).json()
    assert len(pending) == 1
    g = client.post(f"{API}/teacher/submissions/{pending[0]['id']}/grade", headers=th, json={"score": 9, "feedback": "Tốt"})
    assert g.json()["score"] == 9
    # hỏi đáp
    t = client.post(f"{API}/qa", headers=sh, json={"title": "Giải giúp em bài này", "content": "Tìm x biết 2x=4",
                                                    "classroom_id": c["id"]}).json()
    client.post(f"{API}/qa/{t['id']}/replies", headers=th, json={"content": "x = 2"})
    assert client.get(f"{API}/qa/{t['id']}", headers=sh).json()["status"] == "answered"


def test_arena_bot_match(client, make_user):
    teacher, th = make_user(Role.TEACHER)
    client.post(f"{API}/teacher/exams/from-text", headers=th, json={"text": EXAM_TEXT, "title": "Ngân hàng"})
    student, sh = make_user(Role.STUDENT, grade=9)
    token = sh["Authorization"].split()[1]
    with client.websocket_connect(f"{API}/ws/arena?token={token}") as ws:
        ws.send_json({"type": "find", "grade": 9})
        assert ws.receive_json()["type"] == "searching"
        found = ws.receive_json()
        assert found["type"] == "match_found" and found["players"][1]["bot"]
        while True:
            msg = ws.receive_json()
            if msg["type"] == "question":
                q = msg["question"]
                ans = q["choices"][0]["id"] if q["choices"] else "12"
                ws.send_json({"type": "answer", "index": msg["index"], "answer": ans})
            if msg["type"] == "finished":
                break
    me = client.get(f"{API}/arena/me", headers=sh).json()
    assert me["wins"] + me["losses"] + me["draws"] == 1 and len(me["recent"]) == 1
    assert client.get(f"{API}/arena/leaderboard").json()[0]["user_id"] == student.id


def test_live_room(client, make_user):
    teacher, th = make_user(Role.TEACHER)
    client.post(f"{API}/teacher/exams/from-text", headers=th, json={"text": EXAM_TEXT, "title": "Ngân hàng"})
    room = client.post(f"{API}/teacher/live-rooms", headers=th, json={"title": "Thi nhanh 9A", "grade": 9, "count": 2,
                                                                       "seconds_per_question": 5}).json()
    _, sh = make_user(Role.STUDENT)
    ttok, stok = th["Authorization"].split()[1], sh["Authorization"].split()[1]
    with client.websocket_connect(f"{API}/ws/live/{room['pin']}?token={ttok}") as host, \
            client.websocket_connect(f"{API}/ws/live/{room['pin']}?token={stok}") as player:
        assert host.receive_json()["type"] == "host"
        assert player.receive_json()["type"] == "joined"
        host.send_json({"type": "start"})
        for _ in range(room["questions"]):
            msg = player.receive_json()
            while msg["type"] != "question":
                msg = player.receive_json()
            q = msg["question"]
            player.send_json({"type": "answer", "index": msg["index"],
                              "answer": q["choices"][0]["id"] if q["choices"] else "12"})
            while (m := player.receive_json())["type"] != "reveal":
                pass
            host.send_json({"type": "next"})
        while (m := player.receive_json())["type"] != "finished":
            pass
        assert m["board"][0]["name"]
