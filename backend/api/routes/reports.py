from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.models import ProblemReport, Resource
from backend.security.auth import get_principal
from backend.security.errors import AppError
from backend.security.rbac import Principal

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])


class ReportCreate(BaseModel):
    reason: str = Field(min_length=3, max_length=255)
    details: str | None = Field(default=None, max_length=2000)


@router.post("/resources/{resource_id}")
def report_resource(resource_id: str, payload: ReportCreate, db: Session = Depends(get_db), principal: Principal = Depends(get_principal)) -> dict:
    resource = db.get(Resource, resource_id)
    if resource is None:
        raise AppError("not_found", "Resource not found.", 404)
    report = ProblemReport(
        university_id=resource.university_id,
        resource_id=resource.id,
        reporter_id=principal.user_id,
        reason=payload.reason.strip(),
        details=(payload.details or "").strip() or None,
    )
    db.add(report)
    db.commit()
    return {"id": str(report.id), "status": report.status}
