from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from app.models.enums import CourseStatus, LessonKind, VideoStatus
from app.schemas.common import ORM
from app.schemas.user import UserPublic


class CourseBase(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    short_description: str | None = Field(default=None, max_length=500)
    description: str | None = None
    thumbnail_url: str | None = None
    intro_video_guid: str | None = None
    grade: int = Field(ge=1, le=12)
    topic: str | None = Field(default=None, max_length=120)
    price: int = Field(default=0, ge=0)
    sale_price: int | None = Field(default=None, ge=0)
    access_days: int | None = Field(default=None, ge=1)


class CourseCreate(CourseBase):
    slug: str | None = Field(default=None, max_length=200)


class CourseUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=255)
    slug: str | None = Field(default=None, max_length=200)
    short_description: str | None = None
    description: str | None = None
    thumbnail_url: str | None = None
    intro_video_guid: str | None = None
    grade: int | None = Field(default=None, ge=1, le=12)
    topic: str | None = None
    price: int | None = Field(default=None, ge=0)
    sale_price: int | None = Field(default=None, ge=0)
    access_days: int | None = Field(default=None, ge=1)
    is_featured: bool | None = None  # chỉ admin


class CourseCard(ORM):
    id: int
    slug: str
    title: str
    short_description: str | None
    thumbnail_url: str | None
    grade: int
    topic: str | None
    price: int
    sale_price: int | None
    effective_price: int
    is_featured: bool
    teacher: UserPublic
    lesson_count: int = 0
    student_count: int = 0


class LessonBrief(ORM):
    id: int
    title: str
    kind: LessonKind
    position: int
    is_preview: bool
    duration_seconds: int
    exam_id: int | None = None
    completed: bool | None = None


class ChapterOut(ORM):
    id: int
    title: str
    position: int
    lessons: list[LessonBrief] = []


class CourseDetail(CourseCard):
    description: str | None
    intro_video_guid: str | None
    access_days: int | None
    status: CourseStatus
    published_at: datetime | None
    chapters: list[ChapterOut] = []
    is_enrolled: bool = False
    can_manage: bool = False
    progress_percent: float | None = None


class CourseManageOut(CourseDetail):
    review_note: str | None
    created_at: datetime
    updated_at: datetime


class ReviewIn(BaseModel):
    note: str | None = None


class StaffIn(BaseModel):
    user_id: int


class ChapterIn(BaseModel):
    title: str = Field(min_length=1, max_length=255)


class ReorderIn(BaseModel):
    ids: list[int]


class LessonCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    kind: LessonKind = LessonKind.VIDEO
    content: str | None = None
    is_preview: bool = False
    exam_id: int | None = None

    @model_validator(mode="after")
    def exam_needs_id(self):
        if self.kind == LessonKind.EXAM and not self.exam_id:
            raise ValueError("Bài học dạng đề thi cần exam_id")
        return self


class LessonUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    kind: LessonKind | None = None
    content: str | None = None
    is_preview: bool | None = None
    exam_id: int | None = None
    chapter_id: int | None = None  # chuyển bài sang chương khác (cùng khoá)
    duration_seconds: int | None = Field(default=None, ge=0)


class AttachmentIn(BaseModel):
    file_id: int
    title: str | None = None


class AttachmentOut(ORM):
    id: int
    title: str
    file_id: int


class LessonOut(ORM):
    id: int
    chapter_id: int
    course_id: int | None = None
    title: str
    kind: LessonKind
    position: int
    content: str | None
    is_preview: bool
    video_guid: str | None
    video_status: VideoStatus
    duration_seconds: int
    exam_id: int | None
    attachments: list[AttachmentOut] = []
    completed: bool | None = None
    last_position: int | None = None
    prev_lesson_id: int | None = None
    next_lesson_id: int | None = None


class VideoUploadOut(BaseModel):
    video_guid: str
    tus: dict


class PlayOut(BaseModel):
    embed_url: str
    expires: int | None
