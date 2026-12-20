from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.schemas.student import StudentRegisterRequest, StudentUpdateRequest
from backend.security.auth import get_principal
from backend.security.rbac import Principal
from backend.services import students as svc

router = APIRouter(prefix="/api/v1/students", tags=["students"])


@router.post("/register")
def register(payload: StudentRegisterRequest, db: Session = Depends(get_db), principal: Principal = Depends(get_principal)) -> dict:
    user = svc.register_student(db, principal, payload)
    db.commit()
    return svc.profile_payload(db, user)


@router.get("/me")
def me(db: Session = Depends(get_db), principal: Principal = Depends(get_principal)) -> dict:
    user = svc.get_student_for_principal(db, principal)
    return svc.profile_payload(db, user)


@router.patch("/me")
def update_me(payload: StudentUpdateRequest, db: Session = Depends(get_db), principal: Principal = Depends(get_principal)) -> dict:
    user = svc.update_student(db, principal, payload)
    db.commit()
    return svc.profile_payload(db, user)


@router.delete("/me/name")
def remove_name(db: Session = Depends(get_db), principal: Principal = Depends(get_principal)) -> dict:
    user = svc.get_student_for_principal(db, principal)
    user.full_name = None
    db.commit()
    return svc.profile_payload(db, user)


@router.get("/me/dashboard")
def dashboard(db: Session = Depends(get_db), principal: Principal = Depends(get_principal)) -> dict:
    return svc.student_dashboard(db, principal)
