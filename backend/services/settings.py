from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.accounts import AppSetting
from backend.models.enums import Role
from backend.security.errors import AppError
from backend.security.rbac import Principal, assert_same_university

DEFAULTS = {
    "announcement": "",
    "uploads_enabled": "true",
    "points_per_approval": "10",
}


def get_value(db: Session, key: str, university_id: str | None = None):
    setting_key = f"{university_id}:{key}" if university_id else key
    item = db.scalar(select(AppSetting).where(AppSetting.key == setting_key))
    if item:
        value = item.value
    else:
        item = db.scalar(select(AppSetting).where(AppSetting.key == key))
        value = item.value if item else DEFAULTS.get(key, "")
    if key in {"uploads_enabled"}:
        return str(value).lower() == "true"
    if key == "points_per_approval":
        try:
            return int(value)
        except (TypeError, ValueError):
            return 5
    return str(value)


def uploads_enabled(db: Session, university_id: str | None = None) -> bool:
    return bool(get_value(db, "uploads_enabled", university_id))


def read_settings(db: Session, principal: Principal) -> dict:
    university_id = principal.university_id if principal.role != Role.SUPER_ADMIN else None
    return {
        "announcement": get_value(db, "announcement", university_id),
        "uploads_enabled": uploads_enabled(db, university_id),
        "points_per_approval": get_value(db, "points_per_approval", university_id),
        "university_id": university_id,
    }


def update_settings(db: Session, principal: Principal, payload) -> dict:
    university_id = getattr(payload, "university_id", None)
    if principal.role == Role.SUPER_ADMIN:
        target = university_id
    else:
        assert_same_university(principal, university_id)
        target = principal.university_id
    if getattr(payload, "points_per_approval", None) is not None and principal.role != Role.SUPER_ADMIN:
        raise AppError("forbidden", "Only super admins can change points.", 403)
    for key in ("announcement", "uploads_enabled", "points_per_approval"):
        value = getattr(payload, key)
        if value is None:
            continue
        setting_key = f"{target}:{key}" if target else key
        item = db.scalar(select(AppSetting).where(AppSetting.key == setting_key))
        if item is None:
            item = AppSetting(key=setting_key, value=str(value).lower() if isinstance(value, bool) else str(value))
            db.add(item)
        else:
            item.value = str(value).lower() if isinstance(value, bool) else str(value)
    db.flush()
    return read_settings(db, principal)
