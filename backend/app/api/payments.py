"""Webhook / IPN / return URL của các cổng thanh toán."""

import logging

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import RedirectResponse

from app.core.config import settings
from app.core.deps import DB
from app.models import Order
from app.models.enums import OrderStatus, PaymentProvider, TransactionStatus
from app.api.orders import fail_txn, find_txn, frontend_result_url
from app.services.orders import lock_order, mark_order_paid
from app.services.payments import MoMo, PayOS, VNPay

router = APIRouter(prefix="/payments", tags=["Webhook thanh toán"])
log = logging.getLogger("payments")


# ----------------------------------------------------------------- PayOS
@router.post("/payos/webhook")
async def payos_webhook(request: Request, db: DB):
    body = await request.json()
    data = PayOS.verify_webhook(body)
    if data is None:
        raise HTTPException(400, "Sai chữ ký")
    txn = find_txn(db, data.get("orderCode"))
    if txn is None:  # PayOS gửi dữ liệu thử khi xác nhận webhook URL
        return {"success": True}
    order = lock_order(db, txn.order_id)
    if body.get("code") == "00" and data.get("code") == "00":
        if int(data.get("amount", 0)) < txn.amount:
            log.warning("PayOS: số tiền không khớp đơn %s", order.code)
            return {"success": True}
        mark_order_paid(db, order, PaymentProvider.PAYOS, txn, data.get("reference"), body)
    else:
        fail_txn(db, txn, body)
    return {"success": True}


# ----------------------------------------------------------------- VNPay
def _vnpay_process(db, params: dict) -> tuple[str, str, Order | None]:
    """Trả về (RspCode, Message, order) theo chuẩn IPN của VNPay."""
    if not VNPay.verify(params):
        return "97", "Invalid Checksum", None
    txn = find_txn(db, params.get("vnp_TxnRef", ""))
    if txn is None:
        return "01", "Order not found", None
    order = lock_order(db, txn.order_id)
    if int(params.get("vnp_Amount", 0)) != txn.amount * 100:
        return "04", "invalid amount", order
    if txn.status != TransactionStatus.PENDING or order.status == OrderStatus.PAID:
        return "02", "Order already confirmed", order
    if VNPay.is_success(params):
        mark_order_paid(db, order, PaymentProvider.VNPAY, txn, params.get("vnp_TransactionNo"), dict(params))
    else:
        fail_txn(db, txn, dict(params))
    return "00", "Confirm Success", order


@router.get("/vnpay/ipn")
def vnpay_ipn(request: Request, db: DB):
    try:
        code, msg, _ = _vnpay_process(db, dict(request.query_params))
    except Exception:  # VNPay yêu cầu luôn trả JSON
        log.exception("VNPay IPN lỗi")
        code, msg = "99", "Unknown error"
    return {"RspCode": code, "Message": msg}


@router.get("/vnpay/return")
def vnpay_return(request: Request, db: DB):
    params = dict(request.query_params)
    code, _, order = _vnpay_process(db, params)
    if order is None:
        return RedirectResponse(f"{settings.FRONTEND_URL}/checkout/result?error=invalid")
    return RedirectResponse(frontend_result_url(order) + ("" if code in ("00", "02") else "&error=" + code))


# ----------------------------------------------------------------- MoMo
def _momo_process(db, p: dict) -> Order | None:
    if not MoMo.verify(p):
        raise HTTPException(400, "Sai chữ ký")
    txn = find_txn(db, p.get("orderId", ""))
    if txn is None:
        return None
    order = lock_order(db, txn.order_id)
    if str(p.get("resultCode")) == "0" and int(p.get("amount", 0)) == txn.amount:
        mark_order_paid(db, order, PaymentProvider.MOMO, txn, str(p.get("transId")), p)
    elif str(p.get("resultCode")) != "0":
        fail_txn(db, txn, p)
    return order


@router.post("/momo/ipn", status_code=204)
async def momo_ipn(request: Request, db: DB):
    _momo_process(db, await request.json())
    return Response(status_code=204)


@router.get("/momo/return")
def momo_return(request: Request, db: DB):
    try:
        order = _momo_process(db, dict(request.query_params))
    except HTTPException:
        order = None
    if order is None:
        return RedirectResponse(f"{settings.FRONTEND_URL}/checkout/result?error=invalid")
    return RedirectResponse(frontend_result_url(order))


# ----------------------------------------------------------------- Giả lập (phát triển)
@router.get("/mock/{ref_code}/complete", include_in_schema=not settings.is_production)
def mock_complete(ref_code: str, db: DB, redirect: bool = True):
    if not settings.ENABLE_MOCK_PAYMENT or settings.is_production:
        raise HTTPException(404)
    txn = find_txn(db, ref_code)
    if txn is None or txn.provider != PaymentProvider.MOCK:
        raise HTTPException(404, "Giao dịch không tồn tại")
    order = lock_order(db, txn.order_id)
    mark_order_paid(db, order, PaymentProvider.MOCK, txn, f"MOCK-{ref_code}")
    if redirect:
        return RedirectResponse(frontend_result_url(order))
    return {"order": order.code, "status": order.status}
