from sqlalchemy.orm import Session

from app.models import Notification


def notify(db: Session, user_id: int, type_: str, title: str, body: str | None = None, link: str | None = None) -> None:
    """Thêm thông báo vào phiên DB hiện tại (người gọi tự commit)."""
    db.add(Notification(user_id=user_id, type=type_, title=title, body=body, link=link))
