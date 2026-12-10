"""Trợ lý AI: dựng prompt chuẩn để AI trả về đúng định dạng hệ thống đọc được.

Có ANTHROPIC_API_KEY → gọi thẳng Messages API. Không có → trả về prompt để giáo viên dán vào AI bất kỳ.
"""

import httpx
from fastapi import HTTPException

from app.core.config import settings
from app.services.parsers import EXAM_FORMAT_GUIDE, LESSON_PLAN_GUIDE

LEVEL_TEXT = {"easy": "nhận biết", "medium": "thông hiểu", "hard": "vận dụng", "expert": "vận dụng cao"}


def exam_prompt(grade: int, topic: str, count: int, mix: dict[str, int] | None, notes: str | None) -> str:
    mix_text = ", ".join(f"{n} câu {LEVEL_TEXT.get(k, k)}" for k, n in (mix or {}).items() if n) or "đủ các mức độ"
    return f"""Bạn là giáo viên Toán giỏi ở Việt Nam, bám sát chương trình GDPT 2018.
Hãy soạn {count} câu hỏi Toán lớp {grade}, chủ đề "{topic}" ({mix_text}).
{('Yêu cầu thêm: ' + notes) if notes else ''}
Quy tắc:
- Viết công thức bằng LaTeX trong $...$.
- Câu trắc nghiệm có 4 phương án A–D, chỉ một phương án đúng, đánh dấu * trước chữ cái đúng.
- Mỗi câu có "Lời giải:" ngắn gọn, đúng.
- Ghi mức độ trong ngoặc sau số câu: NB, TH, VD hoặc VDC.
- Chỉ trả về nội dung đề, KHÔNG thêm lời dẫn, KHÔNG dùng markdown in đậm.
Trả về CHÍNH XÁC theo định dạng mẫu sau:

#Lớp: {grade}
#Chủ đề: {topic}
{EXAM_FORMAT_GUIDE.split(chr(10), 2)[2]}"""


def lesson_plan_prompt(grade: int, title: str, periods: int, notes: str | None) -> str:
    return f"""Bạn là giáo viên Toán THCS/THPT giàu kinh nghiệm ở Việt Nam.
Soạn kế hoạch bài dạy (giáo án) theo Phụ lục IV Công văn 5512/BGDĐT-GDTrH cho bài "{title}", Toán lớp {grade}, {periods} tiết.
{('Yêu cầu thêm: ' + notes) if notes else ''}
- 4 hoạt động: Mở đầu, Hình thành kiến thức, Luyện tập, Vận dụng; mỗi hoạt động có đủ a) Mục tiêu b) Nội dung c) Sản phẩm d) Tổ chức thực hiện (4 bước: giao nhiệm vụ, thực hiện, báo cáo thảo luận, kết luận nhận định).
- Ghi thời lượng từng hoạt động trong ngoặc, ví dụ (10 phút).
- Công thức viết bằng LaTeX trong $...$.
- Chỉ trả về giáo án, không lời dẫn, không markdown.
Trả về CHÍNH XÁC theo cấu trúc:

{LESSON_PLAN_GUIDE.replace('TÊN BÀI DẠY: …', 'TÊN BÀI DẠY: ' + title).replace('Lớp: 7; Số tiết: 2', f'Lớp: {grade}; Số tiết: {periods}')}"""


def call_ai(prompt: str, max_tokens: int = 8000) -> str:
    if not settings.ANTHROPIC_API_KEY:
        raise HTTPException(503, "Chưa cấu hình ANTHROPIC_API_KEY")
    try:
        r = httpx.post("https://api.anthropic.com/v1/messages", timeout=180, headers={
            "x-api-key": settings.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"},
            json={"model": settings.ANTHROPIC_MODEL, "max_tokens": max_tokens,
                  "messages": [{"role": "user", "content": prompt}]})
    except httpx.HTTPError:
        raise HTTPException(502, "Không kết nối được dịch vụ AI")
    if r.status_code != 200:
        raise HTTPException(502, f"Dịch vụ AI báo lỗi ({r.status_code})")
    return "".join(b.get("text", "") for b in r.json().get("content", []) if b.get("type") == "text")
