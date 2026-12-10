# Trung Nam - Math Education — Backend API

Backend cho nền tảng học Toán trực tuyến: nhiều vai trò, bán khoá học, thanh toán PayOS / VNPay / MoMo,
video bài giảng trên Bunny Stream, tài liệu, ngân hàng câu hỏi, luyện thi, chấm tự luận, phụ huynh theo dõi con.

**Công nghệ:** Python 3.12+ · FastAPI · SQLAlchemy 2 · PostgreSQL · Alembic · JWT

---

## 1. Chạy nhanh

### Cách A — Docker (khuyên dùng)
```bash
cp .env.example .env
docker compose up -d --build
docker compose exec api python -m app.cli create-admin
```
Mở tài liệu API: http://localhost:8000/docs

### Cách B — Chạy trực tiếp
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # sửa DATABASE_URL cho đúng Postgres của bạn
alembic upgrade head            # tạo bảng
python -m app.cli create-admin  # tạo tài khoản admin (email/mật khẩu trong .env)
uvicorn app.main:app --reload
```

### Chạy test
```bash
pytest                                                            # SQLite trong RAM, không cần cài gì thêm
TEST_DATABASE_URL=postgresql+psycopg://tnme:tnme@localhost:5432/tnme_test pytest   # test trên Postgres thật
```

---

## 2. Vai trò (role)

| Role | Tạo bằng cách | Quyền chính |
|---|---|---|
| `admin` | `python -m app.cli create-admin` | Toàn quyền: người dùng, duyệt khoá học, đơn hàng, mã giảm giá, doanh thu |
| `teacher` | Admin tạo ở `POST /admin/users` | Tạo khoá học, chương, bài, upload video/tài liệu, ngân hàng câu hỏi, đề thi, chấm bài |
| `assistant` | Admin tạo | Được giáo viên thêm vào khoá học để chấm bài, trả lời hỏi đáp (không sửa nội dung) |
| `student` | Tự đăng ký | Mua khoá, học, làm đề, luyện nhanh, hỏi đáp |
| `parent` | Tự đăng ký | Liên kết con bằng mã, mua khoá cho con, xem báo cáo học tập |

---

## 3. Cấu trúc thư mục

```
app/
  core/        cấu hình, kết nối DB, JWT, phân quyền
  models/      bảng dữ liệu (user, course, commerce, exam, learning)
  schemas/     dữ liệu vào/ra của API
  services/    logic: quyền truy cập, đơn hàng, cổng thanh toán, Bunny, lưu file, chấm điểm
  api/         các endpoint
  cli.py       lệnh quản trị
alembic/       migration database
tests/         23 test cho các luồng chính
```

---

## 4. Danh sách API chính (tiền tố `/api/v1`)

Xem đầy đủ, thử trực tiếp tại `/docs`.

**Tài khoản** — `POST /auth/register`, `/auth/login` (email hoặc SĐT), `/auth/refresh`, `/auth/logout-all`,
`GET|PATCH /auth/me`, `POST /auth/change-password`

**Phụ huynh** — học sinh xem mã liên kết ở `GET /auth/me` (trường `parent_code`) →
phụ huynh `POST /parents/children {parent_code}` → `GET /reports/students/{id}`

**Khoá học (công khai)** — `GET /courses?grade=&topic=&q=&sort=newest|popular|price_asc|price_desc`,
`GET /courses/{slug}` (kèm mục lục, trạng thái đã mua, % tiến độ), `GET /courses/topics`

**Giáo viên** — `/teacher/courses` (CRUD), `/teacher/courses/{id}/submit` (gửi duyệt),
`/teacher/courses/{id}/chapters`, `/teacher/chapters/{id}/lessons`, `.../reorder`,
`/teacher/lessons/{id}/attachments`, `/teacher/lessons/{id}/video`, `/teacher/courses/{id}/staff`

**Admin duyệt** — `GET /admin/courses/pending`, `POST /admin/courses/{id}/approve|reject`

**Học tập** — `GET /lessons/{id}`, `GET /lessons/{id}/play` (link video có token),
`POST /lessons/{id}/progress`, `GET /me/courses`, hỏi đáp `GET|POST /lessons/{id}/comments`

**Upload** — `POST /media/upload` (multipart: `file`, `is_public`), `GET /media/{id}/download`,
`POST /media/presign` (upload thẳng lên R2 với file lớn)

**Bán hàng** — `POST /coupons/check`, `POST /orders/checkout`, `GET /orders`, `GET /orders/{code}`,
`POST /orders/{code}/pay` (đổi cổng), `POST /orders/{code}/cancel`

**Admin bán hàng** — `/admin/orders`, `/admin/orders/{code}/mark-paid` (chuyển khoản tay),
`/admin/orders/{code}/refund`, `/admin/coupons`, `/admin/enrollments` (ghi danh tay)

**Ngân hàng câu hỏi** — `/questions` (CRUD, lọc lớp/chủ đề/mức độ), `POST /questions/import` (nhập hàng loạt)

**Đề thi (giáo viên)** — `/teacher/exams` (CRUD), `/teacher/exams/generate` (sinh đề theo ma trận),
`/teacher/exams/{id}/duplicate`, `/teacher/exams/{id}/attempts`, `/teacher/grading/pending`,
`POST /teacher/attempts/{id}/grade`

**Luyện thi (học sinh)** — `GET /exams`, `POST /exams/{id}/start`, `PUT /attempts/{id}/answers` (lưu nháp),
`POST /attempts/{id}/submit`, `POST /practice/quick` (tự tạo đề luyện), `GET /me/attempts`

**Báo cáo** — `GET /reports/me`, `/reports/students/{id}`, `/reports/courses/{id}`,
`/admin/reports/revenue?date_from=&date_to=`, `/admin/reports/overview`

**Thông báo** — `GET /notifications`, `/notifications/unread-count`, `POST /notifications/read-all`,
`POST /notifications/announce` (admin gửi toàn hệ thống, giáo viên gửi học viên khoá mình)

---

## 5. Luồng thanh toán

```
Frontend                Backend                       Cổng thanh toán
POST /orders/checkout → tạo đơn + link        →
  ← checkout_url (+ qr_code với PayOS)
mở checkout_url / hiện QR ───────────────────────────→ khách trả tiền
                         ← webhook/IPN (đã ký) ──────── báo kết quả
                         kiểm chữ ký + số tiền → ghi danh học sinh + gửi thông báo
quay về /checkout/result?order=TN... → GET /orders/{code} để hiện kết quả
```

- Khoá 0đ (hoặc mã giảm 100%) được ghi danh ngay, không qua cổng.
- Xử lý idempotent: webhook gửi lại nhiều lần chỉ ghi nhận một lần.
- Đơn hết hạn sau `ORDER_EXPIRE_MINUTES`; nếu tiền vẫn về sau đó hệ thống vẫn ghi danh.
- Lúc làm frontend chưa có tài khoản cổng: dùng `provider: "mock"`, link trả về sẽ giả lập thanh toán thành công.

### Cấu hình từng cổng

**PayOS** (dễ đăng ký nhất, QR chuyển khoản tự xác nhận) — tạo kênh thanh toán trên my.payos.vn, lấy
Client ID / API Key / Checksum Key vào `.env`. Khai báo webhook:
`https://api.tenmien.vn/api/v1/payments/payos/webhook`.
Trường `extra.qr_code` trong kết quả checkout là chuỗi VietQR, frontend có thể tự vẽ QR ngay trên trang.

**VNPay** — đăng ký sandbox, lấy TMN Code + Hash Secret. Gửi VNPay URL IPN:
`https://api.tenmien.vn/api/v1/payments/vnpay/ipn`. Có thể truyền `bank_code` (`VNPAYQR`, `VNBANK`, `INTCARD`)
khi checkout để vào thẳng phương thức.

**MoMo** — đăng ký tài khoản test trên developers.momo.vn, lấy Partner Code / Access Key / Secret Key.
IPN và redirect URL được backend tự gửi kèm mỗi giao dịch.

> Khi chạy thật đổi `VNPAY_PAYMENT_URL` và `MOMO_ENDPOINT` sang địa chỉ production.
> Các cổng thường yêu cầu đăng ký kinh doanh (hộ kinh doanh) để kích hoạt production.

**Thử webhook trên máy cá nhân:** cổng thanh toán không gọi được `localhost`. Dùng ngrok hoặc
Cloudflare Tunnel để có URL công khai rồi đặt vào `PUBLIC_API_URL`. Với PayOS, trang kết quả gọi
`GET /orders/{code}` sẽ tự hỏi lại PayOS nên vẫn cập nhật được kể cả khi webhook chưa tới.

---

## 6. Video bài giảng (Bunny Stream)

1. Tạo Video Library trên bunny.net, lấy Library ID và API Key.
2. Bật **Embed view token authentication**, copy Token Security Key vào `BUNNY_TOKEN_SECURITY_KEY`
   (link xem video sẽ hết hạn sau 3 giờ, khó chia sẻ lậu).
3. Khai báo webhook của thư viện: `https://api.tenmien.vn/api/v1/webhooks/bunny`.

Luồng upload ở frontend (API key không bao giờ lộ ra trình duyệt):
```js
// 1. xin quyền upload
const { tus } = await api.post(`/teacher/lessons/${lessonId}/video`)
// 2. upload thẳng lên Bunny, hỗ trợ tiếp tục khi mạng chập chờn
import * as tusClient from 'tus-js-client'
new tusClient.Upload(file, {
  endpoint: tus.endpoint,
  headers: tus.headers,
  metadata: { filetype: file.type, title: file.name },
  onProgress: (sent, total) => setPercent(sent / total * 100),
}).start()
// 3. Bunny mã hoá xong sẽ gọi webhook → video_status = "ready"
//    (hoặc bấm POST /teacher/lessons/{id}/video/sync để kiểm tra)
// 4. học sinh xem: GET /lessons/{id}/play → nhúng embed_url vào <iframe>
```

---

## 7. Lưu ảnh & tài liệu

- Máy dev: `STORAGE_BACKEND=local`, file nằm trong `./uploads`.
- Chạy thật: `STORAGE_BACKEND=s3` với Cloudflare R2 (rẻ, không tính phí băng thông tải xuống).
  Ảnh công khai trả URL trực tiếp qua `S3_PUBLIC_BASE_URL`; tài liệu khoá học là file riêng tư,
  chỉ người đã mua mới lấy được link tải có thời hạn 10 phút.

---

## 8. Đưa lên server

- Đặt `ENV=production`, `SECRET_KEY` ngẫu nhiên ≥ 32 ký tự (hệ thống từ chối khởi động nếu thiếu),
  `FRONTEND_URL`, `PUBLIC_API_URL`, `CORS_ORIGINS` đúng tên miền thật. Khi `ENV=production`, `/docs` và
  thanh toán giả lập tự tắt.
- Đặt cron chạy mỗi 10 phút: `python -m app.cli expire-orders`.
- Đặt HTTPS phía trước (Nginx / Caddy / Cloudflare). Webhook của cổng thanh toán bắt buộc HTTPS.
- Sao lưu Postgres hằng ngày.

---

## 9. Gợi ý nâng cấp sau

- Gửi email (quên mật khẩu, xác nhận đơn) qua Resend / Brevo / SMTP.
- Giới hạn tần suất đăng nhập (rate limit) để chống dò mật khẩu.
- Đăng nhập Google / Zalo.
- Đánh giá & bình luận khoá học, combo khoá học, chứng chỉ hoàn thành.
- Livestream lớp học (Bunny Stream hỗ trợ live).
