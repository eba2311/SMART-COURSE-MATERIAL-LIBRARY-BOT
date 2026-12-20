from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.models import User
from backend.models.enums import Role
from backend.schemas.auth import AdminCreateRequest, AdminLoginRequest, TokenResponse
from backend.security.auth import get_current_user
from backend.security.passwords import hash_password, verify_password
from backend.security.tokens import create_access_token

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: AdminLoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if user is None or not user.password_hash or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_active or user.is_banned:
        raise HTTPException(status_code=403, detail="Account is not active")
    if user.role not in {Role.MODERATOR, Role.UNIVERSITY_ADMIN, Role.SUPER_ADMIN}:
        raise HTTPException(status_code=403, detail="Dashboard access required")
    token = create_access_token(str(user.id), user.role.value, str(user.university_id) if user.university_id else None)
    return TokenResponse(access_token=token)


@router.get("/me")
def me(current_user: User = Depends(get_current_user)) -> dict:
    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role,
        "university_id": str(current_user.university_id) if current_user.university_id else None,
    }


@router.post("/admins")
def create_admin(
    payload: AdminCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    if current_user.role not in {Role.SUPER_ADMIN, Role.UNIVERSITY_ADMIN}:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    role = Role(payload.role)
    if role not in {Role.MODERATOR, Role.UNIVERSITY_ADMIN}:
        raise HTTPException(status_code=400, detail="Only moderator or university_admin can be created")
    if (
        current_user.role == Role.UNIVERSITY_ADMIN
        and (role != Role.MODERATOR or str(payload.university_id) != str(current_user.university_id))
    ):
        raise HTTPException(status_code=403, detail="University admins can only create moderators in their university")
    exists = db.scalar(select(User).where(User.email == payload.email.lower()))
    if exists:
        raise HTTPException(status_code=409, detail="Email already exists")
    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=role,
        university_id=payload.university_id,
        is_active=True,
    )
    db.add(user)
    db.commit()
    return {"id": str(user.id), "email": user.email, "role": user.role}
