from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.schemas.resources import UploadDecisionRequest
from backend.security.auth import require_staff
from backend.security.rbac import Principal
from backend.services.moderation import approve_upload, list_queue, reject_upload
from backend.services.storage import StorageService, get_storage
from backend.services.uploads import serialize_upload

router = APIRouter(prefix="/api/v1/moderation", tags=["moderation"])


@router.get("/queue")
def queue(university_id: str | None = None, db: Session = Depends(get_db), principal: Principal = Depends(require_staff)) -> list[dict]:
    return [serialize_upload(db, item) for item in list_queue(db, principal, university_id)]


@router.post("/uploads/{upload_id}/approve")
def approve(
    upload_id: str,
    request: Request,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_staff),
    storage: StorageService = Depends(get_storage),
) -> dict:
    result = approve_upload(db, principal, upload_id, storage)
    db.commit()
    return result


@router.post("/uploads/{upload_id}/reject")
def reject(
    upload_id: str,
    payload: UploadDecisionRequest,
    request: Request,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_staff),
    storage: StorageService = Depends(get_storage),
) -> dict:
    result = reject_upload(db, principal, upload_id, payload.reason, storage)
    db.commit()
    return result
