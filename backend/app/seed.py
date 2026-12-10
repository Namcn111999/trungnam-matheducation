"""Nạp dữ liệu thật để chạy ngay: python -m app.seed

- Gói Pro / gia đình (giá đề xuất, admin sửa trong trang Giá & gói)
- Mục lục SGK Toán 6–9 (Kết nối tri thức, tập 1) + tóm tắt lý thuyết + bài luyện tập có lời giải
- Ngân hàng ~600 câu hỏi lớp 1–12 sinh tự động, đáp án được tính bằng máy (luôn đúng)
- Khoá học, đề thi công khai, tài liệu (.docx thật), lớp học mẫu, hỏi đáp mẫu
Chạy lại an toàn: phần nào đã có sẽ bỏ qua.
"""

import io
import math
import random
from datetime import timedelta
from fractions import Fraction

from sqlalchemy import select

from app.core.config import settings
from app.core.database import SessionLocal, utcnow
from app.core.security import hash_password, random_code
from app.models import (
    Assignment, Book, ClassMember, Classroom, Course, Chapter, Document, Exam, ExamQuestion, Lesson, MediaFile,
    ParentLink, Plan, QaReply, QaThread, Question, QuestionChoice, User,
)
from app.models.enums import (
    AccessLevel, AssignmentKind, CourseStatus, Difficulty, ExamMode, LessonKind, MediaKind, QaStatus, QuestionType, Role,
)
from app.seed_content import BOOKS, COURSES, DOCUMENTS
from app.services.courses import slugify, unique_slug
from app.services.storage import get_storage

rng = random.Random(2026)
E, M, H, X = Difficulty.EASY, Difficulty.MEDIUM, Difficulty.HARD, Difficulty.EXPERT


def frac(f: Fraction) -> str:
    if f.denominator == 1:
        return str(f.numerator)
    sign = "-" if f < 0 else ""
    return f"{sign}\\dfrac{{{abs(f.numerator)}}}{{{f.denominator}}}"


def mcq(topic, diff, content, answer, wrongs, explanation, fmt=str):
    """Trả về dict câu hỏi 4 phương án; loại trùng phương án."""
    opts, seen = [answer], {fmt(answer)}
    for w in wrongs:
        if fmt(w) not in seen and len(opts) < 4:
            opts.append(w)
            seen.add(fmt(w))
    k = 1
    while len(opts) < 4:  # bù phương án nếu trùng
        cand = answer + k if not isinstance(answer, str) else f"{answer}{k}"
        if fmt(cand) not in seen:
            opts.append(cand)
            seen.add(fmt(cand))
        k += 1
    rng.shuffle(opts)
    return {"topic": topic, "difficulty": diff, "type": QuestionType.SINGLE_CHOICE, "content": content,
            "explanation": explanation,
            "choices": [{"content": f"${fmt(o)}$", "is_correct": fmt(o) == fmt(answer)} for o in opts]}


def num(topic, diff, content, answer, explanation):
    return {"topic": topic, "difficulty": diff, "type": QuestionType.NUMERIC, "content": content,
            "numeric_answer": str(answer), "explanation": explanation, "choices": []}


# ----------------------------------------------------------------- sinh câu hỏi theo lớp
def gen_grade(g: int) -> list[dict]:
    out = []
    for _ in range(50):
        r = rng.random
        if g == 1:
            a, b = rng.randint(1, 9), rng.randint(1, 9)
            if r() < .5 or a + b > 10:
                a, b = max(a, b), min(a, b)
                out.append(mcq("Phép trừ trong phạm vi 10", E, f"Tính: ${a}-{b}=?$", a - b, [a - b + 1, a - b - 1, a + b], f"${a}-{b}={a-b}$."))
            else:
                out.append(mcq("Phép cộng trong phạm vi 10", E, f"Tính: ${a}+{b}=?$", a + b, [a + b + 1, a + b - 1, abs(a - b)], f"${a}+{b}={a+b}$."))
        elif g == 2:
            a, b = rng.randint(15, 89), rng.randint(5, 9)
            if r() < .5:
                out.append(mcq("Cộng có nhớ trong phạm vi 100", E, f"Tính: ${a}+{b}$", a + b, [a + b - 10, a + b + 10, a + b + 1], f"${a}+{b}={a+b}$."))
            else:
                out.append(mcq("Trừ có nhớ trong phạm vi 100", M, f"Tính: ${a}-{b}$", a - b, [a - b + 10, a - b - 1, a + b], f"${a}-{b}={a-b}$."))
        elif g == 3:
            a, b = rng.randint(2, 9), rng.randint(2, 9)
            if r() < .5:
                out.append(mcq("Bảng nhân", E, f"Tính: ${a}\\times{b}$", a * b, [a * b + a, a * b - b, a + b], f"${a}\\times{b}={a*b}$."))
            else:
                out.append(mcq("Bảng chia", M, f"Tính: ${a*b}:{a}$", b, [b + 1, b - 1, a], f"${a*b}:{a}={b}$ vì ${a}\\times{b}={a*b}$."))
        elif g == 4:
            a, b = rng.randint(120, 980), rng.randint(12, 49)
            k = rng.choice([1, 2, 3])
            if k == 1:
                out.append(mcq("Nhân với số có hai chữ số", M, f"Tính: ${a}\\times{b}$", a * b, [a * b + a, a * b - 10 * a, a * (b + 10)], f"${a}\\times{b}={a*b}$."))
            elif k == 2:
                p, q = rng.randint(2, 9), rng.randint(2, 9)
                out.append(mcq("Biểu thức có chứa chữ", M, f"Tính giá trị của $a\\times 4 + b$ với $a={p}$, $b={q}$.", p * 4 + q, [p * 4, (p + q) * 4, p + 4 + q], f"${p}\\times4+{q}={p*4+q}$."))
            else:
                s, d = rng.randint(30, 90), rng.randint(2, 20) * 2
                big = (s + d) // 2 if (s + d) % 2 == 0 else None
                if big is None:
                    s += 1
                    big = (s + d) // 2
                out.append(mcq("Tìm hai số biết tổng và hiệu", H, f"Tổng hai số là ${s}$, hiệu là ${d}$. Số lớn là:", big, [big - d, s - d, big + 1], f"Số lớn $=({s}+{d}):2={big}$."))
        elif g == 5:
            k = rng.choice([1, 2, 3])
            if k == 1:
                a, b = round(rng.uniform(1, 50), 1), round(rng.uniform(1, 20), 2)
                ans = round(a + b, 2)
                out.append(mcq("Cộng số thập phân", E, f"Tính: ${a}+{b}$".replace(".", "{,}"), ans, [round(ans + 1, 2), round(ans - .1, 2), round(a * b, 2)], f"Kết quả ${ans}$".replace(".", "{,}"), fmt=lambda v: str(v).replace(".", "{,}")))
            elif k == 2:
                p, s = rng.choice([10, 20, 25, 40, 50]), rng.randint(2, 30) * 10
                ans = s * p // 100
                out.append(mcq("Tỉ số phần trăm", M, f"Tìm ${p}\\%$ của ${s}$.", ans, [ans * 2, ans + 10, s - ans], f"${s}\\times{p}:100={ans}$."))
            else:
                v, t = rng.choice([36, 40, 45, 50, 60]), rng.choice([2, 3, 4])
                out.append(mcq("Chuyển động đều", M, f"Một ô tô đi với vận tốc ${v}$ km/giờ trong ${t}$ giờ. Quãng đường ô tô đi được là bao nhiêu km?", v * t, [v + t, v * (t + 1), v * t // 2], f"$s=v\\times t={v}\\times{t}={v*t}$ (km)."))
        elif g == 6:
            k = rng.choice([1, 2, 3, 4])
            if k == 1:
                a, b = rng.choice([(12, 18), (24, 36), (30, 45), (16, 40), (28, 42), (54, 72)])
                gcd = math.gcd(a, b)
                out.append(mcq("Ước chung lớn nhất", M, f"$\\text{{ƯCLN}}({a},{b})$ bằng:", gcd, [gcd // 2 if gcd > 2 else gcd + 2, a * b // gcd, gcd * 2], f"Phân tích ra thừa số nguyên tố, ƯCLN$({a},{b})={gcd}$."))
            elif k == 2:
                a, b = rng.choice([(4, 6), (6, 8), (9, 12), (10, 15), (12, 18), (8, 12)])
                l = a * b // math.gcd(a, b)
                out.append(mcq("Bội chung nhỏ nhất", M, f"$\\text{{BCNN}}({a},{b})$ bằng:", l, [a * b, math.gcd(a, b), l * 2], f"BCNN$({a},{b})={l}$."))
            elif k == 3:
                a, n = rng.randint(2, 5), rng.randint(2, 4)
                b = rng.randint(2, 9)
                ans = a ** n * b - b
                out.append(mcq("Thứ tự thực hiện phép tính", M, f"Tính: ${a}^{n}\\cdot{b}-{b}$", ans, [(a * n) * b - b, a ** n * (b - b) + 1, a ** n * b], f"${a}^{n}={a**n}$; ${a**n}\\cdot{b}-{b}={ans}$."))
            else:
                a, b = rng.randint(-20, 20), rng.randint(-20, 20)
                out.append(num("Phép cộng số nguyên", E, f"Tính: $({a})+({b})$", a + b, f"$({a})+({b})={a+b}$."))
        elif g == 7:
            k = rng.choice([1, 2, 3])
            if k == 1:
                p, q = Fraction(rng.randint(-9, 9), rng.choice([2, 3, 4, 6])), Fraction(rng.randint(1, 9), rng.choice([3, 4, 6, 12]))
                ans = p + q
                out.append(mcq("Cộng số hữu tỉ", M, f"Tính: ${frac(p)}+{frac(q)}$", ans, [p - q, p * q, ans + 1], f"Quy đồng mẫu: kết quả ${frac(ans)}$.", fmt=frac))
            elif k == 2:
                x = rng.choice([4, 9, 16, 25, 36, 49, 64, 81, 100, 121, 144])
                out.append(mcq("Căn bậc hai số học", E, f"$\\sqrt{{{x}}}$ bằng:", int(math.isqrt(x)), [x // 2, -int(math.isqrt(x)), int(math.isqrt(x)) + 1], f"${int(math.isqrt(x))}^2={x}$."))
            else:
                a, b = rng.randint(30, 80), rng.randint(30, 80)
                out.append(num("Tổng ba góc trong tam giác", M, f"Tam giác $ABC$ có $\\widehat A={a}^\\circ$, $\\widehat B={b}^\\circ$. Tính số đo $\\widehat C$ (độ).", 180 - a - b, f"$\\widehat C=180^\\circ-{a}^\\circ-{b}^\\circ={180-a-b}^\\circ$."))
        elif g == 8:
            k = rng.choice([1, 2, 3])
            a = rng.randint(2, 9)
            if k == 1:
                out.append(mcq("Hằng đẳng thức", M, f"Khai triển $(x+{a})^2$:", f"x^2+{2*a}x+{a*a}", [f"x^2+{a*a}", f"x^2+{a}x+{a*a}", f"x^2+{2*a}x+{2*a}"], f"$(x+{a})^2=x^2+2\\cdot{a}\\cdot x+{a}^2$."))
            elif k == 2:
                out.append(mcq("Phân tích đa thức thành nhân tử", M, f"Phân tích $x^2-{a*a}$ thành nhân tử:", f"(x-{a})(x+{a})", [f"(x-{a})^2", f"(x+{a})^2", f"(x-{a*a})(x+1)"], f"Hiệu hai bình phương: $x^2-{a}^2=(x-{a})(x+{a})$."))
            else:
                n = rng.randint(41, 99)
                out.append(num("Tính nhanh bằng hằng đẳng thức", H, f"Tính nhanh: ${n}^2-{n-1}^2$", n * n - (n - 1) ** 2, f"$a^2-b^2=(a-b)(a+b)=1\\cdot{2*n-1}={2*n-1}$."))
        elif g == 9:
            k = rng.choice([1, 2, 3])
            if k == 1:
                x, y = rng.randint(-5, 6), rng.randint(-5, 6)
                a1, b1, a2, b2 = rng.randint(1, 4), rng.randint(1, 4), rng.randint(1, 4), -rng.randint(1, 4)
                c1, c2 = a1 * x + b1 * y, a2 * x + b2 * y
                sys_ = f"$\\begin{{cases}}{a1}x+{b1}y={c1}\\\\{a2}x{b2:+d}y={c2}\\end{{cases}}$".replace("1x", "x").replace("+1y", "+y").replace("-1y", "-y")
                out.append(mcq("Hệ hai phương trình bậc nhất", M, f"Nghiệm của hệ {sys_} là:", f"({x};{y})", [f"({y};{x})", f"({-x};{y})", f"({x};{-y})"], f"Thay $x={x}, y={y}$ vào cả hai phương trình đều thỏa mãn."))
            elif k == 2:
                m = rng.choice([2, 3, 5, 6, 7])
                a, b = rng.randint(2, 5), rng.randint(1, 4)
                ans = f"{a+b}\\sqrt{{{m}}}"
                out.append(mcq("Rút gọn căn thức", M, f"Rút gọn: $\\sqrt{{{a*a*m}}}+\\sqrt{{{b*b*m}}}$", ans, [f"\\sqrt{{{(a*a+b*b)*m}}}", f"{a*b}\\sqrt{{{m}}}", f"{a+b}\\sqrt{{{2*m}}}"], f"$\\sqrt{{{a*a*m}}}={a}\\sqrt{{{m}}}$, $\\sqrt{{{b*b*m}}}={b}\\sqrt{{{m}}}$."))
            else:
                a, b = rng.randint(2, 6), rng.randint(1, 20)
                out.append(num("Bất phương trình bậc nhất", E, f"Tìm số nguyên $x$ lớn nhất thỏa mãn ${a}x<{a*b+1}$.", b, f"$x<{Fraction(a*b+1, a)}$ nên số nguyên lớn nhất là ${b}$."))
        elif g == 10:
            k = rng.choice([1, 2, 3])
            if k == 1:
                h, kk = rng.randint(-4, 4), rng.randint(-5, 5)
                b, c = -2 * h, h * h + kk
                out.append(mcq("Hàm số bậc hai", M, f"Đỉnh của parabol $y=x^2{b:+d}x{c:+d}$ là:".replace("+0x", "").replace("+0$", "$").replace("+1x", "+x").replace("-1x", "-x"), f"({h};{kk})", [f"({-h};{kk})", f"({h};{-kk})", f"({kk};{h})"], f"$x_I=-\\dfrac b{{2a}}={h}$, $y_I={kk}$."))
            elif k == 2:
                r1, r2 = rng.randint(-6, 6), rng.randint(-6, 6)
                out.append(mcq("Dấu của tam thức bậc hai", H, f"Tổng các nghiệm của phương trình $x^2{-(r1+r2):+d}x{r1*r2:+d}=0$ là:".replace("+0x", "").replace("-0x", "").replace("+0=", "=").replace("+1x", "+x").replace("-1x", "-x"), r1 + r2, [-(r1 + r2), r1 * r2, r1 + r2 + 1], f"Theo Viète: $x_1+x_2=-\\dfrac ba={r1+r2}$."))
            else:
                n = rng.randint(3, 7)
                out.append(num("Tổ hợp", M, f"Có bao nhiêu cách chọn $2$ học sinh từ một nhóm ${n}$ học sinh?", n * (n - 1) // 2, f"$C_{{{n}}}^2=\\dfrac{{{n}\\cdot{n-1}}}{{2}}={n*(n-1)//2}$."))
        elif g == 11:
            k = rng.choice([1, 2, 3])
            if k == 1:
                u1, d, n = rng.randint(-5, 10), rng.randint(-3, 5), rng.randint(5, 20)
                out.append(num("Cấp số cộng", M, f"Cấp số cộng có $u_1={u1}$, công sai $d={d}$. Tính $u_{{{n}}}$.", u1 + (n - 1) * d, f"$u_n=u_1+(n-1)d={u1}+{n-1}\\cdot({d})={u1+(n-1)*d}$."))
            elif k == 2:
                u1, q, n = rng.randint(1, 5), rng.choice([2, 3]), rng.randint(3, 6)
                out.append(num("Cấp số nhân", M, f"Cấp số nhân có $u_1={u1}$, công bội $q={q}$. Tính $u_{{{n}}}$.", u1 * q ** (n - 1), f"$u_n=u_1q^{{n-1}}={u1}\\cdot{q}^{{{n-1}}}={u1*q**(n-1)}$."))
            else:
                ang, val = rng.choice([("30^\\circ", "\\dfrac12"), ("60^\\circ", "\\dfrac{\\sqrt3}{2}"), ("45^\\circ", "\\dfrac{\\sqrt2}{2}"), ("90^\\circ", "1")])
                out.append(mcq("Giá trị lượng giác", E, f"$\\sin {ang}$ bằng:", val, [w for w in ["\\dfrac12", "\\dfrac{\\sqrt3}{2}", "\\dfrac{\\sqrt2}{2}", "1", "0"] if w != val][:3], f"$\\sin {ang}={val}$."))
        else:  # 12
            k = rng.choice([1, 2, 3])
            if k == 1:
                a, n, b = rng.randint(2, 5), rng.randint(2, 4), rng.randint(1, 9)
                out.append(mcq("Đạo hàm", E, f"Đạo hàm của $y={a}x^{n}+{b}x$ là:", f"{a*n}x^{n-1}+{b}".replace("x^1", "x"), [f"{a}x^{n-1}+{b}".replace("x^1", "x"), f"{a*n}x^{n}+{b}", f"{a*n}x^{n-1}".replace("x^1", "x")], f"$(x^n)'=nx^{{n-1}}$."))
            elif k == 2:
                base, e = rng.choice([2, 3, 5, 10]), rng.randint(2, 4)
                out.append(num("Logarit", E, f"Tính $\\log_{{{base}}} {base**e}$.", e, f"${base}^{e}={base**e}$ nên $\\log_{{{base}}}{base**e}={e}$."))
            else:
                a, b = rng.randint(1, 3), rng.randint(2, 4)
                val = Fraction(b ** 3 - a ** 3, 3)
                out.append(mcq("Tích phân", M, f"Tính $\\displaystyle\\int_{{{a}}}^{{{b}}} x^2\\,dx$.", val, [val * 3, val + 1, Fraction(b * b - a * a, 2)], f"$\\left.\\dfrac{{x^3}}{{3}}\\right|_{{{a}}}^{{{b}}}={frac(val)}$.", fmt=frac))
    return out


def worksheet_docx(title: str, questions: list[Question]) -> bytes:
    from docx import Document as Docx
    from docx.shared import Pt
    doc = Docx()
    doc.styles["Normal"].font.name, doc.styles["Normal"].font.size = "Times New Roman", Pt(13)
    doc.add_heading(title, level=1)
    doc.add_paragraph("Trung Nam - Math Education · Họ tên: .................................... Lớp: ..........")
    clean = lambda s: s.replace("$", "").replace("\\dfrac", "").replace("\\cdot", "·").replace("\\times", "×").replace("\\", "")
    for i, q in enumerate(questions, 1):
        doc.add_paragraph(f"Câu {i}. {clean(q.content)}")
        for j, c in enumerate(q.choices):
            doc.add_paragraph(f"    {'ABCD'[j]}. {clean(c.content)}")
    doc.add_page_break()
    doc.add_heading("Đáp án", level=2)
    for i, q in enumerate(questions, 1):
        right = next(("ABCD"[j] for j, c in enumerate(q.choices) if c.is_correct), q.numeric_answer)
        doc.add_paragraph(f"Câu {i}: {right}")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


# ----------------------------------------------------------------- chạy
def user(db, email, name, role, **kw) -> User:
    u = db.scalar(select(User).where(User.email == email))
    if u:
        return u
    u = User(email=email, full_name=name, role=role, password_hash=hash_password(kw.pop("password", "TrungNam@2026")),
             parent_code=random_code(8) if role == Role.STUDENT else None, **kw)
    db.add(u)
    db.flush()
    return u


def run() -> None:
    db = SessionLocal()
    try:
        admin = user(db, settings.FIRST_ADMIN_EMAIL, "Quản trị Trung Nam", Role.ADMIN, password=settings.FIRST_ADMIN_PASSWORD)
        nam = user(db, "trungnam@trungnam.edu.vn", "Thầy Trung Nam", Role.TEACHER, bio="Giáo viên Toán THCS – sáng lập Trung Nam Math")
        thu = user(db, "giaovien.demo@trungnam.edu.vn", "Cô Minh Thu", Role.TEACHER)
        hs = [user(db, f"hocsinh{i}.demo@trungnam.edu.vn", n, Role.STUDENT, grade=g, school="THCS Tây Phương")
              for i, (n, g) in enumerate([("Nguyễn Minh An", 9), ("Trần Gia Bình", 9), ("Lê Bảo Chi", 7), ("Phạm Tiến Dũng", 6)], 1)]
        ph = user(db, "phuhuynh.demo@trungnam.edu.vn", "Nguyễn Văn Hùng", Role.PARENT)
        if not db.scalar(select(ParentLink.id).where(ParentLink.parent_id == ph.id)):
            db.add(ParentLink(parent_id=ph.id, student_id=hs[0].id))
        db.commit()

        # gói
        for pos, (code, name, price, sale, days, n, desc, feats) in enumerate([
            ("pro_month", "Pro 1 tháng", 99000, None, 30, 1, "Mở khoá toàn bộ lời giải, đề thi, tài liệu Pro.",
             ["Lời giải SGK không giới hạn", "Tải mọi tài liệu Pro", "Học các khoá có nhãn Pro", "Đề thi thử có lời giải"]),
            ("pro_year", "Pro 12 tháng", 990000, 699000, 365, 1, "Tiết kiệm hơn 40% so với gói tháng.",
             ["Mọi quyền lợi gói Pro", "Ưu tiên giáo viên trả lời hỏi đáp", "Báo cáo học tập hằng tuần cho phụ huynh"]),
            ("family_year", "Gia đình 12 tháng", 1490000, 1190000, 365, 3, "Một gói dùng chung cho tối đa 3 con.",
             ["Pro cho tối đa 3 con", "Phụ huynh xem báo cáo từng con", "Thanh toán một lần"]),
        ]):
            if not db.scalar(select(Plan.id).where(Plan.code == code)):
                db.add(Plan(code=code, name=name, price=price, sale_price=sale, duration_days=days, max_students=n,
                            description=desc, features=feats, position=pos))
        db.commit()

        # sách + lời giải
        from app.api.catalog import import_nodes
        for grade, data in BOOKS.items():
            book = db.scalar(select(Book).where(Book.grade == grade, Book.series_slug == "ket-noi-tri-thuc", Book.slug == "sgk-tap-1"))
            if not book:
                book = Book(grade=grade, series="Kết nối tri thức", series_slug="ket-noi-tri-thuc", title=data["title"],
                            slug="sgk-tap-1", kind="sgk", description=f"Lời giải và tóm tắt lý thuyết {data['title']}, bộ sách Kết nối tri thức với cuộc sống.")
                db.add(book)
                db.flush()
            nodes = []
            for ci, (ch_title, lessons) in enumerate(data["chapters"], 1):
                ch = {"kind": "chapter", "title": ch_title, "slug": f"chuong-{ci}", "children": []}
                for lt, summary, exercises in lessons:
                    num_ = lt.split(".")[0].replace("Bài", "").strip()
                    ls = {"kind": "lesson", "title": lt, "slug": f"bai-{num_}", "summary": summary, "children": []}
                    for k, (prob, hint, ans) in enumerate(exercises, 1):
                        ls["children"].append({"kind": "exercise", "title": f"Luyện tập {k} – {lt.split('. ', 1)[0]}", "slug": f"luyen-tap-{k}",
                                               "solution": {"problem": prob, "hint": hint, "answer": ans,
                                                            "access": "free" if k == 1 else "login"}})
                    ch["children"].append(ls)
                nodes.append(ch)
            import_nodes(db, book, nodes, author_id=nam.id)
        db.commit()

        # ngân hàng câu hỏi
        if db.scalar(select(Question.id).where(Question.author_id == nam.id).limit(1)) is None:
            for g in range(1, 13):
                for item in gen_grade(g):
                    db.add(Question(author_id=nam.id, grade=g, topic=item["topic"], difficulty=item["difficulty"],
                                    type=item["type"], content=item["content"], explanation=item["explanation"],
                                    numeric_answer=item.get("numeric_answer"), is_shared=True,
                                    choices=[QuestionChoice(content=c["content"], is_correct=c["is_correct"], position=i)
                                             for i, c in enumerate(item["choices"])]))
            db.commit()

        # đề công khai theo lớp
        for g in range(1, 13):
            title = f"Luyện tập tổng hợp Toán {g} – Đề số 1"
            if db.scalar(select(Exam.id).where(Exam.title == title)):
                continue
            qids = db.scalars(select(Question.id).where(Question.grade == g, Question.author_id == nam.id)).all()
            pick = rng.sample(list(qids), min(10, len(qids)))
            for t, mode, dur, chosen in [(title, ExamMode.PRACTICE, None, pick),
                                         (f"Kiểm tra 15 phút – Toán {g}", ExamMode.EXAM, 15, rng.sample(list(qids), min(8, len(qids))))]:
                ex = Exam(title=t, author_id=nam.id, grade=g, mode=mode, duration_minutes=dur, is_published=True,
                          is_public=True, show_answers=True, max_attempts=None if mode == ExamMode.PRACTICE else 3)
                db.add(ex)
                db.flush()
                for i, qid in enumerate(chosen):
                    db.add(ExamQuestion(exam_id=ex.id, question_id=qid, position=i, points=1))
        db.commit()

        # khoá học (nội dung lấy từ lý thuyết + bài luyện tập)
        for g, title, topic, price, sale, short, src, chap_idx in COURSES:
            if db.scalar(select(Course.id).where(Course.title == title)):
                continue
            c = Course(title=title, slug=unique_slug(db, title), grade=g, topic=topic, price=price, sale_price=sale,
                       short_description=short, description=f"**{title}**\n\n{short}\n\nMỗi bài gồm tóm tắt lý thuyết, ví dụ mẫu có lời giải và bài kiểm tra ngắn.",
                       status=CourseStatus.PUBLISHED, teacher_id=nam.id, published_at=utcnow(), is_featured=price > 0,
                       included_in_pro=price > 0)
            db.add(c)
            db.flush()
            for pos, ci in enumerate(chap_idx):
                ch_title, lessons = BOOKS[src]["chapters"][ci]
                ch = Chapter(course_id=c.id, title=ch_title.split(". ", 1)[-1], position=pos)
                db.add(ch)
                db.flush()
                for lpos, (lt, summary, exercises) in enumerate(lessons):
                    body = f"### Lý thuyết\n\n{summary}\n\n" + "".join(
                        f"### Ví dụ {k}\n\n{p}\n\n**Lời giải.** {a}\n\n" for k, (p, _, a) in enumerate(exercises, 1))
                    db.add(Lesson(chapter_id=ch.id, title=lt, kind=LessonKind.TEXT, content=body, position=lpos,
                                  is_preview=lpos == 0, duration_seconds=0))
        db.commit()

        # tài liệu (.docx thật, sinh từ ngân hàng câu hỏi)
        storage = get_storage()
        for t, cat, g, acc, price, desc in DOCUMENTS:
            slug = slugify(t)
            if db.scalar(select(Document.id).where(Document.slug == slug)):
                continue
            qs = db.scalars(select(Question).where(Question.grade == g, Question.type == QuestionType.SINGLE_CHOICE).limit(15)).all()
            data = worksheet_docx(t, qs)
            key = f"seed/{slug}.docx"
            storage.save(key, data, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
            mf = MediaFile(owner_id=nam.id, kind=MediaKind.DOCUMENT, storage_key=key, filename=f"{slug}.docx",
                           content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document", size=len(data))
            db.add(mf)
            db.flush()
            preview = "\n\n".join(f"**Câu {i}.** {q.content}" for i, q in enumerate(qs[:3], 1))
            db.add(Document(slug=slug, title=t, category=cat, grade=g, access=AccessLevel(acc), price=price, description=desc,
                            author_id=nam.id, file_id=mf.id, preview_text=preview, pages=max(2, len(qs) // 6), is_published=True))
        db.commit()

        # lớp học mẫu + bài tập + hỏi đáp
        cls = db.scalar(select(Classroom).where(Classroom.teacher_id == nam.id, Classroom.name == "9A1 – Ôn thi vào 10"))
        if not cls:
            cls = Classroom(teacher_id=nam.id, name="9A1 – Ôn thi vào 10", grade=9, join_code="TNM9A1",
                            description="Lớp mẫu: học sinh vào bằng mã TNM9A1")
            db.add(cls)
            db.flush()
            for s in hs[:2]:
                db.add(ClassMember(classroom_id=cls.id, student_id=s.id))
            exam9 = db.scalar(select(Exam).where(Exam.title == "Kiểm tra 15 phút – Toán 9"))
            db.add(Assignment(classroom_id=cls.id, title="Kiểm tra 15 phút – Hệ phương trình", kind=AssignmentKind.EXAM,
                              exam_id=exam9.id if exam9 else None, due_at=utcnow() + timedelta(days=3), max_score=10))
            db.add(Assignment(classroom_id=cls.id, title="Bài về nhà: Giải bài toán bằng cách lập hệ",
                              instructions="Làm 2 bài **Luyện tập** của Bài 3 trong mục Giải bài tập, trình bày ra giấy rồi chụp ảnh nộp.",
                              kind=AssignmentKind.UPLOAD, due_at=utcnow() + timedelta(days=5), max_score=10))
            t = QaThread(author_id=hs[0].id, grade=9, topic="Hệ phương trình", title="Khi nào dùng phương pháp thế, khi nào dùng cộng đại số ạ?",
                         content="Em hay bị nhầm khi chọn cách giải hệ $\\begin{cases}2x+3y=7\\\\4x-y=7\\end{cases}$. Thầy cô chỉ giúp em với ạ.",
                         classroom_id=cls.id, status=QaStatus.ANSWERED, reply_count=1)
            db.add(t)
            db.flush()
            db.add(QaReply(thread_id=t.id, author_id=nam.id, content="Nếu có một ẩn có hệ số $1$ hoặc $-1$ (như $-y$ ở phương trình 2) thì **rút ẩn đó rồi thế**: $y=4x-7$. Thay vào: $2x+3(4x-7)=7\\Rightarrow14x=28\\Rightarrow x=2,\\ y=1$.\n\nNếu các hệ số đều lớn, dùng **cộng đại số** cho gọn."))
        db.commit()
        print("Đã nạp dữ liệu. Câu hỏi:", db.scalar(select(Question.id).order_by(Question.id.desc()).limit(1)))
    finally:
        db.close()


if __name__ == "__main__":
    run()
