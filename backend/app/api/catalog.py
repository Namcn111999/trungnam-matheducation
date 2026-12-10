"""Gói Pro, tài liệu, sách – mục lục – lời giải (trang SEO công khai + quản trị)."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select

from app.core.deps import DB, AdminUser, CurrentUser, OptionalUser, Page, TeacherUser
from app.models import Course, Book, BookNode, Document, MediaFile, Plan, Solution
from app.models.enums import AccessLevel, NodeKind, Role
from app.schemas.catalog import (
    BookImportIn,
    BookIn,
    BookOut,
    BookTreeOut,
    BreadcrumbItem,
    DocumentIn,
    DocumentOut,
    DocumentUpdate,
    MembershipOut,
    NodeIn,
    NodeOut,
    PlanIn,
    PlanOut,
    PlanUpdate,
    SolutionIn,
    SolutionPageOut,
)
from app.schemas.common import Message, PageOut
from app.services.access import forbidden, not_found
from app.services.courses import slugify
from app.services.entitlements import active_plans, active_subscription, can_access, lock_reason, require, use_daily_solution
from app.services.storage import get_storage
from app.services.vietqr import audit
from app.core.config import settings

public = APIRouter(tags=["Nội dung công khai"])
manage = APIRouter(prefix="/teacher", tags=["Giáo viên - Tài liệu & Sách"])
admin = APIRouter(prefix="/admin", tags=["Quản trị - Giá & Gói"])


# ================================================================= GÓI PRO
@public.get("/plans", response_model=list[PlanOut])
def list_plans(db: DB):
    return active_plans(db)


@public.get("/me/membership", response_model=MembershipOut)
def my_membership(user: CurrentUser, db: DB):
    sub = active_subscription(db, user)
    staff = user.role in (Role.ADMIN, Role.TEACHER, Role.ASSISTANT)
    return MembershipOut(is_pro=bool(sub) or staff, plan=PlanOut.model_validate(sub.plan) if sub else None,
                         expires_at=sub.expires_at if sub else None, via_parent=bool(sub and sub.user_id != user.id),
                         free_solutions_per_day=settings.FREE_SOLUTIONS_PER_DAY)


@admin.get("/plans", response_model=list[PlanOut])
def admin_plans(_: AdminUser, db: DB):
    return db.scalars(select(Plan).order_by(Plan.position)).all()


@admin.post("/plans", response_model=PlanOut, status_code=201)
def create_plan(data: PlanIn, _: AdminUser, db: DB):
    if db.scalar(select(Plan.id).where(Plan.code == data.code)):
        raise HTTPException(409, "Mã gói đã tồn tại")
    plan = Plan(**data.model_dump())
    db.add(plan)
    db.commit()
    return plan


@admin.patch("/plans/{plan_id}", response_model=PlanOut)
def update_plan(plan_id: int, data: PlanUpdate, _: AdminUser, db: DB):
    plan = db.get(Plan, plan_id)
    if not plan:
        raise not_found("Gói")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(plan, k, v)
    db.commit()
    return plan


class CoursePricingIn(BaseModel):
    price: int | None = Field(default=None, ge=0)
    sale_price: int | None = Field(default=None, ge=0)
    included_in_pro: bool | None = None
    is_featured: bool | None = None


@admin.patch("/courses/{course_id}/pricing", response_model=dict)
def course_pricing(course_id: int, data: CoursePricingIn, user: AdminUser, db: DB):
    """Admin quyết định giá bán (miễn phí = 0), giảm giá và việc gói Pro có bao gồm khoá học hay không."""
    course = db.get(Course, course_id)
    if not course:
        raise not_found("Khoá học")
    changes = data.model_dump(exclude_unset=True)
    for k, v in changes.items():
        setattr(course, k, v)
    audit(db, user.id, "course.pricing", f"course:{course.id}", changes)
    db.commit()
    return {"id": course.id, "price": course.price, "sale_price": course.sale_price,
            "included_in_pro": course.included_in_pro, "is_featured": course.is_featured}


# ================================================================= TÀI LIỆU
def _doc_out(db, doc: Document, user) -> DocumentOut:
    out = DocumentOut.model_validate(doc)
    out.author_name = doc.author.full_name if doc.author else None
    out.can_download = can_access(db, user, doc.access, document_id=doc.id) or _owns(user, doc)
    return out


def _owns(user, doc: Document) -> bool:
    return user is not None and (user.role == Role.ADMIN or doc.author_id == user.id)


@public.get("/documents", response_model=PageOut[DocumentOut])
def list_documents(db: DB, user: OptionalUser, page: Page, grade: int | None = None, category: str | None = None,
                   q: str | None = None, access: AccessLevel | None = None):
    stmt = select(Document).where(Document.is_published.is_(True))
    if grade:
        stmt = stmt.where(Document.grade == grade)
    if category:
        stmt = stmt.where(Document.category == category)
    if access:
        stmt = stmt.where(Document.access == access)
    if q:
        stmt = stmt.where(or_(Document.title.ilike(f"%{q}%"), Document.slug.like(f"%{slugify(q)}%")))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(Document.id.desc()).offset(page.offset).limit(page.size)).all()
    return PageOut(items=[_doc_out(db, d, user) for d in rows], total=total, page=page.page, size=page.size)


@public.get("/documents/categories", response_model=list[dict])
def document_categories(db: DB):
    rows = db.execute(select(Document.category, func.count()).where(Document.is_published.is_(True))
                      .group_by(Document.category).order_by(func.count().desc())).all()
    return [{"name": c, "count": n} for c, n in rows]


@public.get("/documents/{slug}", response_model=DocumentOut)
def get_document(slug: str, db: DB, user: OptionalUser):
    doc = db.scalar(select(Document).where(Document.slug == slug))
    if not doc or (not doc.is_published and not _owns(user, doc)):
        raise not_found("Tài liệu")
    return _doc_out(db, doc, user)


@public.get("/documents/{slug}/download", response_model=dict)
def download_document(slug: str, db: DB, user: CurrentUser):
    doc = db.scalar(select(Document).where(Document.slug == slug))
    if not doc or not doc.is_published:
        raise not_found("Tài liệu")
    if not _owns(user, doc):
        require(can_access(db, user, doc.access, document_id=doc.id), lock_reason(doc.access, user))
    if not doc.file_id:
        raise HTTPException(404, "Tài liệu chưa có file")
    media = db.get(MediaFile, doc.file_id)
    doc.downloads += 1
    db.commit()
    storage = get_storage()
    return {"url": storage.private_url(media.storage_key, media.filename)}


def _unique_doc_slug(db, title: str) -> str:
    base, i = slugify(title), 2
    slug = base
    while db.scalar(select(Document.id).where(Document.slug == slug)):
        slug, i = f"{base}-{i}", i + 1
    return slug


@manage.get("/documents", response_model=PageOut[DocumentOut])
def my_documents(user: TeacherUser, db: DB, page: Page):
    stmt = select(Document)
    if user.role != Role.ADMIN:
        stmt = stmt.where(Document.author_id == user.id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(Document.id.desc()).offset(page.offset).limit(page.size)).all()
    return PageOut(items=[_doc_out(db, d, user) for d in rows], total=total, page=page.page, size=page.size)


@manage.post("/documents", response_model=DocumentOut, status_code=201)
def create_document(data: DocumentIn, user: TeacherUser, db: DB):
    if data.file_id:
        media = db.get(MediaFile, data.file_id)
        if not media or (media.owner_id != user.id and user.role != Role.ADMIN):
            raise forbidden("File không hợp lệ")
    payload = data.model_dump()
    if user.role != Role.ADMIN:  # giá do admin quyết định
        payload["price"] = 0
        if payload["access"] == AccessLevel.PAID:
            payload["access"] = AccessLevel.PRO
    doc = Document(**payload, author_id=user.id, slug=_unique_doc_slug(db, data.title))
    db.add(doc)
    db.commit()
    return _doc_out(db, doc, user)


@manage.patch("/documents/{doc_id}", response_model=DocumentOut)
def update_document(doc_id: int, data: DocumentUpdate, user: TeacherUser, db: DB):
    doc = db.get(Document, doc_id)
    if not doc or not _owns(user, doc):
        raise not_found("Tài liệu")
    changes = data.model_dump(exclude_unset=True)
    if user.role != Role.ADMIN:
        changes.pop("price", None)
        if changes.get("access") == AccessLevel.PAID:
            changes["access"] = AccessLevel.PRO
    for k, v in changes.items():
        setattr(doc, k, v)
    db.commit()
    return _doc_out(db, doc, user)


@manage.delete("/documents/{doc_id}", response_model=Message)
def delete_document(doc_id: int, user: TeacherUser, db: DB):
    doc = db.get(Document, doc_id)
    if not doc or not _owns(user, doc):
        raise not_found("Tài liệu")
    db.delete(doc)
    db.commit()
    return Message(message="Đã xoá tài liệu")


# ================================================================= SÁCH & LỜI GIẢI
def _book_by_path(db, grade: int, series_slug: str, slug: str) -> Book:
    book = db.scalar(select(Book).where(Book.grade == grade, Book.series_slug == series_slug, Book.slug == slug))
    if not book or not book.is_published:
        raise not_found("Sách")
    return book


def _tree(db, book: Book) -> list[NodeOut]:
    nodes = db.scalars(select(BookNode).where(BookNode.book_id == book.id).order_by(BookNode.position, BookNode.id)).all()
    sols = dict(db.execute(select(Solution.node_id, Solution.access).join(BookNode)
                           .where(BookNode.book_id == book.id)).all())
    outs = {n.id: NodeOut.model_validate(n) for n in nodes}
    roots = []
    for n in nodes:
        o = outs[n.id]
        o.has_solution = n.id in sols
        o.access = sols.get(n.id)
        (outs[n.parent_id].children if n.parent_id in outs else roots).append(o)
    return roots


@public.get("/books", response_model=list[BookOut])
def list_books(db: DB, grade: int | None = None, series: str | None = None):
    stmt = select(Book).where(Book.is_published.is_(True))
    if grade:
        stmt = stmt.where(Book.grade == grade)
    if series:
        stmt = stmt.where(Book.series_slug == series)
    return db.scalars(stmt.order_by(Book.grade, Book.series_slug, Book.position)).all()


@public.get("/books/{grade}/{series_slug}/{slug}", response_model=BookTreeOut)
def book_tree(grade: int, series_slug: str, slug: str, db: DB):
    book = _book_by_path(db, grade, series_slug, slug)
    return BookTreeOut(book=BookOut.model_validate(book), nodes=_tree(db, book))


@public.get("/solve/{grade}/{series_slug}/{slug}/{node_path:path}", response_model=SolutionPageOut)
def solution_page(grade: int, series_slug: str, slug: str, node_path: str, db: DB, user: OptionalUser):
    """Trang /lop-7/ket-noi-tri-thuc/sgk-tap-1/bai-1/bai-1-3-trang-9 — dữ liệu cho SSR + SEO."""
    book = _book_by_path(db, grade, series_slug, slug)
    node = db.scalar(select(BookNode).where(BookNode.book_id == book.id, BookNode.path == node_path.strip("/")))
    if not node:
        raise not_found("Bài")
    crumbs, p = [], node
    while p is not None:
        crumbs.insert(0, BreadcrumbItem(title=p.title, path=p.path))
        p = db.get(BookNode, p.parent_id) if p.parent_id else None
    siblings = db.scalars(select(BookNode).where(BookNode.book_id == book.id, BookNode.parent_id == node.parent_id)
                          .order_by(BookNode.position, BookNode.id)).all()
    idx = next(i for i, s in enumerate(siblings) if s.id == node.id)
    prev = BreadcrumbItem(title=siblings[idx - 1].title, path=siblings[idx - 1].path) if idx > 0 else None
    nxt = BreadcrumbItem(title=siblings[idx + 1].title, path=siblings[idx + 1].path) if idx + 1 < len(siblings) else None
    kids = db.scalars(select(BookNode).where(BookNode.parent_id == node.id).order_by(BookNode.position, BookNode.id)).all()
    sol_nodes = set(db.scalars(select(Solution.node_id).where(Solution.node_id.in_([k.id for k in kids] or [0]))).all())
    children = [NodeOut.model_validate(k).model_copy(update={"has_solution": k.id in sol_nodes}) for k in kids]
    seo_title = f"{node.title} - {book.title}"
    out = SolutionPageOut(book=BookOut.model_validate(book), node=NodeOut.model_validate(node), breadcrumb=crumbs,
                          summary=node.summary, children=children, prev=prev, next=nxt, seo_title=seo_title,
                          seo_description=f"Lời giải chi tiết {node.title} {book.title}, dễ hiểu, kèm phương pháp.")
    sol = db.scalar(select(Solution).where(Solution.node_id == node.id))
    if sol:
        out.problem, out.hint, out.has_video = sol.problem, sol.hint, bool(sol.video_guid)
        out.seo_description = f"{node.title} ({book.title}): " + sol.problem.replace("$", "").replace("\n", " ")[:140]
        sol.views += 1
        db.commit()
        if sol.access == AccessLevel.LOGIN and user is not None:
            ok, left = use_daily_solution(db, user, sol.id)
            out.free_left = left if left >= 0 else None
            if ok:
                out.answer = sol.answer
            else:
                out.locked = "limit"
        elif can_access(db, user, sol.access):
            out.answer = sol.answer
        else:
            out.locked = lock_reason(sol.access, user)
    return out


@public.get("/sitemap/solutions", response_model=list[str])
def sitemap_solutions(db: DB):
    """Danh sách URL lời giải cho sitemap.xml (frontend ghép domain)."""
    rows = db.execute(select(Book.grade, Book.series_slug, Book.slug, BookNode.path).join(BookNode, BookNode.book_id == Book.id)
                      .where(Book.is_published.is_(True))).all()
    return [f"/lop-{g}/{s}/{b}/{p}" for g, s, b, p in rows]


# ----------------------------------------------------------------- quản trị sách
def _node_path(db, book_id: int, parent_id: int | None, slug: str) -> str:
    if parent_id:
        parent = db.get(BookNode, parent_id)
        if not parent or parent.book_id != book_id:
            raise HTTPException(400, "Mục cha không hợp lệ")
        return f"{parent.path}/{slug}"
    return slug


@manage.post("/books", response_model=BookOut, status_code=201)
def create_book(data: BookIn, user: TeacherUser, db: DB):
    book = Book(**data.model_dump(), series_slug=slugify(data.series))
    db.add(book)
    db.commit()
    return book


@manage.post("/books/{book_id}/nodes", response_model=NodeOut, status_code=201)
def create_node(book_id: int, data: NodeIn, user: TeacherUser, db: DB):
    if not db.get(Book, book_id):
        raise not_found("Sách")
    slug = data.slug or slugify(data.title)
    node = BookNode(book_id=book_id, parent_id=data.parent_id, kind=data.kind, title=data.title, slug=slug,
                    path=_node_path(db, book_id, data.parent_id, slug), page=data.page, position=data.position,
                    summary=data.summary)
    db.add(node)
    db.commit()
    return node


@manage.put("/nodes/{node_id}/solution", response_model=Message)
def upsert_solution(node_id: int, data: SolutionIn, user: TeacherUser, db: DB):
    node = db.get(BookNode, node_id)
    if not node:
        raise not_found("Mục")
    sol = db.scalar(select(Solution).where(Solution.node_id == node_id))
    payload = data.model_dump()
    if user.role != Role.ADMIN and payload["access"] == AccessLevel.PAID:
        payload["access"] = AccessLevel.PRO
    if sol:
        for k, v in payload.items():
            setattr(sol, k, v)
    else:
        db.add(Solution(node_id=node_id, author_id=user.id, **payload))
    db.commit()
    return Message(message="Đã lưu lời giải")


@manage.delete("/nodes/{node_id}", response_model=Message)
def delete_node(node_id: int, user: TeacherUser, db: DB):
    node = db.get(BookNode, node_id)
    if not node:
        raise not_found("Mục")
    db.delete(node)
    db.commit()
    return Message(message="Đã xoá")


def import_nodes(db, book: Book, nodes: list[dict], parent: BookNode | None = None, author_id: int | None = None) -> int:
    """Cấu trúc: [{kind,title,slug?,page?,summary?,solution?:{problem,answer,hint,access},children:[…]}]"""
    count = 0
    for pos, item in enumerate(nodes):
        slug = item.get("slug") or slugify(item["title"])
        path = f"{parent.path}/{slug}" if parent else slug
        node = db.scalar(select(BookNode).where(BookNode.book_id == book.id, BookNode.path == path))
        if not node:
            node = BookNode(book_id=book.id, parent_id=parent.id if parent else None, kind=NodeKind(item["kind"]),
                            title=item["title"], slug=slug, path=path, page=item.get("page"), position=pos,
                            summary=item.get("summary"))
            db.add(node)
            db.flush()
            count += 1
        else:
            node.title, node.summary = item["title"], item.get("summary") or node.summary
        sol = item.get("solution")
        if sol:
            existing = db.scalar(select(Solution).where(Solution.node_id == node.id))
            data = {"problem": sol["problem"], "answer": sol["answer"], "hint": sol.get("hint"),
                    "access": AccessLevel(sol.get("access", "free"))}
            if existing:
                for k, v in data.items():
                    setattr(existing, k, v)
            else:
                db.add(Solution(node_id=node.id, author_id=author_id, **data))
        count += import_nodes(db, book, item.get("children", []), node, author_id)
    return count


@manage.post("/books/{book_id}/import", response_model=dict)
def import_book(book_id: int, data: BookImportIn, user: TeacherUser, db: DB):
    book = db.get(Book, book_id)
    if not book:
        raise not_found("Sách")
    created = import_nodes(db, book, data.nodes, author_id=user.id)
    db.commit()
    return {"created": created}


# ================================================================= TÌM KIẾM
@public.get("/search", response_model=dict)
def search(db: DB, q: str, limit: int = 10):
    """Tìm nhanh trên khoá học, lời giải, tài liệu (có dấu hoặc không dấu)."""
    q = q.strip()[:100]
    if len(q) < 2:
        return {"courses": [], "solutions": [], "documents": []}
    s = f"%{slugify(q)}%"
    like = f"%{q}%"
    limit = min(limit, 30)
    courses = db.scalars(select(Course).where(Course.status == "published", or_(Course.title.ilike(like), Course.slug.like(s)))
                         .limit(limit)).all()
    nodes = db.execute(select(BookNode, Book).join(Book, Book.id == BookNode.book_id)
                       .where(or_(BookNode.title.ilike(like), BookNode.slug.like(s), BookNode.path.like(s)))
                       .order_by(Book.grade).limit(limit * 2)).all()
    docs = db.scalars(select(Document).where(Document.is_published.is_(True),
                                             or_(Document.title.ilike(like), Document.slug.like(s))).limit(limit)).all()
    return {
        "courses": [{"title": c.title, "url": f"/khoa-hoc/{c.slug}", "grade": c.grade} for c in courses],
        "solutions": [{"title": n.title, "book": b.title, "grade": b.grade, "url": f"/{b.path}/{n.path}"} for n, b in nodes],
        "documents": [{"title": d.title, "url": f"/tai-lieu/{d.slug}", "category": d.category} for d in docs],
    }
