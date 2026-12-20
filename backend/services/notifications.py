import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.accounts import User
from backend.models.activity import Notification
from backend.security.errors import AppError
from backend.utils import utcnow


def notify(db: Session, user: User, *, kind: str, title: str, body: str = "",
           payload: dict | None = None, preference: str | None = None):
    if not user.is_active:
        return None
    if preference == "uploads" and not user.notify_uploads:
        return None
    if preference == "requests" and not user.notify_requests:
        return None
    if preference == "moderation" and not user.notify_moderation:
        return None
    item = Notification(
        user_id=user.id,
        kind=kind,
        notification_type=kind,
        title=title,
        body=body,
        payload= json.dumps(payload or {}),
        payload_json=json.dumps(payload or {}),
    )
    db.add(item)
    db.flush()
    return item


def list_notifications(db: Session, user_id: str):
    stmt = select(Notification).where(Notification.user_id == user_id).order_by(Notification.created_at.desc())
    items = db.scalars(stmt).all()
    return [
        {
            "id": str(item.id),
            "kind": item.kind or item.notification_type,
            "title": item.title,
            "body": item.body,
            "payload": item.payload_json or item.payload,
            "read_at": item.read_at.isoformat() if item.read_at else None,
        }
        for item in items
    ]


def mark_read(db: Session, user_id: str, notification_id: str) -> dict:
    item = db.get(Notification, notification_id)
    if item is None or str(item.user_id) != str(user_id):
        raise AppError("not_found", "Notification not found.", 404)
    item.read_at = utcnow()
    db.flush()
    return {
        "id": str(item.id),
        "read_at": item.read_at.isoformat() if item.read_at else None,
    }
