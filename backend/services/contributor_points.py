from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.accounts import AppSetting, User
from backend.models.contributions import PointLedger
from backend.models.enums import Role


def award_for_approval(db: Session, student: User, upload_id: str) -> int:
    existing = db.scalar(select(PointLedger).where(PointLedger.upload_id == upload_id))
    if existing:
        return 0
    setting = db.scalar(select(AppSetting).where(AppSetting.key == "points_per_approval"))
    try:
        points = int(setting.value) if setting else 10
    except ValueError:
        points = 10
    student.points = (student.points or 0) + points
    if student.role == Role.STUDENT:
        student.role = Role.CONTRIBUTOR
    ledger = PointLedger(
        user_id=student.id,
        points=points,
        source="upload.approved",
        reference_id=upload_id,
        upload_id=upload_id,
    )
    db.add(ledger)
    db.flush()
    return points
