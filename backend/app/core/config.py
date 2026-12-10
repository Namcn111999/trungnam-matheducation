from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- Chung ---
    APP_NAME: str = "Trung Nam - Math Education API"
    ENV: str = "development"  # development | production
    SECRET_KEY: str = "dev-only-secret-key-doi-chuoi-nay-khi-chay-that"
    ACCESS_TOKEN_MINUTES: int = 30
    REFRESH_TOKEN_DAYS: int = 30
    CORS_ORIGINS: list[str] = Field(default_factory=lambda: ["http://localhost:3000", "http://localhost:5173"])
    FRONTEND_URL: str = "http://localhost:3000"
    PUBLIC_API_URL: str = "http://localhost:8000"

    # --- Database ---
    DATABASE_URL: str = "postgresql+psycopg://tnme:tnme@localhost:5432/tnme"

    # --- Khoá học ---
    REQUIRE_COURSE_REVIEW: bool = True  # giáo viên gửi duyệt, admin phê duyệt mới hiển thị
    ORDER_EXPIRE_MINUTES: int = 30
    EXAM_SUBMIT_GRACE_SECONDS: int = 60

    # --- Lưu trữ file (ảnh, tài liệu) ---
    STORAGE_BACKEND: str = "local"  # local | s3
    LOCAL_STORAGE_DIR: str = "./uploads"
    MAX_UPLOAD_MB: int = 50
    S3_ENDPOINT_URL: str | None = None  # Cloudflare R2: https://<account>.r2.cloudflarestorage.com
    S3_ACCESS_KEY: str | None = None
    S3_SECRET_KEY: str | None = None
    S3_BUCKET: str | None = None
    S3_REGION: str = "auto"
    S3_PUBLIC_BASE_URL: str | None = None  # domain công khai cho ảnh, vd https://cdn.tenmien.vn

    # --- Bunny Stream ---
    BUNNY_LIBRARY_ID: str | None = None
    BUNNY_API_KEY: str | None = None
    BUNNY_TOKEN_SECURITY_KEY: str | None = None  # bật Embed view token authentication trong thư viện
    BUNNY_EMBED_TTL_SECONDS: int = 3 * 3600
    BUNNY_UPLOAD_TTL_SECONDS: int = 24 * 3600

    # --- PayOS ---
    PAYOS_CLIENT_ID: str | None = None
    PAYOS_API_KEY: str | None = None
    PAYOS_CHECKSUM_KEY: str | None = None
    PAYOS_BASE_URL: str = "https://api-merchant.payos.vn"

    # --- VNPay ---
    VNPAY_TMN_CODE: str | None = None
    VNPAY_HASH_SECRET: str | None = None
    VNPAY_PAYMENT_URL: str = "https://sandbox.vnpayment.vn/paymentv2/vpcpay.html"

    # --- MoMo ---
    MOMO_PARTNER_CODE: str | None = None
    MOMO_ACCESS_KEY: str | None = None
    MOMO_SECRET_KEY: str | None = None
    MOMO_ENDPOINT: str = "https://test-payment.momo.vn"
    MOMO_REQUEST_TYPE: str = "captureWallet"  # hoặc payWithMethod

    # --- Thanh toán giả lập cho lúc phát triển frontend ---
    ENABLE_MOCK_PAYMENT: bool = True

    # VietQR + webhook biến động số dư (SePay: header "Authorization: Apikey <key>", Casso: "Secure-Token: <key>")
    BANK_WEBHOOK_API_KEY: str | None = None
    BANK_ACCOUNT_CHANGE_DELAY_HOURS: int = 24

    # Nội dung
    FREE_SOLUTIONS_PER_DAY: int = 5

    # Trợ lý AI soạn giáo án / đề (Anthropic API). Không có khoá → trả về prompt để giáo viên tự dán vào AI.
    ANTHROPIC_API_KEY: str | None = None
    ANTHROPIC_MODEL: str = "claude-sonnet-5-5"
    AI_DAILY_LIMIT_PER_TEACHER: int = 50

    # --- Tài khoản admin đầu tiên (lệnh seed) ---
    FIRST_ADMIN_EMAIL: str = "admin@trungnam.edu.vn"
    FIRST_ADMIN_PASSWORD: str = "DoiMatKhau@123"

    @property
    def is_production(self) -> bool:
        return self.ENV == "production"


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    if s.is_production:
        if s.SECRET_KEY.startswith("dev-only") or len(s.SECRET_KEY) < 32:
            raise RuntimeError("Production cần SECRET_KEY ngẫu nhiên dài ít nhất 32 ký tự")
        s.ENABLE_MOCK_PAYMENT = False
    return s


settings = get_settings()
