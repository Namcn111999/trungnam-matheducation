from enum import StrEnum


class Role(StrEnum):
    ADMIN = "admin"
    TEACHER = "teacher"
    ASSISTANT = "assistant"  # trợ giảng / cộng tác viên chấm bài
    STUDENT = "student"
    PARENT = "parent"


class CourseStatus(StrEnum):
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class LessonKind(StrEnum):
    VIDEO = "video"
    DOCUMENT = "document"
    TEXT = "text"
    EXAM = "exam"


class VideoStatus(StrEnum):
    NONE = "none"
    UPLOADING = "uploading"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class MediaKind(StrEnum):
    IMAGE = "image"
    DOCUMENT = "document"
    OTHER = "other"


class OrderStatus(StrEnum):
    PENDING = "pending"
    PAID = "paid"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    REFUNDED = "refunded"


class PaymentProvider(StrEnum):
    PAYOS = "payos"
    VNPAY = "vnpay"
    MOMO = "momo"
    MANUAL = "manual"  # admin xác nhận chuyển khoản thủ công
    FREE = "free"
    MOCK = "mock"  # chỉ dùng khi phát triển
    VIETQR = "vietqr"  # chuyển khoản QR vào tài khoản ngân hàng của trung tâm, đối soát tự động qua webhook


class TransactionStatus(StrEnum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"


class DiscountType(StrEnum):
    PERCENT = "percent"
    FIXED = "fixed"


class QuestionType(StrEnum):
    SINGLE_CHOICE = "single_choice"
    MULTIPLE_CHOICE = "multiple_choice"
    NUMERIC = "numeric"  # điền đáp số
    ESSAY = "essay"  # tự luận, chụp ảnh bài làm, giáo viên chấm


class Difficulty(StrEnum):
    EASY = "easy"  # nhận biết
    MEDIUM = "medium"  # thông hiểu
    HARD = "hard"  # vận dụng
    EXPERT = "expert"  # vận dụng cao


class ExamMode(StrEnum):
    PRACTICE = "practice"  # luyện tập: không giới hạn, xem đáp án ngay
    EXAM = "exam"  # thi thật: tính giờ, giới hạn lượt


class AttemptStatus(StrEnum):
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"  # chờ chấm tự luận
    GRADED = "graded"


class BankTxnStatus(StrEnum):
    MATCHED = "matched"  # đã khớp đơn và ghi danh tự động
    NEEDS_REVIEW = "needs_review"  # sai số tiền / đơn đã thanh toán / không tìm thấy mã → admin xử lý
    RESOLVED = "resolved"  # admin đã gán thủ công cho một đơn
    IGNORED = "ignored"  # không liên quan (tiền ra, chuyển khoản khác…)


class AccessLevel(StrEnum):
    FREE = "free"  # ai cũng xem được, kể cả khách
    LOGIN = "login"  # cần đăng nhập (giới hạn lượt/ngày nếu không có Pro)
    PRO = "pro"  # cần gói Pro
    PAID = "paid"  # mua lẻ hoặc có Pro


class NodeKind(StrEnum):
    CHAPTER = "chapter"
    LESSON = "lesson"
    SECTION = "section"  # Luyện tập, Vận dụng…
    EXERCISE = "exercise"


class AssignmentKind(StrEnum):
    EXAM = "exam"  # làm đề trắc nghiệm/tự luận trên hệ thống
    UPLOAD = "upload"  # chụp ảnh / nộp file bài làm
    TEXT = "text"  # trả lời ngắn


class SubmissionStatus(StrEnum):
    SUBMITTED = "submitted"
    GRADED = "graded"
    RETURNED = "returned"  # trả lại yêu cầu làm lại


class QaStatus(StrEnum):
    OPEN = "open"
    ANSWERED = "answered"
    CLOSED = "closed"
