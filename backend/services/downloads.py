from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.activity import Download


def record_download(db: Session, user_id: str, resource_id: str) -> Download:
    item = Download(user_id=user_id, resource_id=resource_id)
    db.add(item)
    db.flush()
    return item


def list_downloads(db: Session, user_id: str):
    return db.scalars(select(Download).where(Download.user_id == user_id).order_by(Download.created_at.desc())).all()
