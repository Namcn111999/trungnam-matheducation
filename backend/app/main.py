from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api import arena, bank, catalog, classroom, teaching, auth, courses, exams, learning, media, orders, parents, payments, reports, users
from app.core.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="API cho nền tảng học Toán trực tuyến Trung Nam - Math Education",
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None if settings.is_production else "/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

api = APIRouter(prefix="/api/v1")
for r in (
    auth.router, users.router, parents.router,
    courses.public, courses.manage, courses.admin, courses.webhooks,
    media.router, learning.router,
    orders.router, orders.admin, payments.router, bank.webhook, bank.admin,
    exams.bank, exams.manage, exams.student,
    reports.router,
    catalog.public, catalog.manage, catalog.admin, classroom.router, classroom.qa, teaching.router, arena.router,
):
    api.include_router(r)
app.include_router(api)

if settings.STORAGE_BACKEND == "local":
    public_dir = Path(settings.LOCAL_STORAGE_DIR) / "public"
    public_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/static/public", StaticFiles(directory=public_dir), name="static")


@app.get("/health", tags=["Hệ thống"])
def health():
    return {"status": "ok"}
