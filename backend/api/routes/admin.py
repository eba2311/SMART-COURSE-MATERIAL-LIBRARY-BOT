from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.models import Upload, User
from backend.models.enums import Role, UploadStatus
from backend.security.auth import require_staff
from backend.security.rbac import Principal
from backend.services.uploads import serialize_upload

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


class StudentStatusUpdate(BaseModel):
    is_active: bool | None = None
    is_banned: bool | None = None


@router.get("/students")
def list_students(
    q: str = "",
    university_id: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_staff),
) -> list[dict]:
    scoped = None if principal.is_super_admin else principal.university_id
    uid = university_id or scoped
    stmt = select(User).where(User.role.in_([Role.STUDENT, Role.CONTRIBUTOR])).order_by(User.created_at.desc())
    if uid:
        stmt = stmt.where(User.university_id == uid)
    if q.strip():
        like = f"%{q.strip().lower()}%"
        stmt = stmt.where((User.full_name.ilike(like)) | (User.email.ilike(like)))
    rows = db.scalars(stmt.limit(limit).offset(offset)).all()
    return [
        {
            "id": str(u.id),
            "full_name": u.full_name,
            "email": u.email,
            "telegram_id": u.telegram_id,
            "role": u.role,
            "points": u.points,
            "university_id": str(u.university_id) if u.university_id else None,
            "department_id": str(u.department_id) if u.department_id else None,
            "is_active": u.is_active,
            "is_banned": u.is_banned,
        }
        for u in rows
    ]


@router.patch("/students/{student_id}")
def update_student_status(
    student_id: str,
    payload: StudentStatusUpdate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_staff),
) -> dict:
    student = db.get(User, student_id)
    if student is None or student.role not in {Role.STUDENT, Role.CONTRIBUTOR}:
        raise HTTPException(status_code=404, detail="Student not found")
    if (
        principal.role != Role.SUPER_ADMIN
        and (principal.university_id is None or str(student.university_id) != principal.university_id)
    ):
        raise HTTPException(status_code=403, detail="Student is outside your university")
    if payload.is_active is not None:
        student.is_active = payload.is_active
    if payload.is_banned is not None:
        student.is_banned = payload.is_banned
    db.commit()
    return {
        "id": str(student.id),
        "is_active": student.is_active,
        "is_banned": student.is_banned,
    }


@router.get("/uploads")
def list_uploads(
    university_id: str | None = None,
    status: UploadStatus | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_staff),
) -> list[dict]:
    scoped = None if principal.is_super_admin else principal.university_id
    uid = university_id or scoped
    stmt = select(Upload).order_by(Upload.created_at.desc())
    if uid:
        stmt = stmt.where(Upload.university_id == uid)
    if status:
        stmt = stmt.where(Upload.status == status)
    rows = db.scalars(stmt.limit(limit).offset(offset)).all()
    return [serialize_upload(db, u) for u in rows]
