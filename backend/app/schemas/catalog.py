from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import AccessLevel, NodeKind
from app.schemas.common import ORM


# ----------------------------------------------------------------- gói
class PlanIn(BaseModel):
    code: str = Field(pattern=r"^[a-z0-9_]{3,40}$")
    name: str = Field(min_length=2, max_length=100)
    description: str | None = None
    price: int = Field(ge=0)
    sale_price: int | None = Field(default=None, ge=0)
    duration_days: int = Field(ge=1, le=3660)
    max_students: int = Field(default=1, ge=1, le=6)
    features: list[str] | None = None
    is_active: bool = True
    position: int = 0


class PlanUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    price: int | None = Field(default=None, ge=0)
    sale_price: int | None = Field(default=None, ge=0)
    duration_days: int | None = Field(default=None, ge=1)
    max_students: int | None = Field(default=None, ge=1, le=6)
    features: list[str] | None = None
    is_active: bool | None = None
    position: int | None = None


class PlanOut(ORM):
    id: int
    code: str
    name: str
    description: str | None
    price: int
    sale_price: int | None
    duration_days: int
    max_students: int
    features: list[str] | None
    is_active: bool


class MembershipOut(BaseModel):
    is_pro: bool
    plan: PlanOut | None = None
    expires_at: datetime | None = None
    via_parent: bool = False
    free_solutions_per_day: int


# ----------------------------------------------------------------- tài liệu
class DocumentIn(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    description: str | None = None
    grade: int | None = Field(default=None, ge=1, le=12)
    category: str = Field(min_length=2, max_length=80)
    file_id: int | None = None
    preview_text: str | None = None
    pages: int = Field(default=0, ge=0)
    access: AccessLevel = AccessLevel.LOGIN
    price: int = Field(default=0, ge=0)
    is_published: bool = True


class DocumentUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    grade: int | None = None
    category: str | None = None
    file_id: int | None = None
    preview_text: str | None = None
    pages: int | None = None
    access: AccessLevel | None = None
    price: int | None = Field(default=None, ge=0)
    is_published: bool | None = None


class DocumentOut(ORM):
    id: int
    slug: str
    title: str
    description: str | None
    grade: int | None
    category: str
    pages: int
    access: AccessLevel
    price: int
    downloads: int
    is_published: bool
    author_id: int
    author_name: str | None = None
    created_at: datetime
    can_download: bool = False
    preview_text: str | None = None


# ----------------------------------------------------------------- sách
class BookIn(BaseModel):
    grade: int = Field(ge=1, le=12)
    series: str = Field(min_length=2, max_length=80)
    title: str = Field(min_length=2, max_length=200)
    slug: str = Field(pattern=r"^[a-z0-9-]{2,120}$")
    kind: str = Field(default="sgk", pattern=r"^(sgk|sbt|chuyen-de)$")
    description: str | None = None
    position: int = 0


class BookOut(ORM):
    id: int
    grade: int
    series: str
    series_slug: str
    title: str
    slug: str
    kind: str
    description: str | None
    path: str


class NodeIn(BaseModel):
    parent_id: int | None = None
    kind: NodeKind
    title: str = Field(min_length=1, max_length=255)
    slug: str | None = Field(default=None, pattern=r"^[a-z0-9-]{1,150}$")
    page: int | None = None
    position: int = 0
    summary: str | None = None


class NodeOut(ORM):
    id: int
    parent_id: int | None
    kind: NodeKind
    title: str
    slug: str
    path: str
    page: int | None
    position: int
    has_solution: bool = False
    access: AccessLevel | None = None
    children: list["NodeOut"] = []


class BookTreeOut(BaseModel):
    book: BookOut
    nodes: list[NodeOut]


class SolutionIn(BaseModel):
    problem: str = Field(min_length=1)
    answer: str = Field(min_length=1)
    hint: str | None = None
    video_guid: str | None = None
    access: AccessLevel = AccessLevel.FREE


class BreadcrumbItem(BaseModel):
    title: str
    path: str


class SolutionPageOut(BaseModel):
    book: BookOut
    node: NodeOut
    breadcrumb: list[BreadcrumbItem]
    summary: str | None = None
    problem: str | None = None
    hint: str | None = None
    answer: str | None = None  # None nếu bị khoá
    locked: str | None = None  # login | pro | paid | limit
    free_left: int | None = None
    has_video: bool = False
    children: list[NodeOut] = []
    prev: BreadcrumbItem | None = None
    next: BreadcrumbItem | None = None
    seo_title: str
    seo_description: str


class BookImportIn(BaseModel):
    """Nhập nhanh cả mục lục + lời giải từ JSON lồng nhau."""
    nodes: list[dict]
