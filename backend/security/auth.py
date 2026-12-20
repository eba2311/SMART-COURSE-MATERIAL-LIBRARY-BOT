from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.models import User
from backend.models.enums import Role
from backend.security.rbac import Principal
from backend.security.tokens import decode_access_token

bearer = HTTPBearer(auto_error=False)


def _get_user_by_id(db: Session, user_id: str | None) -> User | None:
    if not user_id:
        return None
    target = str(user_id)
    for user in db.scalars(select(User)).all():
        if str(user.id) == target:
            return user
    return None


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if creds is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    payload = decode_access_token(creds.credentials)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")
    user = _get_user_by_id(db, user_id)
    if user is None or not user.is_active or user.is_banned:
        raise HTTPException(status_code=401, detail="Account not available")
    return user


def get_principal(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
    x_telegram_id: str | None = Header(default=None, alias="X-Telegram-Id"),
) -> Principal:
    if creds is not None:
        payload = decode_access_token(creds.credentials)
        user = _get_user_by_id(db, payload.get("sub"))
        if user is None or not user.is_active or user.is_banned:
            raise HTTPException(status_code=401, detail="Account not available")
        return Principal(
            user_id=str(user.id),
            telegram_id=user.telegram_id,
            role=Role(user.role),
            university_id=str(user.university_id) if user.university_id else None,
            is_active=user.is_active,
        )

    if x_telegram_id:
        try:
            tg_id = int(x_telegram_id)
        except ValueError as exc:
            raise HTTPException(status_code=401, detail="Invalid Telegram identity") from exc
        user = db.scalar(select(User).where(User.telegram_id == tg_id))
        if user is None:
            return Principal(telegram_id=tg_id, role=Role.STUDENT, university_id=None, is_active=True)
        if not user.is_active or user.is_banned:
            raise HTTPException(status_code=403, detail="Account is not active")
        return Principal(
            user_id=str(user.id),
            telegram_id=user.telegram_id,
            role=Role(user.role),
            university_id=str(user.university_id) if user.university_id else None,
            is_active=user.is_active,
        )

    raise HTTPException(status_code=401, detail="Authentication required")


def require_staff(principal: Principal = Depends(get_principal)) -> Principal:
    if principal.role not in {Role.MODERATOR, Role.UNIVERSITY_ADMIN, Role.SUPER_ADMIN}:
        raise HTTPException(status_code=403, detail="Staff access required")
    return principal


def require_roles(*roles: Role):
    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_user

    return dependency
