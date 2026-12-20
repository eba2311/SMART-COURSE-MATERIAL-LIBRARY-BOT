from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.security.auth import require_staff
from backend.security.rbac import Principal
from backend.services.analytics import overview

router = APIRouter(prefix="/api/v1/analytics", tags=["analytics"])


@router.get("/overview")
def get_overview(university_id: str | None = None, db: Session = Depends(get_db), principal: Principal = Depends(require_staff)) -> dict:
    return overview(db, principal)
