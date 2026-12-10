from app.models.enums import Role
from app.services.grading import parse_number

API = "/api/v1"


def _bank(client, h):
    q1 = client.post(f"{API}/questions", headers=h, json={
        "grade": 9, "topic": "Hệ phương trình", "difficulty": "easy", "type": "single_choice",
        "content": "Nghiệm của $x+y=3, x-y=1$ là?", "explanation": "Cộng vế: $2x=4$",
        "choices": [{"content": "(2;1)", "is_correct": True}, {"content": "(1;2)"}]}).json()
    q2 = client.post(f"{API}/questions", headers=h, json={
        "grade": 9, "topic": "Hệ phương trình", "difficulty": "medium", "type": "numeric",
        "content": "Tính $x$ biết $2x=5$", "numeric_answer": "2,5"}).json()
    q3 = client.post(f"{API}/questions", headers=h, json={
        "grade": 9, "topic": "Hệ phương trình", "difficulty": "hard", "type": "multiple_choice",
        "content": "Chọn các số chẵn", "choices": [{"content": "2", "is_correct": True}, {"content": "4", "is_correct": True},
                                                   {"content": "5"}]}).json()
    q4 = client.post(f"{API}/questions", headers=h, json={
        "grade": 9, "topic": "Hình học", "difficulty": "hard", "type": "essay", "content": "Chứng minh tứ giác nội tiếp"}).json()
    return q1, q2, q3, q4


def test_parse_number():
    assert parse_number("2,5") == 2.5 and parse_number("-3/4") == -0.75 and parse_number(" 1 000 ") == 1000
    assert parse_number("abc") is None and parse_number("1/0") is None


def test_question_validation(client, make_user):
    _, h = make_user(Role.TEACHER)
    r = client.post(f"{API}/questions", headers=h, json={"grade": 9, "topic": "x", "type": "single_choice", "content": "?",
                                                          "choices": [{"content": "a", "is_correct": True}, {"content": "b", "is_correct": True}]})
    assert r.status_code == 422
    _, sh = make_user(Role.STUDENT)
    assert client.get(f"{API}/questions", headers=sh).status_code == 403


def test_auto_graded_exam_flow(client, make_user):
    _, th = make_user(Role.TEACHER)
    q1, q2, q3, _ = _bank(client, th)
    exam = client.post(f"{API}/teacher/exams", headers=th, json={
        "title": "Kiểm tra 15 phút", "grade": 9, "mode": "exam", "duration_minutes": 15, "max_attempts": 1,
        "is_public": True, "items": [{"question_id": q1["id"], "points": 4}, {"question_id": q2["id"], "points": 3},
                                     {"question_id": q3["id"], "points": 3}]}).json()
    _, sh = make_user(Role.STUDENT)
    # chưa xuất bản -> học sinh không thấy
    assert client.post(f"{API}/exams/{exam['id']}/start", headers=sh).status_code == 403
    client.patch(f"{API}/teacher/exams/{exam['id']}", headers=th, json={"is_published": True})

    att = client.post(f"{API}/exams/{exam['id']}/start", headers=sh).json()
    assert att["deadline_at"] and att["max_score"] == 10
    first = att["questions"][0]
    assert "is_correct" not in first["question"]["choices"][0]  # không lộ đáp án
    assert first["correct_choice_ids"] is None
    # tiếp tục lượt đang dở thay vì tạo lượt mới
    assert client.post(f"{API}/exams/{exam['id']}/start", headers=sh).json()["id"] == att["id"]

    correct_q1 = [c["id"] for c in q1["choices"] if c["is_correct"]]
    q3_choices = q3["choices"]
    answers = [{"question_id": q1["id"], "selected_choice_ids": correct_q1},
               {"question_id": q2["id"], "text_answer": "2.5"},
               {"question_id": q3["id"], "selected_choice_ids": [q3_choices[0]["id"]]}]  # thiếu 1 đáp án -> sai
    assert client.put(f"{API}/attempts/{att['id']}/answers", headers=sh, json={"answers": answers}).status_code == 200
    bad = [{"question_id": q1["id"], "selected_choice_ids": [c["id"] for c in q1["choices"]]}]
    assert client.put(f"{API}/attempts/{att['id']}/answers", headers=sh, json={"answers": bad}).status_code == 400

    res = client.post(f"{API}/attempts/{att['id']}/submit", headers=sh).json()
    assert res["status"] == "graded" and res["score"] == 7 and res["score_10"] == 7.0
    assert res["questions"][0]["explanation"] is not None or res["questions"][1]["explanation"] is not None
    # hết lượt
    info = client.get(f"{API}/exams/{exam['id']}", headers=sh).json()
    assert info["can_start"] is False and info["best_score_10"] == 7.0
    # không lưu được sau khi nộp
    assert client.put(f"{API}/attempts/{att['id']}/answers", headers=sh, json={"answers": answers}).status_code == 409
    results = client.get(f"{API}/teacher/exams/{exam['id']}/attempts", headers=th).json()
    assert results[0]["attempt"]["score_10"] == 7.0


def test_essay_needs_manual_grading(client, make_user):
    teacher, th = make_user(Role.TEACHER)
    q1, _, _, q4 = _bank(client, th)
    exam = client.post(f"{API}/teacher/exams", headers=th, json={
        "title": "Tự luận", "is_public": True, "items": [{"question_id": q1["id"], "points": 2},
                                                         {"question_id": q4["id"], "points": 8}]}).json()
    client.patch(f"{API}/teacher/exams/{exam['id']}", headers=th, json={"is_published": True})
    _, sh = make_user(Role.STUDENT)
    att = client.post(f"{API}/exams/{exam['id']}/start", headers=sh).json()
    img = client.post(f"{API}/media/upload", headers=sh, files={"file": ("bai.png", b"\x89PNG fake", "image/png")}).json()
    client.put(f"{API}/attempts/{att['id']}/answers", headers=sh, json={"answers": [
        {"question_id": q4["id"], "text_answer": "Xét tứ giác...", "image_file_ids": [img["id"]]}]})
    res = client.post(f"{API}/attempts/{att['id']}/submit", headers=sh).json()
    assert res["status"] == "submitted"

    pending = client.get(f"{API}/teacher/grading/pending", headers=th).json()
    assert len(pending) == 1 and pending[0]["pending_questions"] == 1
    # giáo viên xem được ảnh bài làm
    assert client.get(f"{API}/media/{img['id']}", headers=th).status_code == 200
    assert client.post(f"{API}/teacher/attempts/{att['id']}/grade", headers=th,
                       json={"items": [{"question_id": q4["id"], "score": 9}]}).status_code == 400  # vượt điểm tối đa
    graded = client.post(f"{API}/teacher/attempts/{att['id']}/grade", headers=th,
                         json={"items": [{"question_id": q4["id"], "score": 6.5, "feedback": "Thiếu kết luận"}]}).json()
    assert graded["status"] == "graded" and graded["score"] == 6.5 and graded["score_10"] == 6.5
    notes = client.get(f"{API}/notifications", headers=sh).json()["items"]
    assert notes[0]["type"] == "attempt_graded"


def test_generate_and_quick_practice(client, make_user):
    _, th = make_user(Role.TEACHER)
    _bank(client, th)
    r = client.post(f"{API}/teacher/exams/generate", headers=th, json={
        "title": "Đề ngẫu nhiên", "grade": 9, "rules": [{"topic": "Hệ phương trình", "count": 2, "points": 5}]})
    assert r.status_code == 201 and r.json()["question_count"] == 2 and r.json()["total_points"] == 10
    too_many = client.post(f"{API}/teacher/exams/generate", headers=th, json={
        "title": "x", "grade": 9, "rules": [{"topic": "Hình học", "count": 5}]})
    assert too_many.status_code == 400

    _, sh = make_user(Role.STUDENT)
    topics = client.get(f"{API}/questions/topics?grade=9", headers=sh).json()
    assert {"grade": 9, "topic": "Hình học", "count": 1} in topics
    att = client.post(f"{API}/practice/quick", headers=sh, json={"grade": 9, "count": 10}).json()
    assert len(att["questions"]) == 3  # không lấy câu tự luận
    res = client.post(f"{API}/attempts/{att['id']}/submit", headers=sh).json()
    assert res["status"] == "graded" and res["score"] == 0
    # học sinh khác không xem được bài làm này
    _, other = make_user(Role.STUDENT)
    assert client.get(f"{API}/attempts/{att['id']}", headers=other).status_code == 403


def test_course_exam_requires_enrollment(client, make_user, published_course):
    c = published_course
    q1, *_ = _bank(client, c["teacher_h"])
    exam = client.post(f"{API}/teacher/exams", headers=c["teacher_h"], json={
        "title": "Đề cuối khoá", "course_id": c["course"]["id"], "items": [{"question_id": q1["id"]}]}).json()
    client.patch(f"{API}/teacher/exams/{exam['id']}", headers=c["teacher_h"], json={"is_published": True})
    _, sh = make_user(Role.STUDENT)
    assert client.post(f"{API}/exams/{exam['id']}/start", headers=sh).status_code == 403
    r = client.post(f"{API}/orders/checkout", headers=sh, json={"course_ids": [c["course"]["id"]], "provider": "mock"}).json()
    client.get(f"{API}{r['checkout_url'].split('/api/v1')[1]}?redirect=false")
    assert client.post(f"{API}/exams/{exam['id']}/start", headers=sh).status_code == 200
    assert client.get(f"{API}/exams", headers=sh).json()["total"] == 1
