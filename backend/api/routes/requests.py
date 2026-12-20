from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.schemas.resources import ResourceRequestCreate
from backend.security.auth import get_principal
from backend.security.rbac import Principal
from backend.services import requests as svc

router = APIRouter(prefix="/api/v1/requests", tags=["requests"])


@router.post("")
def create_request(payload: ResourceRequestCreate, db: Session = Depends(get_db), principal: Principal = Depends(get_principal)) -> dict:
    item = svc.create_request(db, principal, payload)
    db.commit()
    return svc.serialize_request(db, item)


@router.get("")
def list_requests(
    course_id: str | None = None,
    mine: bool = False,
    university_id: str | None = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> list[dict]:
    items = svc.list_requests(
        db, principal=principal, course_id=course_id, mine=mine, university_id=university_id
    )
    return [svc.serialize_request(db, item) for item in items]


@router.post("/{request_id}/cancel")
def cancel_request(request_id: str, db: Session = Depends(get_db), principal: Principal = Depends(get_principal)) -> dict:
    item = svc.cancel_request(db, principal, request_id)
    db.commit()
    return svc.serialize_request(db, item)
