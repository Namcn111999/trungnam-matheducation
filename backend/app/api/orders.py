from datetime import timedelta

import httpx
from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import delete, func, or_, select

from app.core.config import settings
from app.core.database import utcnow
from app.core.deps import DB, AdminUser, CurrentUser, Page
from app.models import Coupon, Course, Enrollment, Order, PaymentTransaction, User
from app.models.enums import OrderStatus, PaymentProvider, Role, TransactionStatus
from app.schemas.common import Message, PageOut
from app.schemas.commerce import (
    ONLINE_PROVIDERS,
    CheckoutIn,
    CheckoutOut,
    CouponCheckIn,
    CouponCheckOut,
    CouponIn,
    CouponOut,
    CouponUpdate,
    ManualEnrollIn,
    MarkPaidIn,
    OrderItemOut,
    OrderOut,
    PayIn,
)
from app.services.access import forbidden, not_found
from app.services.orders import (
    build_order,
    coupon_discount,
    expire_stale_orders,
    lock_order,
    mark_order_paid,
    new_ref_code,
)
from app.services.payments import VNPay, MoMo, PayOS
from app.services.vietqr import audit, start_vietqr

router = APIRouter(tags=["Đơn hàng & Thanh toán"])
admin = APIRouter(prefix="/admin", tags=["Quản trị - Bán hàng"])


def order_out(order: Order) -> OrderOut:
    out = OrderOut.model_validate(order)
    out.items = [OrderItemOut(course_id=i.course_id, plan_id=i.plan_id, document_id=i.document_id, price=i.price,
                              title=i.title, slug=i.course.slug if i.course else None) for i in order.items]
    return out


def api_url(path: str) -> str:
    return f"{settings.PUBLIC_API_URL}/api/v1{path}"


def frontend_result_url(order: Order) -> str:
    return f"{settings.FRONTEND_URL}/checkout/result?order={order.code}"


def start_payment(db, order: Order, provider: PaymentProvider, request: Request, bank_code: str | None = None) -> CheckoutOut:
    if provider == PaymentProvider.MOCK and (not settings.ENABLE_MOCK_PAYMENT or settings.is_production):
        raise HTTPException(400, "Thanh toán giả lập chỉ dùng khi phát triển")
    if provider == PaymentProvider.VIETQR:
        _, extra = start_vietqr(db, order)
        return CheckoutOut(order=order_out(order), checkout_url=None, extra=extra)
    txn = PaymentTransaction(order_id=order.id, provider=provider, ref_code=new_ref_code(db), amount=order.total)
    db.add(txn)
    db.flush()
    try:
        url, extra = _create_link(order, txn, provider, request, bank_code)
    except httpx.HTTPError:
        raise HTTPException(502, "Không kết nối được cổng thanh toán, vui lòng thử lại")
    txn.checkout_url = url
    order.provider = provider
    db.commit()
    return CheckoutOut(order=order_out(order), checkout_url=url, extra={k: v for k, v in extra.items() if v})


def _create_link(order: Order, txn: PaymentTransaction, provider: PaymentProvider, request: Request,
                 bank_code: str | None) -> tuple[str, dict]:
    result_url = frontend_result_url(order)
    if provider == PaymentProvider.PAYOS:
        url, extra = PayOS.create(order, txn, return_url=result_url, cancel_url=result_url + "&cancel=1")
    elif provider == PaymentProvider.VNPAY:
        ip = request.headers.get("x-forwarded-for", "").split(",")[0].strip() or (request.client.host if request.client else "")
        url, extra = VNPay.create(order, txn, return_url=api_url("/payments/vnpay/return"), client_ip=ip, bank_code=bank_code)
    elif provider == PaymentProvider.MOMO:
        url, extra = MoMo.create(order, txn, redirect_url=api_url("/payments/momo/return"), ipn_url=api_url("/payments/momo/ipn"))
    else:  # MOCK
        url, extra = api_url(f"/payments/mock/{txn.ref_code}/complete"), {}
    return url, extra


@router.post("/coupons/check", response_model=CouponCheckOut)
def check_coupon(data: CouponCheckIn, user: CurrentUser, db: DB):
    coupon = db.scalar(select(Coupon).where(Coupon.code == data.code.strip().upper()))
    if not coupon:
        raise HTTPException(400, "Mã giảm giá không tồn tại")
    items = []
    for cid in dict.fromkeys(data.course_ids):
        course = db.get(Course, cid)
        if course:
            items.append((course, course.effective_price))
    subtotal = sum(p for _, p in items)
    discount = coupon_discount(db, coupon, items, subtotal)
    return CouponCheckOut(code=coupon.code, subtotal=subtotal, discount=discount, total=subtotal - discount)


@router.post("/orders/checkout", response_model=CheckoutOut, status_code=201)
def checkout(data: CheckoutIn, request: Request, user: CurrentUser, db: DB):
    order = build_order(db, user, data.course_ids, data.beneficiary_id, data.coupon_code,
                        data.plan_id, data.document_ids, data.student_ids)
    if order.total == 0:
        mark_order_paid(db, order, PaymentProvider.FREE)
        return CheckoutOut(order=order_out(order))
    return start_payment(db, order, data.provider, request, data.bank_code)


@router.post("/orders/{code}/pay", response_model=CheckoutOut)
def retry_payment(code: str, data: PayIn, request: Request, user: CurrentUser, db: DB):
    """Thanh toán lại / đổi cổng thanh toán cho đơn đang chờ."""
    order = _my_order(db, user, code)
    if order.status != OrderStatus.PENDING:
        raise HTTPException(400, "Đơn hàng không ở trạng thái chờ thanh toán")
    if data.provider not in ONLINE_PROVIDERS:
        raise HTTPException(400, "Cổng thanh toán không hợp lệ")
    order.expires_at = utcnow() + timedelta(minutes=settings.ORDER_EXPIRE_MINUTES)
    return start_payment(db, order, data.provider, request, data.bank_code)


def _my_order(db, user, code: str) -> Order:
    order = db.scalar(select(Order).where(Order.code == code))
    if not order:
        raise not_found("Đơn hàng")
    if user.role != Role.ADMIN and user.id not in (order.buyer_id, order.beneficiary_id):
        raise forbidden()
    return order


@router.get("/orders", response_model=PageOut[OrderOut])
def my_orders(user: CurrentUser, db: DB, page: Page):
    stmt = select(Order).where(or_(Order.buyer_id == user.id, Order.beneficiary_id == user.id))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    orders = db.scalars(stmt.order_by(Order.id.desc()).offset(page.offset).limit(page.size)).all()
    return PageOut(items=[order_out(o) for o in orders], total=total, page=page.page, size=page.size)


@router.get("/orders/{code}", response_model=OrderOut)
def get_order(code: str, user: CurrentUser, db: DB, sync: bool = True):
    """Trang kết quả thanh toán gọi API này. Với PayOS, nếu đơn còn chờ sẽ hỏi lại PayOS
    (hữu ích khi chạy local, webhook chưa gọi về được)."""
    order = _my_order(db, user, code)
    if sync and order.status == OrderStatus.PENDING and order.provider == PaymentProvider.PAYOS:
        txn = db.scalar(select(PaymentTransaction).where(PaymentTransaction.order_id == order.id,
                                                         PaymentTransaction.provider == PaymentProvider.PAYOS)
                        .order_by(PaymentTransaction.id.desc()))
        if txn:
            try:
                info = PayOS.get_info(txn.ref_code)
                if info.get("status") == "PAID" and int(info.get("amountPaid", 0)) >= order.total:
                    mark_order_paid(db, lock_order(db, order.id), PaymentProvider.PAYOS, txn, info.get("id"), info)
            except HTTPException:
                pass
    return order_out(order)


@router.post("/orders/{code}/cancel", response_model=OrderOut)
def cancel_order(code: str, user: CurrentUser, db: DB):
    order = _my_order(db, user, code)
    if order.status != OrderStatus.PENDING:
        raise HTTPException(400, "Chỉ huỷ được đơn đang chờ thanh toán")
    order.status = OrderStatus.CANCELLED
    db.commit()
    return order_out(order)


# ----------------------------------------------------------------- Admin
@admin.get("/orders", response_model=PageOut[OrderOut])
def admin_orders(_: AdminUser, db: DB, page: Page, status: OrderStatus | None = None, q: str | None = None):
    stmt = select(Order)
    if status:
        stmt = stmt.where(Order.status == status)
    if q:
        sub = select(User.id).where(or_(User.email.like(f"%{q.lower()}%"), User.phone.like(f"%{q}%")))
        stmt = stmt.where(or_(Order.code == q.upper(), Order.buyer_id.in_(sub), Order.beneficiary_id.in_(sub)))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    orders = db.scalars(stmt.order_by(Order.id.desc()).offset(page.offset).limit(page.size)).all()
    return PageOut(items=[order_out(o) for o in orders], total=total, page=page.page, size=page.size)


@admin.post("/orders/{code}/mark-paid", response_model=OrderOut)
def admin_mark_paid(code: str, data: MarkPaidIn, user: AdminUser, db: DB):
    """Xác nhận thủ công khi khách chuyển khoản trực tiếp."""
    order = db.scalar(select(Order).where(Order.code == code))
    if not order:
        raise not_found("Đơn hàng")
    if order.status == OrderStatus.PAID:
        raise HTTPException(400, "Đơn đã thanh toán")
    order.note = data.note
    audit(db, user.id, "order.mark_paid", f"order:{order.code}", {"total": order.total, "note": data.note})
    mark_order_paid(db, lock_order(db, order.id), PaymentProvider.MANUAL)
    return order_out(order)


@admin.post("/orders/{code}/refund", response_model=OrderOut)
def admin_refund(code: str, data: MarkPaidIn, user: AdminUser, db: DB):
    """Đánh dấu đã hoàn tiền (hoàn tiền thực tế làm trên cổng thanh toán) và thu hồi quyền học."""
    order = db.scalar(select(Order).where(Order.code == code))
    if not order or order.status != OrderStatus.PAID:
        raise HTTPException(400, "Chỉ hoàn được đơn đã thanh toán")
    order.status = OrderStatus.REFUNDED
    order.note = data.note
    audit(db, user.id, "order.refund", f"order:{order.code}", {"total": order.total, "note": data.note})
    db.execute(delete(Enrollment).where(Enrollment.order_id == order.id))
    db.commit()
    return order_out(order)


@admin.post("/orders/expire-stale", response_model=dict)
def admin_expire(_: AdminUser, db: DB):
    return {"expired": expire_stale_orders(db)}


@admin.get("/coupons", response_model=list[CouponOut])
def list_coupons(_: AdminUser, db: DB):
    return db.scalars(select(Coupon).order_by(Coupon.id.desc())).all()


@admin.post("/coupons", response_model=CouponOut, status_code=201)
def create_coupon(data: CouponIn, _: AdminUser, db: DB):
    code = data.code.strip().upper()
    if db.scalar(select(Coupon.id).where(Coupon.code == code)):
        raise HTTPException(409, "Mã đã tồn tại")
    coupon = Coupon(**data.model_dump(exclude={"code"}), code=code)
    db.add(coupon)
    db.commit()
    return coupon


@admin.patch("/coupons/{coupon_id}", response_model=CouponOut)
def update_coupon(coupon_id: int, data: CouponUpdate, _: AdminUser, db: DB):
    coupon = db.get(Coupon, coupon_id)
    if not coupon:
        raise not_found("Mã giảm giá")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(coupon, k, v)
    db.commit()
    return coupon


@admin.post("/enrollments", response_model=Message, status_code=201)
def manual_enroll(data: ManualEnrollIn, _: AdminUser, db: DB):
    """Ghi danh thủ công (học sinh học trực tiếp, tặng khoá học…)."""
    user, course = db.get(User, data.user_id), db.get(Course, data.course_id)
    if not user or not course:
        raise not_found("Học sinh hoặc khoá học")
    days = data.access_days or course.access_days
    expires = utcnow() + timedelta(days=days) if days else None
    enr = db.scalar(select(Enrollment).where(Enrollment.user_id == user.id, Enrollment.course_id == course.id))
    if enr:
        enr.expires_at = expires
    else:
        db.add(Enrollment(user_id=user.id, course_id=course.id, source="manual", expires_at=expires))
    db.commit()
    return Message(message="Đã ghi danh")


@admin.delete("/enrollments/{user_id}/{course_id}", response_model=Message)
def revoke_enroll(user_id: int, course_id: int, _: AdminUser, db: DB):
    db.execute(delete(Enrollment).where(Enrollment.user_id == user_id, Enrollment.course_id == course_id))
    db.commit()
    return Message(message="Đã thu hồi quyền học")


# ----------------------------------------------------------------- Dùng nội bộ cho webhook
def find_txn(db, ref_code: str) -> PaymentTransaction | None:
    return db.scalar(select(PaymentTransaction).where(PaymentTransaction.ref_code == str(ref_code)))


def fail_txn(db, txn: PaymentTransaction, raw: dict) -> None:
    if txn.status == TransactionStatus.PENDING:
        txn.status = TransactionStatus.FAILED
        txn.raw_response = raw
        db.commit()
