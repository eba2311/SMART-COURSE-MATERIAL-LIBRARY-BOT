from datetime import UTC, datetime, timedelta

from jose import JWTError, jwt

from backend.config import get_settings
from backend.security.errors import AppError


def utcnow() -> datetime:
    return datetime.now(UTC)


def create_access_token(user_id: str, role: str, university_id: str | None) -> str:
    settings = get_settings()
    role_value = getattr(role, "value", role)
    if isinstance(role_value, str) and role_value.startswith("Role."):
        role_value = role_value.split(".", 1)[1].lower()
    payload = {
        "sub": user_id,
        "role": role_value,
        "university_id": university_id,
        "exp": utcnow() + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def decode_access_token(token: str) -> dict:
    try:
        return jwt.decode(token, get_settings().secret_key, algorithms=["HS256"])
    except JWTError as exc:
        raise AppError("invalid_token", "Invalid or expired access token.", 401) from exc


def sign_file_token(key: str, filename: str) -> str:
    now = utcnow()
    expires = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    payload = {"key": key, "filename": filename, "exp": expires}
    return jwt.encode(payload, get_settings().secret_key, algorithm="HS256")


def decode_file_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, get_settings().secret_key, algorithms=["HS256"])
        if not payload.get("key"):
            raise JWTError("missing key")
        return payload
    except JWTError as exc:
        raise AppError("invalid_file_token", "This download link is invalid.", 401) from exc
