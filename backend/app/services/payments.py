"""Tích hợp cổng thanh toán PayOS (QR chuyển khoản), VNPay, MoMo.

Mỗi provider có:
  - create(order, txn, ...) -> (checkout_url, extra)  tạo link thanh toán
  - hàm verify chữ ký cho webhook / IPN / return URL
"""

import hashlib
import hmac
import json
import time
import urllib.parse
from datetime import datetime, timedelta, timezone

import httpx
from fastapi import HTTPException

from app.core.config import settings
from app.models import Order, PaymentTransaction

VN_TZ = timezone(timedelta(hours=7))


def _hmac(key: str, msg: str, algo=hashlib.sha256) -> str:
    return hmac.new(key.encode("utf-8"), msg.encode("utf-8"), algo).hexdigest()


def _require(*values, name: str):
    if not all(values):
        raise HTTPException(503, f"Chưa cấu hình cổng thanh toán {name}")


# =============================================================== PayOS
class PayOS:
    name = "PayOS"

    @staticmethod
    def payment_request_signature(amount: int, cancel_url: str, description: str, order_code: int, return_url: str,
                                  key: str) -> str:
        raw = f"amount={amount}&cancelUrl={cancel_url}&description={description}&orderCode={order_code}&returnUrl={return_url}"
        return _hmac(key, raw)

    @staticmethod
    def _stringify(value) -> str:
        if value is None or value in ("null", "undefined"):
            return ""
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, list):
            return json.dumps([dict(sorted(v.items())) if isinstance(v, dict) else v for v in value],
                              separators=(",", ":"), ensure_ascii=False)
        if isinstance(value, dict):
            return json.dumps(dict(sorted(value.items())), separators=(",", ":"), ensure_ascii=False)
        return str(value)

    @classmethod
    def data_signature(cls, data: dict, key: str) -> str:
        raw = "&".join(f"{k}={cls._stringify(data[k])}" for k in sorted(data))
        return _hmac(key, raw)

    @classmethod
    def verify_webhook(cls, body: dict) -> dict | None:
        """Trả về body['data'] nếu chữ ký hợp lệ."""
        _require(settings.PAYOS_CHECKSUM_KEY, name="PayOS")
        data, signature = body.get("data"), body.get("signature")
        if not isinstance(data, dict) or not signature:
            return None
        expected = cls.data_signature(data, settings.PAYOS_CHECKSUM_KEY)
        return data if hmac.compare_digest(expected, str(signature)) else None

    @staticmethod
    def _headers() -> dict:
        return {"x-client-id": settings.PAYOS_CLIENT_ID, "x-api-key": settings.PAYOS_API_KEY}

    @classmethod
    def create(cls, order: Order, txn: PaymentTransaction, return_url: str, cancel_url: str) -> tuple[str, dict]:
        _require(settings.PAYOS_CLIENT_ID, settings.PAYOS_API_KEY, settings.PAYOS_CHECKSUM_KEY, name="PayOS")
        order_code = int(txn.ref_code)
        description = f"TN{txn.id}"[:9]  # tài khoản ngân hàng không liên kết giới hạn 9 ký tự
        body = {
            "orderCode": order_code,
            "amount": txn.amount,
            "description": description,
            "returnUrl": return_url,
            "cancelUrl": cancel_url,
            "items": [{"name": (i.title or "Sản phẩm")[:100], "quantity": 1, "price": i.price} for i in order.items],
            "expiredAt": int(order.expires_at.timestamp()) if order.expires_at else None,
            "signature": cls.payment_request_signature(txn.amount, cancel_url, description, order_code, return_url,
                                                       settings.PAYOS_CHECKSUM_KEY),
        }
        r = httpx.post(f"{settings.PAYOS_BASE_URL}/v2/payment-requests", json=body, headers=cls._headers(), timeout=30)
        res = r.json() if r.content else {}
        if res.get("code") != "00" or not res.get("data"):
            raise HTTPException(502, f"PayOS từ chối tạo link: {res.get('desc') or r.text[:200]}")
        data = res["data"]
        return data["checkoutUrl"], {"qr_code": data.get("qrCode"), "payment_link_id": data.get("paymentLinkId"),
                                     "account_number": data.get("accountNumber"), "bin": data.get("bin")}

    @classmethod
    def get_info(cls, ref_code: str) -> dict:
        _require(settings.PAYOS_CLIENT_ID, settings.PAYOS_API_KEY, name="PayOS")
        r = httpx.get(f"{settings.PAYOS_BASE_URL}/v2/payment-requests/{ref_code}", headers=cls._headers(), timeout=30)
        res = r.json() if r.content else {}
        if res.get("code") != "00":
            raise HTTPException(502, f"PayOS lỗi: {res.get('desc')}")
        return res["data"]


# =============================================================== VNPay
class VNPay:
    name = "VNPay"

    @staticmethod
    def _hash_data(params: dict) -> str:
        items = sorted((k, v) for k, v in params.items() if k.startswith("vnp_") and v not in (None, ""))
        return "&".join(f"{k}={urllib.parse.quote_plus(str(v))}" for k, v in items)

    @classmethod
    def sign(cls, params: dict, secret: str) -> str:
        return _hmac(secret, cls._hash_data(params), hashlib.sha512)

    @classmethod
    def create(cls, order: Order, txn: PaymentTransaction, return_url: str, client_ip: str,
               bank_code: str | None = None) -> tuple[str, dict]:
        _require(settings.VNPAY_TMN_CODE, settings.VNPAY_HASH_SECRET, name="VNPay")
        now = datetime.now(VN_TZ)
        expire = order.expires_at.astimezone(VN_TZ) if order.expires_at else now + timedelta(minutes=15)
        params = {
            "vnp_Version": "2.1.0",
            "vnp_Command": "pay",
            "vnp_TmnCode": settings.VNPAY_TMN_CODE,
            "vnp_Amount": txn.amount * 100,
            "vnp_CurrCode": "VND",
            "vnp_TxnRef": txn.ref_code,
            "vnp_OrderInfo": f"Thanh toan don hang {order.code}",
            "vnp_OrderType": "other",
            "vnp_Locale": "vn",
            "vnp_ReturnUrl": return_url,
            "vnp_IpAddr": client_ip or "127.0.0.1",
            "vnp_CreateDate": now.strftime("%Y%m%d%H%M%S"),
            "vnp_ExpireDate": expire.strftime("%Y%m%d%H%M%S"),
        }
        if bank_code:
            params["vnp_BankCode"] = bank_code
        query = cls._hash_data(params)
        signature = _hmac(settings.VNPAY_HASH_SECRET, query, hashlib.sha512)
        return f"{settings.VNPAY_PAYMENT_URL}?{query}&vnp_SecureHash={signature}", {}

    @classmethod
    def verify(cls, params: dict) -> bool:
        _require(settings.VNPAY_HASH_SECRET, name="VNPay")
        received = params.get("vnp_SecureHash", "")
        data = {k: v for k, v in params.items() if k not in ("vnp_SecureHash", "vnp_SecureHashType")}
        return hmac.compare_digest(cls.sign(data, settings.VNPAY_HASH_SECRET).lower(), str(received).lower())

    @staticmethod
    def is_success(params: dict) -> bool:
        return params.get("vnp_ResponseCode") == "00" and params.get("vnp_TransactionStatus") == "00"


# =============================================================== MoMo
class MoMo:
    name = "MoMo"
    IPN_FIELDS = ("accessKey", "amount", "extraData", "message", "orderId", "orderInfo", "orderType",
                  "partnerCode", "payType", "requestId", "responseTime", "resultCode", "transId")

    @staticmethod
    def create_signature(p: dict, access_key: str, secret: str) -> str:
        raw = (f"accessKey={access_key}&amount={p['amount']}&extraData={p['extraData']}&ipnUrl={p['ipnUrl']}"
               f"&orderId={p['orderId']}&orderInfo={p['orderInfo']}&partnerCode={p['partnerCode']}"
               f"&redirectUrl={p['redirectUrl']}&requestId={p['requestId']}&requestType={p['requestType']}")
        return _hmac(secret, raw)

    @classmethod
    def result_signature(cls, p: dict, access_key: str, secret: str) -> str:
        values = {**{k: p.get(k, "") for k in cls.IPN_FIELDS}, "accessKey": access_key}
        raw = "&".join(f"{k}={'' if values[k] is None else values[k]}" for k in cls.IPN_FIELDS)
        return _hmac(secret, raw)

    @classmethod
    def verify(cls, p: dict) -> bool:
        _require(settings.MOMO_ACCESS_KEY, settings.MOMO_SECRET_KEY, name="MoMo")
        expected = cls.result_signature(p, settings.MOMO_ACCESS_KEY, settings.MOMO_SECRET_KEY)
        return hmac.compare_digest(expected, str(p.get("signature", "")))

    @classmethod
    def create(cls, order: Order, txn: PaymentTransaction, redirect_url: str, ipn_url: str) -> tuple[str, dict]:
        _require(settings.MOMO_PARTNER_CODE, settings.MOMO_ACCESS_KEY, settings.MOMO_SECRET_KEY, name="MoMo")
        payload = {
            "partnerCode": settings.MOMO_PARTNER_CODE,
            "requestId": f"{txn.ref_code}-{int(time.time())}",
            "amount": txn.amount,
            "orderId": txn.ref_code,
            "orderInfo": f"Thanh toan don hang {order.code}",
            "redirectUrl": redirect_url,
            "ipnUrl": ipn_url,
            "requestType": settings.MOMO_REQUEST_TYPE,
            "extraData": "",
            "lang": "vi",
        }
        payload["signature"] = cls.create_signature(payload, settings.MOMO_ACCESS_KEY, settings.MOMO_SECRET_KEY)
        r = httpx.post(f"{settings.MOMO_ENDPOINT}/v2/gateway/api/create", json=payload, timeout=35)
        res = r.json() if r.content else {}
        if res.get("resultCode") != 0 or not res.get("payUrl"):
            raise HTTPException(502, f"MoMo từ chối tạo giao dịch: {res.get('message') or r.text[:200]}")
        return res["payUrl"], {"deeplink": res.get("deeplink"), "qr_code_url": res.get("qrCodeUrl")}
