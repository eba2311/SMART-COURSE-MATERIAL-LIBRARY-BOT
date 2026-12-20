from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.security.auth import get_principal, require_staff
from backend.security.errors import AppError
from backend.security.rbac import Principal
from backend.services import resources as svc
from backend.services.storage import StorageService, get_storage

router = APIRouter(prefix="/api/v1", tags=["resources"])


@router.get("/courses/{course_id}/dashboard")
def course_dashboard(course_id: str, db: Session = Depends(get_db)) -> dict:
    return svc.course_dashboard(db, course_id)


@router.get("/resources/{resource_id}")
def get_resource(resource_id: str, db: Session = Depends(get_db)) -> dict:
    resource = svc.get_published(db, resource_id)
    return svc.serialize_resource(db, resource, include_file=True)


@router.post("/resources/{resource_id}/access")
def grant_access(
    resource_id: str,
    db: Session = Depends(get_db),
    principal: Principal = Depends(get_principal),
    storage: StorageService = Depends(get_storage),
) -> dict:
    if not principal.user_id:
        raise AppError("profile_required", "Create your student profile to continue.", 403)
    result = svc.grant_access(db, principal.user_id, resource_id, storage, principal)
    db.commit()
    return result


@router.post("/resources/{resource_id}/archive")
def archive_resource(
    resource_id: str,
    request: Request,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_staff),
) -> dict:
    resource = svc.archive_resource(db, principal, resource_id, request.client.host if request.client else "")
    db.commit()
    return {"id": str(resource.id), "status": resource.status}
