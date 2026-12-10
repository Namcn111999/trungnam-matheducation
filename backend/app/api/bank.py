"""VietQR: webhook biến động số dư + màn hình đối soát cho admin."""

import hmac
from datetime import timedelta

from fastapi import APIRouter, Header, HTTPException, Request
from sqlalchemy import func, select

from app.core.config import settings
from app.core.database import utcnow
from app.core.deps import DB, AdminUser, Page
from app.models import AuditLog, BankTransaction, Order
from app.models.enums import BankTxnStatus, OrderStatus, PaymentProvider
from app.schemas.common import PageOut
from app.schemas.commerce import (
    AssignTxnIn,
    BankAccountIn,
    BankTxnOut,
    IgnoreTxnIn,
    PaymentOptionsIn,
    PaymentSettingsOut,
)
from app.services.access import not_found
from app.services.orders import lock_order, mark_order_paid
from app.services.vietqr import audit, get_payment_settings, is_configured, parse_webhook, record_and_reconcile

webhook = APIRouter(prefix="/payments", tags=["Webhook thanh toán"])
admin = APIRouter(prefix="/admin", tags=["Quản trị - Đối soát chuyển khoản"])


def _client_ip(request: Request) -> str | None:
    fwd = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    return fwd or (request.client.host if request.client else None)


def _check_key(authorization: str | None, secure_token: str | None) -> None:
    expected = settings.BANK_WEBHOOK_API_KEY
    if not expected:
        raise HTTPException(503, "Chưa cấu hình BANK_WEBHOOK_API_KEY")
    given = secure_token or ""
    if authorization:
        scheme, _, value = authorization.partition(" ")
        given = value.strip() if scheme.lower() in ("apikey", "bearer") else authorization.strip()
    if not hmac.compare_digest(given.encode(), expected.encode()):
        raise HTTPException(401, "Sai khoá webhook")


@webhook.post("/bank/webhook")
async def bank_webhook(request: Request, db: DB, authorization: str | None = Header(None),
                       secure_token: str | None = Header(None)):
    """SePay: Authorization: Apikey <key>. Casso: Secure-Token: <key>. Gọi lặp lại an toàn."""
    _check_key(authorization, secure_token)
    body = await request.json()
    source, rows = parse_webhook(body)
    results = [record_and_reconcile(db, source, row, body) for row in rows if row["external_id"] not in ("None", "")]
    return {"success": True, "processed": [{"id": bt.id, "status": bt.status} for bt in results]}


# ----------------------------------------------------------------- cấu hình tài khoản
def _settings_out(db) -> PaymentSettingsOut:
    ps = get_payment_settings(db)
    db.commit()
    out = PaymentSettingsOut.model_validate(ps)
    out.configured = is_configured(ps)
    return out


@admin.get("/payment-settings", response_model=PaymentSettingsOut)
def read_settings(_: AdminUser, db: DB):
    return _settings_out(db)


@admin.put("/payment-settings/account", response_model=PaymentSettingsOut)
def change_account(data: BankAccountIn, request: Request, user: AdminUser, db: DB):
    """Lần đầu có hiệu lực ngay; các lần sau chờ BANK_ACCOUNT_CHANGE_DELAY_HOURS để kịp phát hiện nếu bị chiếm quyền."""
    ps = get_payment_settings(db)
    change = data.model_dump()
    change["account_name"] = change["account_name"].upper()
    if not is_configured(ps):
        for k, v in change.items():
            setattr(ps, k, v)
        action = "payment.account.set"
    else:
        ps.pending_change = change
        ps.pending_effective_at = utcnow() + timedelta(hours=settings.BANK_ACCOUNT_CHANGE_DELAY_HOURS)
        action = "payment.account.change_requested"
    ps.updated_by = user.id
    audit(db, user.id, action, "payment_settings", change, _client_ip(request))
    db.commit()
    return _settings_out(db)


@admin.delete("/payment-settings/account/pending", response_model=PaymentSettingsOut)
def cancel_pending(request: Request, user: AdminUser, db: DB):
    ps = get_payment_settings(db)
    if not ps.pending_change:
        raise HTTPException(400, "Không có thay đổi đang chờ")
    audit(db, user.id, "payment.account.change_cancelled", "payment_settings", ps.pending_change, _client_ip(request))
    ps.pending_change, ps.pending_effective_at = None, None
    db.commit()
    return _settings_out(db)


@admin.patch("/payment-settings", response_model=PaymentSettingsOut)
def update_options(data: PaymentOptionsIn, request: Request, user: AdminUser, db: DB):
    ps = get_payment_settings(db)
    changes = data.model_dump(exclude_unset=True, exclude_none=True)
    for k, v in changes.items():
        setattr(ps, k, v)
    audit(db, user.id, "payment.options.update", "payment_settings", changes, _client_ip(request))
    db.commit()
    return _settings_out(db)


# ----------------------------------------------------------------- hàng chờ đối soát
def _txn_out(bt: BankTransaction) -> BankTxnOut:
    out = BankTxnOut.model_validate(bt)
    out.order_code = bt.order.code if bt.order else None
    return out


@admin.get("/bank-transactions", response_model=PageOut[BankTxnOut])
def list_bank_txns(_: AdminUser, db: DB, page: Page, status: BankTxnStatus | None = None, q: str | None = None):
    stmt = select(BankTransaction)
    if status:
        stmt = stmt.where(BankTransaction.status == status)
    if q:
        stmt = stmt.where(BankTransaction.content.ilike(f"%{q}%"))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(BankTransaction.id.desc()).offset(page.offset).limit(page.size)).all()
    return PageOut(items=[_txn_out(b) for b in rows], total=total, page=page.page, size=page.size)


@admin.get("/bank-transactions/summary", response_model=dict)
def bank_summary(_: AdminUser, db: DB):
    rows = db.execute(select(BankTransaction.status, func.count(), func.coalesce(func.sum(BankTransaction.amount), 0))
                      .group_by(BankTransaction.status)).all()
    return {str(s): {"count": c, "amount": int(a)} for s, c, a in rows}


def _get_txn(db, txn_id: int) -> BankTransaction:
    bt = db.scalar(select(BankTransaction).where(BankTransaction.id == txn_id).with_for_update())
    if not bt:
        raise not_found("Giao dịch")
    if bt.status in (BankTxnStatus.MATCHED, BankTxnStatus.RESOLVED):
        raise HTTPException(400, "Giao dịch đã được gán cho đơn")
    return bt


@admin.post("/bank-transactions/{txn_id}/assign", response_model=BankTxnOut)
def assign_txn(txn_id: int, data: AssignTxnIn, request: Request, user: AdminUser, db: DB):
    """Gán giao dịch cho đơn (khách ghi sai nội dung, chuyển thiếu rồi bù…). Ghi danh nếu đơn chưa thanh toán."""
    bt = _get_txn(db, txn_id)
    order_id = db.scalar(select(Order.id).where(Order.code == data.order_code.strip().upper()))
    if not order_id:
        raise not_found("Đơn hàng")
    order = lock_order(db, order_id)
    if order.status == OrderStatus.REFUNDED:
        raise HTTPException(400, "Đơn đã hoàn tiền")
    bt.status, bt.order_id, bt.resolved_by = BankTxnStatus.RESOLVED, order.id, user.id
    bt.reason = data.note or bt.reason
    audit(db, user.id, "bank_txn.assign", f"bank_txn:{bt.id}", {"order": order.code, "amount": bt.amount, "note": data.note},
          _client_ip(request))
    if order.status != OrderStatus.PAID:
        mark_order_paid(db, order, PaymentProvider.VIETQR, raw={"bank_txn": bt.id, "manual": True})
    db.commit()
    return _txn_out(bt)


@admin.post("/bank-transactions/{txn_id}/ignore", response_model=BankTxnOut)
def ignore_txn(txn_id: int, data: IgnoreTxnIn, request: Request, user: AdminUser, db: DB):
    bt = _get_txn(db, txn_id)
    bt.status, bt.reason, bt.resolved_by = BankTxnStatus.IGNORED, data.note, user.id
    audit(db, user.id, "bank_txn.ignore", f"bank_txn:{bt.id}", {"note": data.note}, _client_ip(request))
    db.commit()
    return _txn_out(bt)


@admin.get("/audit-logs", response_model=PageOut[dict])
def audit_logs(_: AdminUser, db: DB, page: Page, action: str | None = None):
    stmt = select(AuditLog)
    if action:
        stmt = stmt.where(AuditLog.action.startswith(action))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(AuditLog.id.desc()).offset(page.offset).limit(page.size)).all()
    items = [{"id": a.id, "actor_id": a.actor_id, "action": a.action, "target": a.target, "data": a.data,
              "ip": a.ip, "created_at": a.created_at} for a in rows]
    return PageOut(items=items, total=total, page=page.page, size=page.size)
