"""Thanh toán chuyển khoản VietQR vào một tài khoản ngân hàng duy nhất.

Luồng:
1. Khách chọn VietQR → đơn được gán `memo_code` (vd. TNM26K7Q2M) và hạn quét QR.
2. Frontend vẽ QR từ `qr_payload` (chuẩn EMVCo/NAPAS) — app ngân hàng tự điền số tiền + nội dung.
3. Dịch vụ theo dõi số dư (SePay/Casso) gọi webhook → `reconcile()` tìm mã trong nội dung,
   so số tiền, ghi danh tự động; trường hợp lệch đưa vào hàng chờ admin xử lý.
"""

import re
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import utcnow
from app.models import AuditLog, BankTransaction, Order, PaymentSettings
from app.models.enums import BankTxnStatus, OrderStatus, PaymentProvider
from app.services.orders import lock_order, mark_order_paid

# Bỏ 0/O/1/I/L để khách đọc – gõ tay không nhầm
MEMO_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
MEMO_RANDOM_LEN = 5


# ----------------------------------------------------------------- cấu hình
def get_payment_settings(db: Session) -> PaymentSettings:
    ps = db.get(PaymentSettings, 1)
    if ps is None:
        ps = PaymentSettings(id=1, memo_prefix="TNM", qr_ttl_minutes=15)
        db.add(ps)
        db.flush()
    apply_pending_change(ps)
    return ps


def apply_pending_change(ps: PaymentSettings) -> bool:
    """Áp dụng thay đổi tài khoản nhận tiền khi đã qua thời gian chờ."""
    if ps.pending_change and ps.pending_effective_at and ps.pending_effective_at <= utcnow():
        for k, v in ps.pending_change.items():
            setattr(ps, k, v)
        ps.pending_change = None
        ps.pending_effective_at = None
        return True
    return False


def is_configured(ps: PaymentSettings) -> bool:
    return bool(ps.bank_bin and ps.account_no and ps.account_name)


def audit(db: Session, actor_id: int | None, action: str, target: str | None = None, data: dict | None = None,
          ip: str | None = None) -> None:
    db.add(AuditLog(actor_id=actor_id, action=action, target=target, data=data, ip=ip))


# ----------------------------------------------------------------- mã nội dung chuyển khoản
def new_memo_code(db: Session, prefix: str) -> str:
    """PREFIX + 2 số năm + 5 ký tự ngẫu nhiên (31^5 ≈ 28,6 triệu mã/năm)."""
    year = f"{utcnow():%y}"
    while True:
        code = prefix + year + "".join(secrets.choice(MEMO_ALPHABET) for _ in range(MEMO_RANDOM_LEN))
        if not db.scalar(select(Order.id).where(Order.memo_code == code)):
            return code


def memo_pattern(prefix: str) -> re.Pattern:
    return re.compile(rf"{re.escape(prefix.upper())}\d{{2}}[{MEMO_ALPHABET}]{{{MEMO_RANDOM_LEN}}}")


def extract_memo(content: str, prefix: str) -> str | None:
    """Ngân hàng hay chèn thêm chữ, đổi hoa/thường, thêm dấu cách/gạch: chuẩn hoá rồi mới tìm."""
    norm = re.sub(r"[^A-Z0-9]", "", (content or "").upper())
    m = memo_pattern(prefix).search(norm)
    return m.group(0) if m else None


# ----------------------------------------------------------------- chuỗi QR chuẩn EMVCo (NAPAS 247)
def _tlv(tag: str, value: str) -> str:
    return f"{tag}{len(value):02d}{value}"


def crc16_ccitt(data: str) -> str:
    crc = 0xFFFF
    for byte in data.encode("utf-8"):
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return f"{crc:04X}"


def build_payload(bank_bin: str, account_no: str, amount: int, memo: str) -> str:
    beneficiary = _tlv("00", bank_bin) + _tlv("01", account_no)
    merchant = _tlv("00", "A000000727") + _tlv("01", beneficiary) + _tlv("02", "QRIBFTTA")
    body = (
        _tlv("00", "01")
        + _tlv("01", "12")  # QR động: dùng một lần cho một đơn
        + _tlv("38", merchant)
        + _tlv("53", "704")  # VND
        + _tlv("54", str(int(amount)))
        + _tlv("58", "VN")
        + _tlv("62", _tlv("08", memo))
        + "6304"
    )
    return body + crc16_ccitt(body)


def start_vietqr(db: Session, order: Order) -> tuple[None, dict]:
    ps = get_payment_settings(db)
    if not is_configured(ps):
        raise HTTPException(503, "Chưa cấu hình tài khoản nhận chuyển khoản")
    if not order.memo_code:
        order.memo_code = new_memo_code(db, ps.memo_prefix)
    order.expires_at = utcnow() + timedelta(minutes=ps.qr_ttl_minutes)
    order.provider = PaymentProvider.VIETQR
    db.commit()
    return None, {
        "qr_payload": build_payload(ps.bank_bin, ps.account_no, order.total, order.memo_code),
        "bank_bin": ps.bank_bin,
        "bank_name": ps.bank_name,
        "account_no": ps.account_no,
        "account_name": ps.account_name,
        "amount": order.total,
        "memo": order.memo_code,
        "expires_at": order.expires_at.isoformat(),
    }


# ----------------------------------------------------------------- webhook ngân hàng
def parse_webhook(body: dict) -> tuple[str, list[dict]]:
    """Chuẩn hoá payload SePay hoặc Casso về danh sách giao dịch tiền vào."""
    if isinstance(body.get("data"), list):  # Casso
        rows = []
        for d in body["data"]:
            amount = int(d.get("amount", 0))
            rows.append({
                "external_id": str(d.get("id") or d.get("tid")), "amount": amount, "incoming": amount > 0,
                "content": d.get("description", ""), "account_no": d.get("bankSubAccId") or d.get("subAccId"),
                "reference": d.get("tid"), "transacted_at": _parse_time(d.get("when")),
            })
        return "casso", rows
    return "sepay", [{  # SePay
        "external_id": str(body.get("id")), "amount": int(body.get("transferAmount", 0)),
        "incoming": body.get("transferType") == "in", "content": body.get("content") or body.get("description") or "",
        "account_no": body.get("accountNumber"), "reference": body.get("referenceCode"),
        "transacted_at": _parse_time(body.get("transactionDate")),
    }]


def _parse_time(value) -> datetime | None:
    if not value:
        return None
    try:  # giờ ngân hàng Việt Nam (UTC+7)
        return datetime.strptime(str(value)[:19], "%Y-%m-%d %H:%M:%S").replace(
            tzinfo=timezone(timedelta(hours=7))).astimezone(timezone.utc)
    except ValueError:
        return None


def record_and_reconcile(db: Session, source: str, row: dict, raw: dict) -> BankTransaction:
    """Lưu giao dịch (idempotent theo source + external_id) rồi đối soát."""
    existing = db.scalar(select(BankTransaction).where(BankTransaction.source == source,
                                                       BankTransaction.external_id == row["external_id"]))
    if existing:
        return existing
    ps = get_payment_settings(db)
    bt = BankTransaction(source=source, external_id=row["external_id"], account_no=row.get("account_no"),
                         amount=abs(row["amount"]), content=(row.get("content") or "")[:500],
                         reference=(str(row["reference"]) if row.get("reference") else None),
                         transacted_at=row.get("transacted_at"), status=BankTxnStatus.NEEDS_REVIEW, raw=raw)
    db.add(bt)
    try:
        db.flush()
    except IntegrityError:  # webhook gọi trùng song song
        db.rollback()
        return db.scalar(select(BankTransaction).where(BankTransaction.source == source,
                                                       BankTransaction.external_id == row["external_id"]))
    if not row.get("incoming"):
        bt.status, bt.reason = BankTxnStatus.IGNORED, "Tiền ra"
    elif bt.account_no and ps.account_no and bt.account_no != ps.account_no:
        bt.status, bt.reason = BankTxnStatus.IGNORED, "Không phải tài khoản nhận tiền"
    else:
        _match(db, bt, ps)
    db.commit()
    return bt


def _match(db: Session, bt: BankTransaction, ps: PaymentSettings) -> None:
    memo = extract_memo(bt.content, ps.memo_prefix)
    if not memo:
        bt.reason = "Không tìm thấy mã đơn trong nội dung"
        return
    order_id = db.scalar(select(Order.id).where(Order.memo_code == memo))
    if not order_id:
        bt.reason = f"Mã {memo} không khớp đơn nào"
        return
    order = lock_order(db, order_id)
    bt.order_id = order.id
    if order.status in (OrderStatus.PAID, OrderStatus.REFUNDED):
        bt.reason = "Đơn đã thanh toán trước đó — có thể chuyển trùng, cần hoàn tiền"
        return
    if bt.amount < order.total:
        bt.reason = f"Thiếu tiền: nhận {bt.amount:,}đ / cần {order.total:,}đ"
        return
    if bt.amount > order.total:
        bt.reason = f"Thừa {bt.amount - order.total:,}đ — đã ghi danh, cần hoàn phần thừa"
    bt.status = BankTxnStatus.MATCHED
    # Đơn quá hạn/huỷ nhưng tiền đã về vẫn ghi danh (mark_order_paid chấp nhận)
    mark_order_paid(db, order, PaymentProvider.VIETQR, raw={"bank_txn": bt.id})
