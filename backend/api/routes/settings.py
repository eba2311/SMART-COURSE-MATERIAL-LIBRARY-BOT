from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.security.auth import get_principal, require_staff
from backend.security.rbac import Principal, enforce_university
from backend.services.settings import read_settings, update_settings

router = APIRouter(prefix="/api/v1/settings", tags=["settings"])


class SettingsUpdate(BaseModel):
    university_id: str | None = None
    announcement: str | None = None
    uploads_enabled: bool | None = None
    points_per_approval: int | None = None


@router.get("")
def get_settings_route(university_id: str | None = None, db: Session = Depends(get_db), principal: Principal = Depends(get_principal)) -> dict:
    target = enforce_university(principal, university_id)
    scoped_principal = Principal(
        user_id=principal.user_id,
        telegram_id=principal.telegram_id,
        role=principal.role,
        university_id=target,
        is_active=principal.is_active,
    )
    return read_settings(db, scoped_principal)


@router.patch("")
def patch_settings(payload: SettingsUpdate, db: Session = Depends(get_db), principal: Principal = Depends(require_staff)) -> dict:
    result = update_settings(db, principal, payload)
    db.commit()
    return result
