# Trung Nam - Math Education

Nền tảng học Toán lớp 1–12: giải bài tập SGK (chuẩn SEO), khoá học video, đề thi có chấm, lớp học – giao bài – chấm bài,
hỏi đáp, đấu trường Toán thời gian thực, phòng thi trực tiếp, giáo án 5512 + trợ lý AI, gói Pro / gia đình, thanh toán QR ngân hàng.

| Thư mục | Công nghệ |
|---|---|
| `backend/` | FastAPI · SQLAlchemy 2 · PostgreSQL 16 · Alembic · WebSocket |
| `frontend/` | Nuxt 3 (SSR cho trang công khai, SPA cho khu vực cá nhân) · KaTeX |

## Chạy trên máy (dev)

```bash
# 1. Backend
cd backend && cp .env.example .env
docker compose up -d db                 # hoặc PostgreSQL có sẵn
pip install -r requirements.txt
alembic upgrade head
python -m app.seed                      # nạp dữ liệu thật: sách, lời giải, 600 câu hỏi, khoá học, đề, tài liệu
uvicorn app.main:app --reload           # http://localhost:8000/docs

# 2. Frontend
cd ../frontend && npm install
npm run dev                             # http://localhost:3000
```

Tài khoản sau khi seed (mật khẩu `TrungNam@2026`, admin dùng `FIRST_ADMIN_PASSWORD`):

| Vai trò | Email |
|---|---|
| Quản trị | admin@trungnam.edu.vn |
| Giáo viên | trungnam@trungnam.edu.vn |
| Học sinh (lớp 9, đã vào lớp 9A1) | hocsinh1.demo@trungnam.edu.vn |
| Phụ huynh (đã liên kết học sinh 1) | phuhuynh.demo@trungnam.edu.vn |

**Đổi toàn bộ mật khẩu trên trước khi chạy thật.** Tài khoản `*.demo@` có thể khoá trong trang Người dùng.

## Triển khai (một máy chủ)

```bash
cp backend/.env.example backend/.env    # ENV=production, SECRET_KEY mới, BANK_WEBHOOK_API_KEY, BUNNY_*, ANTHROPIC_API_KEY
export DB_PASSWORD=... SITE_DOMAIN=trungnam.edu.vn SITE_URL=https://trungnam.edu.vn PUBLIC_API_URL=https://trungnam.edu.vn
docker compose up -d --build
docker compose exec api python -m app.seed
```

Sau đó đăng nhập admin → **Tài khoản nhận tiền** để nhập ngân hàng, số tài khoản; trên SePay/Casso đặt webhook
`https://<domain>/api/v1/payments/bank/webhook` với khoá bằng `BANK_WEBHOOK_API_KEY`.

## Máy chủ ở nhà (nhiều website trên một máy)

```
deploy/edge/                 cổng chung: Cloudflare Tunnel + Caddy, chia việc theo tên miền
docker-compose.home.yml      cho site Toán tham gia mạng "edge" (tắt Caddy riêng)
```

1. Chép `deploy/edge` ra `C:\server\edge`, tạo `.env` (TUNNEL_TOKEN, TOAN_DOMAIN), chạy `docker compose up -d`.
2. Trong repo này tạo `.env` có `COMPOSE_FILE=docker-compose.yml;docker-compose.home.yml` (Linux dùng `:`), `DB_PASSWORD`, `SITE_URL`, `PUBLIC_API_URL`; chạy `docker compose up -d --build`.
3. Trên Cloudflare, mọi public hostname đều trỏ về `http://caddy:80`. Thêm site mới = một khối trong `deploy/edge/Caddyfile` + một hostname.

## Hiệu năng & bảo mật

- Trang công khai (giải bài tập, khoá học, tài liệu) render sẵn và cache (SWR) → chịu tải lớn; SSR luôn ẩn danh nên không lộ dữ liệu cá nhân vào cache.
- Khu vực đăng nhập chạy phía trình duyệt; token JWT có `token_version` (đổi mật khẩu = đăng xuất mọi thiết bị).
- Thanh toán: QR động EMVCo, mã nội dung riêng mỗi đơn, webhook có khoá + chống gọi trùng, đối soát số tiền, hàng chờ xử lý tay,
  đổi tài khoản nhận tiền phải chờ 24 giờ, mọi thao tác tiền ghi nhật ký (IP, người làm).
- Đấu trường/phòng thi lưu trạng thái trận trong bộ nhớ: chạy 1 tiến trình API cho phần WebSocket, hoặc bật sticky session
  khi mở rộng nhiều máy chủ (hướng tiếp theo: Redis pub/sub).

## Kiểm thử

```bash
cd backend && pytest                                  # SQLite trong bộ nhớ
TEST_DATABASE_URL=postgresql+psycopg://... pytest     # PostgreSQL thật
```
