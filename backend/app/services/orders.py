import secrets
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import utcnow
from app.models import (
    Coupon, Course, Document, DocumentPurchase, Enrollment, Order, OrderItem, PaymentTransaction, Plan, Subscription, User,
)
from app.models.enums import (
    AccessLevel,
    CourseStatus,
    DiscountType,
    OrderStatus,
    PaymentProvider,
    Role,
    TransactionStatus,
)
from app.services.access import active_enrollment, is_parent_of
from app.services.notify import notify


def new_order_code() -> str:
    return f"TN{utcnow():%y%m%d}{secrets.randbelow(10**6):06d}"


def new_ref_code(db: Session) -> str:
    """Mã số thuần (PayOS yêu cầu orderCode là số), duy nhất trong hệ thống."""
    while True:
        code = str(secrets.randbelow(9 * 10**11) + 10**11)  # 12 chữ số
        if not db.scalar(select(PaymentTransaction.id).where(PaymentTransaction.ref_code == code)):
            return code


def coupon_discount(db: Session, coupon: Coupon, items: list[tuple[Course, int]], subtotal: int) -> int:
    now = utcnow()
    if not coupon.is_active or (coupon.starts_at and coupon.starts_at > now) or (coupon.ends_at and coupon.ends_at < now):
        raise HTTPException(400, "Mã giảm giá không còn hiệu lực")
    if coupon.max_uses is not None and coupon.used_count >= coupon.max_uses:
        raise HTTPException(400, "Mã giảm giá đã hết lượt sử dụng")
    if subtotal < coupon.min_order:
        raise HTTPException(400, f"Đơn hàng tối thiểu {coupon.min_order:,}đ để dùng mã này")
    base = subtotal
    if coupon.course_id:
        base = sum(price for course, price in items if course.id == coupon.course_id)
        if base == 0:
            raise HTTPException(400, "Mã giảm giá không áp dụng cho khoá học đã chọn")
    if coupon.discount_type == DiscountType.PERCENT:
        amount = base * coupon.value // 100
        if coupon.max_discount:
            amount = min(amount, coupon.max_discount)
    else:
        amount = coupon.value
    return max(0, min(amount, base))


def resolve_beneficiary(db: Session, buyer: User, beneficiary_id: int | None) -> User:
    if beneficiary_id is None or beneficiary_id == buyer.id:
        if buyer.role == Role.PARENT:
            raise HTTPException(400, "Phụ huynh cần chọn học sinh được ghi danh (beneficiary_id)")
        return buyer
    if buyer.role == Role.PARENT and is_parent_of(db, buyer, beneficiary_id):
        return db.get(User, beneficiary_id)
    if buyer.role == Role.ADMIN:
        target = db.get(User, beneficiary_id)
        if target:
            return target
    raise HTTPException(403, "Bạn chỉ có thể mua cho bản thân hoặc con đã liên kết")


def build_order(db: Session, buyer: User, course_ids: list[int], beneficiary_id: int | None, coupon_code: str | None,
                plan_id: int | None = None, document_ids: list[int] | None = None,
                student_ids: list[int] | None = None) -> Order:
    """Đơn có thể gồm khoá học, tài liệu mua lẻ và/hoặc một gói Pro/gia đình."""
    document_ids = document_ids or []
    if not course_ids and not plan_id and not document_ids:
        raise HTTPException(400, "Giỏ hàng trống")
    plan = db.get(Plan, plan_id) if plan_id else None
    if plan_id and (not plan or not plan.is_active):
        raise HTTPException(400, "Gói thành viên không tồn tại")
    family = plan is not None and plan.max_students > 1
    if family:
        if buyer.role != Role.PARENT:
            raise HTTPException(400, "Gói gia đình dành cho tài khoản phụ huynh")
        student_ids = list(dict.fromkeys(student_ids or []))
        if not student_ids or len(student_ids) > plan.max_students:
            raise HTTPException(400, f"Chọn từ 1 đến {plan.max_students} con được dùng gói")
        if any(not is_parent_of(db, buyer, sid) for sid in student_ids):
            raise HTTPException(403, "Chỉ chọn được con đã liên kết")
        beneficiary = buyer if beneficiary_id is None else resolve_beneficiary(db, buyer, beneficiary_id)
    else:
        beneficiary = resolve_beneficiary(db, buyer, beneficiary_id)
    items: list[tuple[Course, int]] = []
    for cid in dict.fromkeys(course_ids):
        course = db.get(Course, cid)
        if not course or course.status != CourseStatus.PUBLISHED:
            raise HTTPException(400, f"Khoá học #{cid} không tồn tại hoặc chưa mở bán")
        if active_enrollment(db, beneficiary.id, course.id):
            raise HTTPException(400, f"Học sinh đã có khoá học: {course.title}")
        items.append((course, course.effective_price))
    order_items = [OrderItem(course_id=c.id, title=c.title, price=p) for c, p in items]
    for did in dict.fromkeys(document_ids):
        doc = db.get(Document, did)
        if not doc or not doc.is_published or doc.access != AccessLevel.PAID or doc.price <= 0:
            raise HTTPException(400, f"Tài liệu #{did} không bán lẻ")
        if db.scalar(select(DocumentPurchase.id).where(DocumentPurchase.user_id == beneficiary.id,
                                                       DocumentPurchase.document_id == did)):
            raise HTTPException(400, f"Đã mua tài liệu: {doc.title}")
        order_items.append(OrderItem(document_id=doc.id, title=doc.title, price=doc.price))
    if plan:
        order_items.append(OrderItem(plan_id=plan.id, title=plan.name, price=plan.effective_price))
    subtotal = sum(i.price for i in order_items)
    coupon, discount = None, 0
    if coupon_code:
        coupon = db.scalar(select(Coupon).where(Coupon.code == coupon_code.strip().upper()))
        if not coupon:
            raise HTTPException(400, "Mã giảm giá không tồn tại")
        discount = coupon_discount(db, coupon, items, subtotal)
    order = Order(
        code=new_order_code(), buyer_id=buyer.id, beneficiary_id=beneficiary.id,
        subtotal=subtotal, discount=discount, total=subtotal - discount,
        coupon_id=coupon.id if coupon else None, status=OrderStatus.PENDING,
        expires_at=utcnow() + timedelta(minutes=settings.ORDER_EXPIRE_MINUTES),
        student_ids=student_ids if family else None, items=order_items,
    )
    db.add(order)
    db.flush()
    return order


def grant_enrollments(db: Session, order: Order, source: str = "order") -> None:
    """Cấp quyền cho mọi loại sản phẩm trong đơn."""
    for item in order.items:
        if item.course_id:
            course = db.get(Course, item.course_id)
            expires = utcnow() + timedelta(days=course.access_days) if course.access_days else None
            enr = db.scalar(select(Enrollment).where(Enrollment.user_id == order.beneficiary_id,
                                                     Enrollment.course_id == course.id))
            if enr:  # gia hạn
                enr.expires_at = expires
                enr.order_id = order.id
            else:
                db.add(Enrollment(user_id=order.beneficiary_id, course_id=course.id, order_id=order.id, source=source,
                                  expires_at=expires))
        elif item.document_id:
            db.add(DocumentPurchase(user_id=order.beneficiary_id, document_id=item.document_id, order_id=order.id))
        elif item.plan_id:
            plan = db.get(Plan, item.plan_id)
            holder = order.buyer_id if order.student_ids else order.beneficiary_id
            current = db.scalar(select(Subscription).where(Subscription.user_id == holder, Subscription.plan_id == plan.id,
                                                           Subscription.expires_at > utcnow())
                                .order_by(Subscription.expires_at.desc()))
            start = current.expires_at if current else utcnow()  # gia hạn nối tiếp
            db.add(Subscription(user_id=holder, plan_id=plan.id, order_id=order.id, starts_at=start,
                                expires_at=start + timedelta(days=plan.duration_days), student_ids=order.student_ids))


def mark_order_paid(db: Session, order: Order, provider: PaymentProvider, txn: PaymentTransaction | None = None,
                    provider_txn_id: str | None = None, raw: dict | None = None) -> bool:
    """Ghi nhận thanh toán thành công. Idempotent: gọi nhiều lần chỉ xử lý một lần.
    Trả về True nếu lần này mới xác nhận."""
    if txn is not None:
        txn.status = TransactionStatus.SUCCESS
        txn.provider_txn_id = provider_txn_id or txn.provider_txn_id
        if raw is not None:
            txn.raw_response = raw
    if order.status == OrderStatus.PAID:
        db.commit()
        return False
    # Nhận cả đơn đã hết hạn/huỷ: tiền đã về thì vẫn ghi danh cho khách
    order.status = OrderStatus.PAID
    order.provider = provider
    order.paid_at = utcnow()
    if order.coupon_id:
        coupon = db.get(Coupon, order.coupon_id)
        coupon.used_count += 1
    grant_enrollments(db, order, source="free" if provider == PaymentProvider.FREE else "order")
    titles = ", ".join(i.title or "" for i in order.items)
    link = "/hoc-sinh"
    notify(db, order.beneficiary_id, "order_paid", "Đăng ký khoá học thành công", titles, link)
    if order.buyer_id != order.beneficiary_id:
        notify(db, order.buyer_id, "order_paid", f"Thanh toán thành công đơn {order.code}", titles, f"/orders/{order.code}")
    db.commit()
    return True


def lock_order(db: Session, order_id: int) -> Order:
    return db.scalar(select(Order).where(Order.id == order_id).with_for_update())


def expire_stale_orders(db: Session) -> int:
    stale = db.scalars(select(Order).where(Order.status == OrderStatus.PENDING, Order.expires_at < utcnow())).all()
    for o in stale:
        o.status = OrderStatus.EXPIRED
    db.commit()
    return len(stale)
