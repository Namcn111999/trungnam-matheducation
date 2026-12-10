from datetime import timedelta

import pytest

from app.core.database import utcnow
from app.models import Order, PaymentSettings
from app.models.enums import Role
from app.services.vietqr import MEMO_ALPHABET, build_payload, crc16_ccitt, extract_memo

KEY = {"Authorization": "Apikey test-bank-key"}


@pytest.fixture(autouse=True)
def bank_key(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "BANK_WEBHOOK_API_KEY", "test-bank-key")


@pytest.fixture()
def bank_ready(client, published_course):
    r = client.put("/api/v1/admin/payment-settings/account", headers=published_course["admin_h"], json={
        "bank_bin": "970436", "bank_name": "Vietcombank", "account_no": "1234567890", "account_name": "Nguyen Trung Nam"})
    assert r.status_code == 200, r.text
    assert r.json()["configured"] and r.json()["account_name"] == "NGUYEN TRUNG NAM"
    return published_course


def checkout(client, make_user, course_id):
    _, h = make_user(Role.STUDENT)
    r = client.post("/api/v1/orders/checkout", headers=h, json={"course_ids": [course_id], "provider": "vietqr"})
    assert r.status_code == 201, r.text
    return r.json(), h


def sepay(txn_id, amount, content, transfer="in", account="1234567890"):
    return {"id": txn_id, "gateway": "Vietcombank", "transactionDate": "2026-12-11 10:15:00",
            "accountNumber": account, "content": content, "transferType": transfer,
            "transferAmount": amount, "referenceCode": f"FT{txn_id}"}


def test_crc_and_payload():
    assert crc16_ccitt("123456789") == "29B1"  # giá trị kiểm chuẩn CRC-16/CCITT-FALSE
    p = build_payload("970436", "1234567890", 399000, "TNM26ABCDE")
    assert p.startswith("000201010212") and "0006970436" in p and "5406399000" in p and "0810TNM26ABCDE" in p
    assert p[-4:] == crc16_ccitt(p[:-4])


def test_extract_memo_tolerates_bank_noise():
    assert extract_memo("MBVCB.123.tnm 26-k7q2m.CT tu 0123", "TNM") == "TNM26K7Q2M"
    assert extract_memo("chuyen tien hoc", "TNM") is None
    assert not set("01OIL") & set(MEMO_ALPHABET)


def test_checkout_requires_config(client, published_course, make_user):
    _, h = make_user(Role.STUDENT)
    r = client.post("/api/v1/orders/checkout", headers=h, json={"course_ids": [published_course["course"]["id"]]})
    assert r.status_code == 503


def test_auto_match_enrolls(client, make_user, bank_ready):
    cid = bank_ready["course"]["id"]
    out, h = checkout(client, make_user, cid)
    extra = out["extra"]
    assert extra["amount"] == 399000 and extra["memo"].startswith("TNM") and extra["qr_payload"].endswith(
        crc16_ccitt(extra["qr_payload"][:-4]))
    # sai khoá
    assert client.post("/api/v1/payments/bank/webhook", json=sepay(1, 399000, extra["memo"])).status_code == 401
    r = client.post("/api/v1/payments/bank/webhook", headers=KEY,
                    json=sepay(1, 399000, f"IBFT {extra['memo'].lower()} thanh toan"))
    assert r.json()["processed"][0]["status"] == "matched"
    # gọi lặp: không tạo thêm bản ghi
    r2 = client.post("/api/v1/payments/bank/webhook", headers=KEY, json=sepay(1, 399000, extra["memo"]))
    assert r2.json()["processed"][0]["id"] == r.json()["processed"][0]["id"]
    order = client.get(f"/api/v1/orders/{out['order']['code']}", headers=h).json()
    assert order["status"] == "paid" and order["provider"] == "vietqr"
    assert client.get(f"/api/v1/lessons/{bank_ready['lesson_id']}", headers=h).status_code == 200


def test_underpaid_goes_to_review_then_admin_assigns(client, make_user, bank_ready):
    out, h = checkout(client, make_user, bank_ready["course"]["id"])
    admin_h = bank_ready["admin_h"]
    r = client.post("/api/v1/payments/bank/webhook", headers=KEY, json=sepay(2, 300000, out["extra"]["memo"]))
    assert r.json()["processed"][0]["status"] == "needs_review"
    queue = client.get("/api/v1/admin/bank-transactions?status=needs_review", headers=admin_h).json()
    assert queue["total"] == 1 and "Thiếu" in queue["items"][0]["reason"]
    txn_id = queue["items"][0]["id"]
    r = client.post(f"/api/v1/admin/bank-transactions/{txn_id}/assign", headers=admin_h,
                    json={"order_code": out["order"]["code"], "note": "Khách bù tiền mặt"})
    assert r.status_code == 200 and r.json()["status"] == "resolved"
    assert client.get(f"/api/v1/orders/{out['order']['code']}", headers=h).json()["status"] == "paid"
    logs = client.get("/api/v1/admin/audit-logs?action=bank_txn", headers=admin_h).json()
    assert logs["items"][0]["action"] == "bank_txn.assign"
    # không gán lại được
    assert client.post(f"/api/v1/admin/bank-transactions/{txn_id}/assign", headers=admin_h,
                       json={"order_code": out["order"]["code"]}).status_code == 400


def test_expired_order_still_enrolled_and_duplicate_flagged(client, db, make_user, bank_ready):
    out, h = checkout(client, make_user, bank_ready["course"]["id"])
    order = db.query(Order).filter_by(code=out["order"]["code"]).one()
    order.expires_at = utcnow() - timedelta(hours=1)
    db.commit()
    client.post("/api/v1/admin/orders/expire-stale", headers=bank_ready["admin_h"])
    r = client.post("/api/v1/payments/bank/webhook", headers=KEY, json=sepay(3, 399000, out["extra"]["memo"]))
    assert r.json()["processed"][0]["status"] == "matched"
    assert client.get(f"/api/v1/orders/{out['order']['code']}", headers=h).json()["status"] == "paid"
    r = client.post("/api/v1/payments/bank/webhook", headers=KEY, json=sepay(4, 399000, out["extra"]["memo"]))
    assert r.json()["processed"][0]["status"] == "needs_review"


def test_ignores_outgoing_and_other_accounts(client, bank_ready):
    r = client.post("/api/v1/payments/bank/webhook", headers=KEY, json=sepay(5, 50000, "phi", transfer="out"))
    assert r.json()["processed"][0]["status"] == "ignored"
    r = client.post("/api/v1/payments/bank/webhook", headers=KEY, json=sepay(6, 50000, "x", account="999"))
    assert r.json()["processed"][0]["status"] == "ignored"


def test_casso_format(client, make_user, bank_ready):
    out, _ = checkout(client, make_user, bank_ready["course"]["id"])
    body = {"error": 0, "data": [{"id": 77, "tid": "TF1", "description": out["extra"]["memo"], "amount": 399000,
                                  "when": "2026-12-11 10:00:00", "bankSubAccId": "1234567890"}]}
    r = client.post("/api/v1/payments/bank/webhook", headers={"Secure-Token": "test-bank-key"}, json=body)
    assert r.json()["processed"][0]["status"] == "matched"


def test_account_change_is_delayed(client, db, bank_ready):
    admin_h = bank_ready["admin_h"]
    r = client.put("/api/v1/admin/payment-settings/account", headers=admin_h, json={
        "bank_bin": "970422", "bank_name": "MB", "account_no": "000111222", "account_name": "Ke Gian"})
    body = r.json()
    assert body["account_no"] == "1234567890" and body["pending_change"]["account_no"] == "000111222"
    # quá thời gian chờ → có hiệu lực
    ps = db.get(PaymentSettings, 1)
    ps.pending_effective_at = utcnow() - timedelta(minutes=1)
    db.commit()
    assert client.get("/api/v1/admin/payment-settings", headers=admin_h).json()["account_no"] == "000111222"


def test_cancel_pending_change(client, bank_ready):
    admin_h = bank_ready["admin_h"]
    client.put("/api/v1/admin/payment-settings/account", headers=admin_h, json={
        "bank_bin": "970422", "bank_name": "MB", "account_no": "000111222", "account_name": "X Y"})
    r = client.delete("/api/v1/admin/payment-settings/account/pending", headers=admin_h)
    assert r.json()["pending_change"] is None and r.json()["account_no"] == "1234567890"
