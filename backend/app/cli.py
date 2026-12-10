"""Lệnh quản trị:
    python -m app.cli create-admin          # tạo admin từ FIRST_ADMIN_EMAIL / FIRST_ADMIN_PASSWORD
    python -m app.cli expire-orders         # chuyển đơn quá hạn sang 'expired' (chạy định kỳ bằng cron)
"""

import sys

from sqlalchemy import select

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import User
from app.models.enums import Role
from app.services.orders import expire_stale_orders


def create_admin():
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.email == settings.FIRST_ADMIN_EMAIL)):
            print("Admin đã tồn tại")
            return
        db.add(User(email=settings.FIRST_ADMIN_EMAIL, password_hash=hash_password(settings.FIRST_ADMIN_PASSWORD),
                    full_name="Quản trị viên", role=Role.ADMIN))
        db.commit()
        print(f"Đã tạo admin {settings.FIRST_ADMIN_EMAIL} — hãy đổi mật khẩu ngay sau khi đăng nhập")


def expire_orders():
    with SessionLocal() as db:
        print(f"Đã chuyển {expire_stale_orders(db)} đơn sang hết hạn")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"create-admin": create_admin, "expire-orders": expire_orders}.get(cmd, lambda: print(__doc__))()
