from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.security.auth import get_principal
from backend.security.rbac import Principal
from backend.services.notifications import list_notifications, mark_read

router = APIRouter(prefix="/api/v1/notifications", tags=["notifications"])


@router.get("")
def list_my_notifications(db: Session = Depends(get_db), principal: Principal = Depends(get_principal)) -> list[dict]:
    if not principal.user_id:
        return []
    return list_notifications(db, principal.user_id)


@router.post("/{notification_id}/read")
def read_notification(notification_id: str, db: Session = Depends(get_db), principal: Principal = Depends(get_principal)) -> dict:
    if not principal.user_id:
        return {"ok": False}
    result = mark_read(db, principal.user_id, notification_id)
    db.commit()
    return result
