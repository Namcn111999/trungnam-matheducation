"""Đọc văn bản giáo viên dán vào (từ Word / từ AI) thành đề thi và giáo án có cấu trúc.

ĐỀ THI — mỗi câu bắt đầu bằng "Câu N." hoặc "Câu N:"; phương án "A." … ; đáp án đúng đánh dấu "*" trước chữ cái
hoặc dòng "Đáp án: B" (nhiều đáp án: "Đáp án: A, C"); câu điền số dùng "Đáp số: 12"; câu tự luận ghi "(tự luận)".
Có thể đặt dòng cấu hình áp dụng cho các câu sau: "#Lớp: 9", "#Chủ đề: Hệ phương trình", "#Mức: vận dụng".
Mức trong câu: "Câu 3 (VD):" — NB/TH/VD/VDC.

GIÁO ÁN — theo Phụ lục IV công văn 5512: TÊN BÀI DẠY, I. MỤC TIÊU (1. Kiến thức, 2. Năng lực, 3. Phẩm chất),
II. THIẾT BỊ…, III. TIẾN TRÌNH DẠY HỌC với các "Hoạt động N: …" gồm a) Mục tiêu b) Nội dung c) Sản phẩm d) Tổ chức thực hiện.
"""

import re
import unicodedata

from app.models.enums import Difficulty, QuestionType

LEVELS = {
    "nb": Difficulty.EASY, "nhan biet": Difficulty.EASY, "de": Difficulty.EASY,
    "th": Difficulty.MEDIUM, "thong hieu": Difficulty.MEDIUM, "trung binh": Difficulty.MEDIUM,
    "vd": Difficulty.HARD, "van dung": Difficulty.HARD, "kho": Difficulty.HARD,
    "vdc": Difficulty.EXPERT, "van dung cao": Difficulty.EXPERT, "rat kho": Difficulty.EXPERT,
}


def _plain(text: str) -> str:
    text = text.replace("đ", "d").replace("Đ", "D")
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower().strip()


Q_START = re.compile(r"^\s*C[âa]u\s*(\d+)\s*(\(([^)]*)\))?\s*[.:]\s*(.*)$", re.I)
CHOICE = re.compile(r"^\s*(\*?)\s*([A-H])\s*[.)]\s*(.*)$")
ANSWER = re.compile(r"^\s*(Đáp án|Dap an|ĐA)\s*[:：]\s*(.+)$", re.I)
NUMERIC = re.compile(r"^\s*(Đáp số|Dap so|Kết quả)\s*[:：]\s*(.+)$", re.I)
SOLUTION = re.compile(r"^\s*(Lời giải|Loi giai|Hướng dẫn giải|HDG|Giải)\s*[:：.]?\s*(.*)$", re.I)
META = re.compile(r"^\s*#\s*(Lớp|Lop|Chủ đề|Chu de|Mức|Muc)\s*[:：]\s*(.+)$", re.I)


def parse_exam_text(text: str, grade: int = 9, topic: str = "Tổng hợp",
                    difficulty: Difficulty = Difficulty.MEDIUM) -> tuple[list[dict], list[str]]:
    """Trả về (danh sách câu hỏi dạng QuestionIn, danh sách cảnh báo)."""
    questions: list[dict] = []
    warnings: list[str] = []
    cur: dict | None = None
    mode = "content"  # content | choices | solution
    ctx = {"grade": grade, "topic": topic, "difficulty": difficulty}

    def finish():
        nonlocal cur
        if cur is None:
            return
        q = cur
        q["content"] = q["content"].strip()
        q["explanation"] = (q.get("explanation") or "").strip() or None
        label = f"Câu {q.pop('_n')}"
        marks = q.pop("_answer", None)
        if q["type"] == QuestionType.ESSAY:
            q["choices"] = []
        elif q.get("numeric_answer"):
            q["type"], q["choices"] = QuestionType.NUMERIC, []
        elif q["choices"]:
            if marks:
                letters = set(re.findall(r"[A-H]", marks.upper()))
                for i, c in enumerate(q["choices"]):
                    c["is_correct"] = "ABCDEFGH"[i] in letters
            n = sum(c["is_correct"] for c in q["choices"])
            if n == 0:
                warnings.append(f"{label}: chưa có đáp án đúng — đã bỏ qua")
                cur = None
                return
            q["type"] = QuestionType.MULTIPLE_CHOICE if n > 1 else QuestionType.SINGLE_CHOICE
        else:
            q["type"] = QuestionType.ESSAY
            warnings.append(f"{label}: không có phương án/đáp số — chuyển thành tự luận")
        if not q["content"]:
            warnings.append(f"{label}: thiếu nội dung — đã bỏ qua")
        else:
            questions.append(q)
        cur = None

    for raw in text.replace("\r\n", "\n").split("\n"):
        line = raw.rstrip()
        if m := META.match(line):
            key, val = _plain(m.group(1)), m.group(2).strip()
            if key.startswith("lop"):
                digits = re.findall(r"\d+", val)
                if digits:
                    ctx["grade"] = max(1, min(12, int(digits[0])))
            elif key.startswith("chu"):
                ctx["topic"] = val[:150]
            else:
                ctx["difficulty"] = LEVELS.get(_plain(val), ctx["difficulty"])
            continue
        if m := Q_START.match(line):
            finish()
            tag = _plain(m.group(3) or "")
            qtype = QuestionType.ESSAY if "tu luan" in tag else QuestionType.SINGLE_CHOICE
            diff = next((LEVELS[t.strip()] for t in re.split(r"[,;/]", tag) if t.strip() in LEVELS), ctx["difficulty"])
            cur = {"_n": m.group(1), "grade": ctx["grade"], "topic": ctx["topic"], "difficulty": diff, "type": qtype,
                   "content": m.group(4) + "\n", "explanation": "", "choices": [], "numeric_answer": None}
            mode = "content"
            continue
        if cur is None:
            continue
        if m := SOLUTION.match(line):
            mode = "solution"
            cur["explanation"] += m.group(2) + "\n"
            continue
        if m := ANSWER.match(line):
            cur["_answer"] = m.group(2)
            continue
        if m := NUMERIC.match(line):
            cur["numeric_answer"] = m.group(2).strip().rstrip(".")
            continue
        if mode != "solution" and (m := CHOICE.match(line)) and cur["type"] != QuestionType.ESSAY:
            expected = "ABCDEFGH"[len(cur["choices"])] if len(cur["choices"]) < 8 else None
            if m.group(2).upper() == expected:
                cur["choices"].append({"content": m.group(3).strip(), "is_correct": bool(m.group(1))})
                mode = "choices"
                continue
        if mode == "solution":
            cur["explanation"] += line + "\n"
        elif mode == "choices" and cur["choices"] and line.strip():
            cur["choices"][-1]["content"] += "\n" + line.strip()
        else:
            cur["content"] += line + "\n"
    finish()
    if not questions and not warnings:
        warnings.append("Không tìm thấy câu nào. Mỗi câu cần bắt đầu bằng 'Câu 1.' hoặc 'Câu 1:'")
    return questions, warnings


# ----------------------------------------------------------------- giáo án 5512
ROMAN = re.compile(r"^\s*(I{1,3}|IV|V)\s*[.)]\s*(.+)$")
ACTIVITY = re.compile(r"^\s*Ho[ạa]t\s*đ[ộo]ng\s*(\d+)\s*[.:]?\s*(.*)$", re.I)
SUB = re.compile(r"^\s*([a-d])\s*[).]\s*(.*)$", re.I)
OBJ = re.compile(r"^\s*([1-3])\s*[.)]\s*(.*)$")
SUB_KEYS = {"a": "goal", "b": "content", "c": "product", "d": "organization"}


def empty_plan() -> dict:
    return {"objectives": {"knowledge": "", "competence": "", "qualities": ""}, "equipment": "", "activities": []}


def parse_lesson_plan(text: str) -> tuple[dict, dict, list[str]]:
    """Trả về (thông tin chung, sections, cảnh báo)."""
    info = {"title": "", "grade": None, "periods": 1}
    sec = empty_plan()
    warnings: list[str] = []
    part, obj_key, act, sub = None, None, None, None
    for raw in text.replace("\r\n", "\n").split("\n"):
        line = raw.rstrip()
        plain = _plain(line)
        if plain.startswith("ten bai day") or plain.startswith("bai day") or plain.startswith("ten bai"):
            info["title"] = line.split(":", 1)[-1].strip()
            continue
        if re.match(r"^\s*(lop|khoi)\s*[:\d]", plain):
            if d := re.findall(r"\d+", plain):
                info["grade"] = int(d[0])
            if m := re.search(r"so tiet\s*[:]?\s*(\d+)", plain):
                info["periods"] = int(m.group(1))
            continue
        if m := re.search(r"thoi luong\s*[:]?\s*(\d+)\s*tiet|so tiet\s*[:]?\s*(\d+)", plain):
            info["periods"] = int(m.group(1) or m.group(2))
            continue
        if m := ROMAN.match(line):
            head = _plain(m.group(2))
            part = "objectives" if "muc tieu" in head else "equipment" if "thiet bi" in head else \
                "process" if "tien trinh" in head else None
            obj_key, act, sub = None, None, None
            continue
        if part == "objectives":
            if m := OBJ.match(line):
                h = _plain(m.group(2))
                obj_key = "knowledge" if h.startswith("kien thuc") else "competence" if h.startswith("nang luc") else \
                    "qualities" if h.startswith("pham chat") else obj_key
                rest = m.group(2).split(":", 1)[1].strip() if ":" in m.group(2) else ""
                if rest:
                    sec["objectives"][obj_key] += rest + "\n"
                continue
            if obj_key and line.strip():
                sec["objectives"][obj_key] += line.strip() + "\n"
            continue
        if part == "equipment":
            if line.strip():
                sec["equipment"] += line.strip() + "\n"
            continue
        if part == "process":
            if m := ACTIVITY.match(line):
                name = m.group(2).strip(" :.-")
                minutes = re.search(r"(\d+)\s*ph", name)
                act = {"name": re.sub(r"\(.*?\)", "", name).strip() or f"Hoạt động {m.group(1)}",
                       "minutes": int(minutes.group(1)) if minutes else None,
                       "goal": "", "content": "", "product": "", "organization": ""}
                sec["activities"].append(act)
                sub = None
                continue
            if act is not None:
                if (m := SUB.match(line)) and m.group(1).lower() in SUB_KEYS:
                    sub = SUB_KEYS[m.group(1).lower()]
                    rest = m.group(2).split(":", 1)[1].strip() if ":" in m.group(2) else ""
                    if rest:
                        act[sub] += rest + "\n"
                    continue
                if sub and line.strip():
                    act[sub] += line.strip() + "\n"
    for k in sec["objectives"]:
        sec["objectives"][k] = sec["objectives"][k].strip()
        if not sec["objectives"][k]:
            warnings.append(f"Thiếu mục tiêu: {k}")
    sec["equipment"] = sec["equipment"].strip()
    for a in sec["activities"]:
        for k in SUB_KEYS.values():
            a[k] = a[k].strip()
    if not sec["activities"]:
        warnings.append("Chưa có hoạt động nào (dòng bắt đầu bằng 'Hoạt động 1: …')")
    if not info["title"]:
        warnings.append("Thiếu dòng 'TÊN BÀI DẠY: …'")
    return info, sec, warnings


EXAM_FORMAT_GUIDE = """#Lớp: 9
#Chủ đề: Hệ phương trình
Câu 1 (NB). Nội dung câu hỏi, công thức viết trong $...$
A. Phương án A
*B. Phương án đúng đánh dấu sao
C. Phương án C
D. Phương án D
Lời giải: Giải thích ngắn gọn.
Câu 2 (TH): Câu điền đáp số
Đáp số: 12
Câu 3 (tự luận): Câu tự luận
Lời giải: Lời giải mẫu."""

LESSON_PLAN_GUIDE = """TÊN BÀI DẠY: …
Lớp: 7; Số tiết: 2
I. MỤC TIÊU
1. Kiến thức: …
2. Năng lực: …
3. Phẩm chất: …
II. THIẾT BỊ DẠY HỌC VÀ HỌC LIỆU
…
III. TIẾN TRÌNH DẠY HỌC
Hoạt động 1: Mở đầu (10 phút)
a) Mục tiêu: …
b) Nội dung: …
c) Sản phẩm: …
d) Tổ chức thực hiện: …
Hoạt động 2: Hình thành kiến thức (…)
Hoạt động 3: Luyện tập (…)
Hoạt động 4: Vận dụng (…)"""
