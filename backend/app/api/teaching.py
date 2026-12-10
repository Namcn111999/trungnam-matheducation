"""Giáo án 5512, nhập đề từ văn bản, trợ lý AI."""

import io
from datetime import datetime, time

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app.core.config import settings
from app.core.database import utcnow
from app.core.deps import DB, TeacherUser
from app.models import AuditLog, Exam, ExamQuestion, LessonPlan, Question, QuestionChoice
from app.models.enums import Difficulty, ExamMode, Role
from app.schemas.common import Message, ORM
from app.services.access import not_found
from app.services.ai import call_ai, exam_prompt, lesson_plan_prompt
from app.services.parsers import EXAM_FORMAT_GUIDE, LESSON_PLAN_GUIDE, empty_plan, parse_exam_text, parse_lesson_plan
from app.services.vietqr import audit

router = APIRouter(prefix="/teacher", tags=["Giáo viên - Giáo án, nhập đề, AI"])


# ----------------------------------------------------------------- định dạng mẫu
@router.get("/formats", response_model=dict)
def formats(_: TeacherUser):
    return {"exam": EXAM_FORMAT_GUIDE, "lesson_plan": LESSON_PLAN_GUIDE}


# ----------------------------------------------------------------- nhập đề từ văn bản
class ExamTextIn(BaseModel):
    text: str = Field(min_length=5, max_length=200_000)
    grade: int = Field(default=9, ge=1, le=12)
    topic: str = "Tổng hợp"
    difficulty: Difficulty = Difficulty.MEDIUM


class ExamTextCreateIn(ExamTextIn):
    title: str = Field(min_length=3, max_length=255)
    mode: ExamMode = ExamMode.PRACTICE
    duration_minutes: int | None = Field(default=None, ge=1, le=300)
    is_public: bool = False
    publish: bool = False


@router.post("/exams/parse", response_model=dict)
def parse_exam(data: ExamTextIn, _: TeacherUser):
    """Xem trước kết quả đọc đề (không lưu)."""
    qs, warnings = parse_exam_text(data.text, data.grade, data.topic, data.difficulty)
    return {"questions": qs, "warnings": warnings, "count": len(qs)}


@router.post("/exams/from-text", response_model=dict, status_code=201)
def exam_from_text(data: ExamTextCreateIn, user: TeacherUser, db: DB):
    qs, warnings = parse_exam_text(data.text, data.grade, data.topic, data.difficulty)
    if not qs:
        raise HTTPException(400, "; ".join(warnings) or "Không đọc được câu nào")
    exam = Exam(title=data.title, author_id=user.id, grade=data.grade, mode=data.mode,
                duration_minutes=data.duration_minutes, is_public=data.is_public, is_published=data.publish)
    db.add(exam)
    db.flush()
    for pos, item in enumerate(qs):
        q = Question(author_id=user.id, grade=item["grade"], topic=item["topic"], difficulty=item["difficulty"],
                     type=item["type"], content=item["content"], explanation=item["explanation"],
                     numeric_answer=item.get("numeric_answer"), is_shared=True,
                     choices=[QuestionChoice(content=c["content"], is_correct=c["is_correct"], position=i)
                              for i, c in enumerate(item["choices"])])
        db.add(q)
        db.flush()
        db.add(ExamQuestion(exam_id=exam.id, question_id=q.id, position=pos, points=1))
    db.commit()
    return {"exam_id": exam.id, "count": len(qs), "warnings": warnings}


# ----------------------------------------------------------------- giáo án
class PlanIn(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    grade: int = Field(ge=1, le=12)
    topic: str | None = None
    periods: int = Field(default=1, ge=1, le=20)
    sections: dict | None = None
    source_text: str | None = None
    is_shared: bool = False


class PlanOut(ORM):
    id: int
    teacher_id: int
    title: str
    grade: int
    topic: str | None
    periods: int
    sections: dict
    is_shared: bool
    created_at: datetime
    updated_at: datetime


class PlanTextIn(BaseModel):
    text: str = Field(min_length=10, max_length=200_000)


def _own_plan(db, user, plan_id: int) -> LessonPlan:
    p = db.get(LessonPlan, plan_id)
    if not p or (p.teacher_id != user.id and user.role != Role.ADMIN and not p.is_shared):
        raise not_found("Giáo án")
    return p


@router.get("/lesson-plans", response_model=list[PlanOut])
def list_plans(user: TeacherUser, db: DB, grade: int | None = None, shared: bool = False):
    stmt = select(LessonPlan)
    stmt = stmt.where(LessonPlan.is_shared.is_(True)) if shared else stmt.where(LessonPlan.teacher_id == user.id)
    if grade:
        stmt = stmt.where(LessonPlan.grade == grade)
    return db.scalars(stmt.order_by(LessonPlan.updated_at.desc())).all()


@router.post("/lesson-plans/parse", response_model=dict)
def parse_plan(data: PlanTextIn, _: TeacherUser):
    info, sections, warnings = parse_lesson_plan(data.text)
    return {"info": info, "sections": sections, "warnings": warnings}


@router.post("/lesson-plans", response_model=PlanOut, status_code=201)
def create_plan(data: PlanIn, user: TeacherUser, db: DB):
    sections = data.sections
    if not sections and data.source_text:
        _, sections, _ = parse_lesson_plan(data.source_text)
    p = LessonPlan(teacher_id=user.id, **data.model_dump(exclude={"sections"}), sections=sections or empty_plan())
    db.add(p)
    db.commit()
    return p


@router.get("/lesson-plans/{plan_id}", response_model=PlanOut)
def get_plan(plan_id: int, user: TeacherUser, db: DB):
    return _own_plan(db, user, plan_id)


@router.put("/lesson-plans/{plan_id}", response_model=PlanOut)
def update_plan(plan_id: int, data: PlanIn, user: TeacherUser, db: DB):
    p = _own_plan(db, user, plan_id)
    if p.teacher_id != user.id and user.role != Role.ADMIN:
        raise HTTPException(403, "Giáo án chia sẻ: hãy nhân bản để sửa")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(p, k, v)
    db.commit()
    return p


@router.post("/lesson-plans/{plan_id}/duplicate", response_model=PlanOut, status_code=201)
def duplicate_plan(plan_id: int, user: TeacherUser, db: DB):
    p = _own_plan(db, user, plan_id)
    copy = LessonPlan(teacher_id=user.id, title=p.title + " (bản sao)", grade=p.grade, topic=p.topic,
                      periods=p.periods, sections=p.sections, source_text=p.source_text)
    db.add(copy)
    db.commit()
    return copy


@router.delete("/lesson-plans/{plan_id}", response_model=Message)
def delete_plan(plan_id: int, user: TeacherUser, db: DB):
    p = _own_plan(db, user, plan_id)
    if p.teacher_id != user.id and user.role != Role.ADMIN:
        raise HTTPException(403, "Không xoá được giáo án của người khác")
    db.delete(p)
    db.commit()
    return Message(message="Đã xoá giáo án")


@router.get("/lesson-plans/{plan_id}/docx")
def export_docx(plan_id: int, user: TeacherUser, db: DB):
    """Xuất Word đúng bố cục Phụ lục IV — 5512."""
    from docx import Document as Docx
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt

    p = _own_plan(db, user, plan_id)
    s = p.sections or empty_plan()
    doc = Docx()
    style = doc.styles["Normal"]
    style.font.name, style.font.size = "Times New Roman", Pt(13)

    def para(text, bold=False, center=False):
        par = doc.add_paragraph()
        run = par.add_run(text)
        run.bold = bold
        if center:
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        return par

    para("KẾ HOẠCH BÀI DẠY", bold=True, center=True)
    para(f"TÊN BÀI DẠY: {p.title.upper()}", bold=True, center=True)
    para(f"Môn học: Toán; Lớp: {p.grade}", center=True)
    para(f"Thời gian thực hiện: ({p.periods} tiết)", center=True)
    para("I. MỤC TIÊU", bold=True)
    obj = s.get("objectives", {})
    for n, (k, label) in enumerate([("knowledge", "Về kiến thức"), ("competence", "Về năng lực"),
                                     ("qualities", "Về phẩm chất")], 1):
        para(f"{n}. {label}:", bold=True)
        para(obj.get(k) or "")
    para("II. THIẾT BỊ DẠY HỌC VÀ HỌC LIỆU", bold=True)
    para(s.get("equipment") or "")
    para("III. TIẾN TRÌNH DẠY HỌC", bold=True)
    for i, a in enumerate(s.get("activities", []), 1):
        mins = f" ({a['minutes']} phút)" if a.get("minutes") else ""
        para(f"Hoạt động {i}: {a.get('name', '')}{mins}", bold=True)
        for key, label in [("goal", "a) Mục tiêu"), ("content", "b) Nội dung"), ("product", "c) Sản phẩm"),
                           ("organization", "d) Tổ chức thực hiện")]:
            par = doc.add_paragraph()
            par.add_run(label + ": ").bold = True
            par.add_run(a.get(key) or "")
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    name = f"giao-an-{p.id}.docx"
    return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                             headers={"Content-Disposition": f'attachment; filename="{name}"'})


# ----------------------------------------------------------------- AI
class AiIn(BaseModel):
    kind: str = Field(pattern=r"^(exam|lesson_plan)$")
    grade: int = Field(ge=1, le=12)
    topic: str = Field(min_length=2, max_length=200)  # chủ đề đề thi / tên bài dạy
    count: int = Field(default=10, ge=1, le=50)
    mix: dict[str, int] | None = None  # {"easy":4,"medium":3,"hard":2,"expert":1}
    periods: int = Field(default=1, ge=1, le=10)
    notes: str | None = Field(default=None, max_length=2000)
    run: bool = True  # False → chỉ lấy prompt


@router.post("/ai/assist", response_model=dict)
def ai_assist(data: AiIn, user: TeacherUser, db: DB):
    prompt = exam_prompt(data.grade, data.topic, data.count, data.mix, data.notes) if data.kind == "exam" \
        else lesson_plan_prompt(data.grade, data.topic, data.periods, data.notes)
    if not data.run or not settings.ANTHROPIC_API_KEY:
        return {"prompt": prompt, "text": None, "ai_enabled": bool(settings.ANTHROPIC_API_KEY)}
    start = datetime.combine(utcnow().date(), time.min, tzinfo=utcnow().tzinfo)
    used = db.scalar(select(func.count()).select_from(AuditLog).where(
        AuditLog.actor_id == user.id, AuditLog.action == "ai.generate", AuditLog.created_at >= start))
    if used >= settings.AI_DAILY_LIMIT_PER_TEACHER:
        raise HTTPException(429, "Đã dùng hết lượt AI hôm nay")
    text = call_ai(prompt)
    audit(db, user.id, "ai.generate", data.kind, {"grade": data.grade, "topic": data.topic})
    db.commit()
    result: dict = {"prompt": prompt, "text": text, "ai_enabled": True}
    if data.kind == "exam":
        qs, warnings = parse_exam_text(text, data.grade, data.topic)
        result.update(questions=qs, warnings=warnings)
    else:
        info, sections, warnings = parse_lesson_plan(text)
        result.update(info=info, sections=sections, warnings=warnings)
    return result
