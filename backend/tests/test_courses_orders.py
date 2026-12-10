import hashlib
import hmac
import urllib.parse

from app.core.config import settings
from app.models import PaymentTransaction
from app.models.enums import Role
from app.services.payments import MoMo, PayOS

API = "/api/v1"


def test_catalog_and_lesson_access(client, make_user, published_course):
    c = published_course
    listing = client.get(f"{API}/courses?grade=9").json()
    assert listing["total"] == 1 and listing["items"][0]["effective_price"] == 399000
    detail = client.get(f"{API}/courses/{c['course']['slug']}").json()
    assert len(detail["chapters"][0]["lessons"]) == 2 and detail["is_enrolled"] is False
    assert client.get(f"{API}/courses?q=phuong trinh").json()["total"] == 1  # tìm không dấu
    assert client.get(f"{API}/courses?q=hinh hoc").json()["total"] == 0
    assert client.get(f"{API}/courses?q=hệ phương").json()["total"] == 1

    # bài học thử xem được không cần đăng nhập; bài thường thì không
    assert client.get(f"{API}/lessons/{c['preview_id']}").status_code == 200
    assert client.get(f"{API}/lessons/{c['lesson_id']}").status_code == 401
    _, student_h = make_user(Role.STUDENT)
    assert client.get(f"{API}/lessons/{c['lesson_id']}", headers=student_h).status_code == 403


def test_unpublished_course_hidden(client, make_user):
    _, teacher_h = make_user(Role.TEACHER)
    course = client.post(f"{API}/teacher/courses", headers=teacher_h, json={"title": "Nháp", "grade": 4}).json()
    assert client.get(f"{API}/courses/{course['slug']}").status_code == 404
    assert client.get(f"{API}/courses/{course['slug']}", headers=teacher_h).status_code == 200
    # trợ giảng / giáo viên khác không sửa được
    _, other_h = make_user(Role.TEACHER)
    assert client.patch(f"{API}/teacher/courses/{course['id']}", headers=other_h, json={"price": 1}).status_code == 403


def test_mock_checkout_enrolls_and_tracks_progress(client, make_user, published_course):
    c = published_course
    student, h = make_user(Role.STUDENT)
    r = client.post(f"{API}/orders/checkout", headers=h, json={"course_ids": [c["course"]["id"]], "provider": "mock"})
    assert r.status_code == 201, r.text
    order = r.json()["order"]
    assert order["total"] == 399000 and order["status"] == "pending"
    path = r.json()["checkout_url"].split("/api/v1")[1]
    assert client.get(f"{API}{path}?redirect=false").json()["status"] == "paid"
    # gọi lại không bị ghi nhận 2 lần
    assert client.get(f"{API}{path}?redirect=false").status_code == 200

    assert client.get(f"{API}/orders/{order['code']}", headers=h).json()["status"] == "paid"
    lesson = client.get(f"{API}/lessons/{c['lesson_id']}", headers=h)
    assert lesson.status_code == 200 and lesson.json()["prev_lesson_id"] == c["preview_id"]
    p = client.post(f"{API}/lessons/{c['lesson_id']}/progress", headers=h, json={"completed": True}).json()
    assert p["course_progress_percent"] == 50.0
    mine = client.get(f"{API}/me/courses", headers=h).json()
    assert mine[0]["progress_percent"] == 50.0 and mine[0]["last_lesson_id"] == c["lesson_id"]
    # mua lại khoá đã có -> lỗi
    assert client.post(f"{API}/orders/checkout", headers=h, json={"course_ids": [c["course"]["id"]], "provider": "mock"}).status_code == 400
    notes = client.get(f"{API}/notifications", headers=h).json()
    assert notes["items"][0]["type"] == "order_paid"


def test_coupon_and_free_order(client, make_user, published_course):
    c = published_course
    r = client.post(f"{API}/admin/coupons", headers=c["admin_h"], json={"code": "tet2027", "discount_type": "percent", "value": 100})
    assert r.status_code == 201
    _, h = make_user(Role.STUDENT)
    chk = client.post(f"{API}/coupons/check", headers=h, json={"code": "TET2027", "course_ids": [c["course"]["id"]]}).json()
    assert chk["total"] == 0
    r = client.post(f"{API}/orders/checkout", headers=h, json={"course_ids": [c["course"]["id"]], "coupon_code": "TET2027"})
    assert r.json()["order"]["status"] == "paid" and r.json()["checkout_url"] is None
    coupons = client.get(f"{API}/admin/coupons", headers=c["admin_h"]).json()
    assert coupons[0]["used_count"] == 1


def test_parent_buys_for_child_and_sees_report(client, make_user, published_course):
    c = published_course
    child, child_h = make_user(Role.STUDENT)
    parent, parent_h = make_user(Role.PARENT)
    # chưa liên kết -> không mua hộ được
    body = {"course_ids": [c["course"]["id"]], "provider": "mock", "beneficiary_id": child.id}
    assert client.post(f"{API}/orders/checkout", headers=parent_h, json=body).status_code == 403
    code = client.get(f"{API}/auth/me", headers=child_h).json()["parent_code"]
    assert client.post(f"{API}/parents/children", headers=parent_h, json={"parent_code": code}).status_code == 201
    r = client.post(f"{API}/orders/checkout", headers=parent_h, json=body).json()
    client.get(f"{API}{r['checkout_url'].split('/api/v1')[1]}?redirect=false")
    report = client.get(f"{API}/reports/students/{child.id}", headers=parent_h).json()
    assert report["courses"][0]["total_lessons"] == 2
    # phụ huynh khác không xem được
    _, other_h = make_user(Role.PARENT)
    assert client.get(f"{API}/reports/students/{child.id}", headers=other_h).status_code == 403


def _new_order(client, make_user, course_id, provider="mock"):
    _, h = make_user(Role.STUDENT)
    r = client.post(f"{API}/orders/checkout", headers=h, json={"course_ids": [course_id], "provider": provider})
    return r.json()["order"], h


def _txn(db, order_id):
    db.expire_all()
    return db.query(PaymentTransaction).filter_by(order_id=order_id).one()


def test_payos_webhook_signature(client, db, make_user, published_course):
    order, h = _new_order(client, make_user, published_course["course"]["id"])
    txn = _txn(db, order["id"])
    data = {"orderCode": int(txn.ref_code), "amount": txn.amount, "description": "TN1", "accountNumber": "123",
            "reference": "FT123", "transactionDateTime": "2026-12-09 10:00:00", "currency": "VND",
            "paymentLinkId": "abc", "code": "00", "desc": "success", "counterAccountName": None}
    body = {"code": "00", "desc": "success", "success": True, "data": data,
            "signature": PayOS.data_signature(data, settings.PAYOS_CHECKSUM_KEY)}
    bad = {**body, "signature": "0" * 64}
    assert client.post(f"{API}/payments/payos/webhook", json=bad).status_code == 400
    assert client.get(f"{API}/orders/{order['code']}?sync=false", headers=h).json()["status"] == "pending"
    assert client.post(f"{API}/payments/payos/webhook", json=body).json() == {"success": True}
    assert client.get(f"{API}/orders/{order['code']}?sync=false", headers=h).json()["status"] == "paid"
    # PayOS gửi dữ liệu thử khi đăng ký webhook
    test_data = {**data, "orderCode": 123}
    ping = {**body, "data": test_data, "signature": PayOS.data_signature(test_data, settings.PAYOS_CHECKSUM_KEY)}
    assert client.post(f"{API}/payments/payos/webhook", json=ping).status_code == 200


def test_payos_signature_matches_documented_format():
    # chữ ký tạo link = HMAC_SHA256 trên chuỗi amount&cancelUrl&description&orderCode&returnUrl (theo thứ tự a-z)
    sig = PayOS.payment_request_signature(2000, "https://x/c", "TN1", 123, "https://x/r", "k")
    raw = "amount=2000&cancelUrl=https://x/c&description=TN1&orderCode=123&returnUrl=https://x/r"
    assert sig == hmac.new(b"k", raw.encode(), hashlib.sha256).hexdigest()
    assert sig == PayOS.data_signature({"orderCode": 123, "amount": 2000, "description": "TN1",
                                        "returnUrl": "https://x/r", "cancelUrl": "https://x/c"}, "k")


def test_vnpay_ipn(client, db, make_user, published_course):
    order, h = _new_order(client, make_user, published_course["course"]["id"])
    txn = _txn(db, order["id"])
    params = {"vnp_TmnCode": "TMN01", "vnp_Amount": str(txn.amount * 100), "vnp_BankCode": "NCB",
              "vnp_OrderInfo": f"Thanh toan don hang {order['code']}", "vnp_PayDate": "20261209100000",
              "vnp_ResponseCode": "00", "vnp_TransactionStatus": "00", "vnp_TxnRef": txn.ref_code,
              "vnp_TransactionNo": "14000001"}
    hashdata = "&".join(f"{k}={urllib.parse.quote_plus(v)}" for k, v in sorted(params.items()))
    params["vnp_SecureHash"] = hmac.new(b"VNPAYSECRET", hashdata.encode(), hashlib.sha512).hexdigest()
    qs = urllib.parse.urlencode(params)
    assert client.get(f"{API}/payments/vnpay/ipn?{qs.replace('vnp_ResponseCode=00', 'vnp_ResponseCode=24')}").json()["RspCode"] == "97"
    assert client.get(f"{API}/payments/vnpay/ipn?{qs}").json() == {"RspCode": "00", "Message": "Confirm Success"}
    assert client.get(f"{API}/payments/vnpay/ipn?{qs}").json()["RspCode"] == "02"
    assert client.get(f"{API}/orders/{order['code']}?sync=false", headers=h).json()["status"] == "paid"


def test_vnpay_create_url_is_signed(db, make_user, published_course, client):
    from app.services.payments import VNPay
    order, _ = _new_order(client, make_user, published_course["course"]["id"])
    from app.models import Order
    o = db.get(Order, order["id"])
    url, _ = VNPay.create(o, _txn(db, o.id), "https://api/return", "1.2.3.4")
    params = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
    assert params["vnp_Amount"] == str(399000 * 100) and VNPay.verify(params)


def test_momo_ipn(client, db, make_user, published_course):
    order, h = _new_order(client, make_user, published_course["course"]["id"])
    txn = _txn(db, order["id"])
    p = {"partnerCode": "MOMO", "orderId": txn.ref_code, "requestId": f"{txn.ref_code}-1", "amount": txn.amount,
         "orderInfo": "x", "orderType": "momo_wallet", "transId": 2588659987, "resultCode": 0, "message": "Thành công.",
         "payType": "qr", "responseTime": 1733700000000, "extraData": ""}
    p["signature"] = MoMo.result_signature(p, settings.MOMO_ACCESS_KEY, settings.MOMO_SECRET_KEY)
    assert client.post(f"{API}/payments/momo/ipn", json={**p, "amount": 1}).status_code == 400
    assert client.post(f"{API}/payments/momo/ipn", json=p).status_code == 204
    assert client.get(f"{API}/orders/{order['code']}?sync=false", headers=h).json()["status"] == "paid"


def test_admin_manual_paid_and_refund(client, make_user, published_course):
    c = published_course
    order, h = _new_order(client, make_user, c["course"]["id"])
    r = client.post(f"{API}/admin/orders/{order['code']}/mark-paid", headers=c["admin_h"], json={"note": "CK Vietcombank"})
    assert r.json()["status"] == "paid" and r.json()["provider"] == "manual"
    assert client.get(f"{API}/lessons/{c['lesson_id']}", headers=h).status_code == 200
    client.post(f"{API}/admin/orders/{order['code']}/refund", headers=c["admin_h"], json={})
    assert client.get(f"{API}/lessons/{c['lesson_id']}", headers=h).status_code == 403
    rev = client.get(f"{API}/admin/reports/revenue", headers=c["admin_h"]).json()
    assert rev["total_revenue"] == 0  # đơn đã hoàn không tính


def test_revenue_report(client, make_user, published_course):
    c = published_course
    order, _ = _new_order(client, make_user, c["course"]["id"])
    client.post(f"{API}/admin/orders/{order['code']}/mark-paid", headers=c["admin_h"], json={})
    rev = client.get(f"{API}/admin/reports/revenue", headers=c["admin_h"]).json()
    assert rev["total_revenue"] == 399000 and rev["by_course"][0]["sold"] == 1 and rev["by_provider"] == {"manual": 399000}
    rep = client.get(f"{API}/reports/courses/{c['course']['id']}", headers=c["teacher_h"]).json()
    assert rep["students"] == 1 and rep["revenue"] == 399000
    assert client.get(f"{API}/admin/reports/overview", headers=c["admin_h"]).json()["paid_orders"] == 1


def test_qa_and_notifications(client, make_user, published_course):
    c = published_course
    _, h = make_user(Role.STUDENT)
    q = client.post(f"{API}/lessons/{c['preview_id']}/comments", headers=h, json={"content": "Em chưa hiểu bước 2"}).json()
    client.post(f"{API}/lessons/{c['preview_id']}/comments", headers=c["teacher_h"], json={"content": "Thầy giải thích...", "parent_id": q["id"]})
    page = client.get(f"{API}/lessons/{c['preview_id']}/comments", headers=h).json()
    assert page["items"][0]["replies"][0]["content"].startswith("Thầy")
    assert client.get(f"{API}/notifications/unread-count", headers=h).json()["count"] == 1
    client.post(f"{API}/notifications/read-all", headers=h)
    assert client.get(f"{API}/notifications/unread-count", headers=h).json()["count"] == 0
