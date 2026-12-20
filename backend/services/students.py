from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models.academic import (
    AcademicYear,
    Course,
    Department,
    Semester,
    University,
)
from backend.models.accounts import User
from backend.models.activity import Download, Notification
from backend.models.enums import Role
from backend.security.errors import AppError
from backend.security.rbac import Principal


def _get(db: Session, model, entity_id: str, label: str):
    item = db.get(model, entity_id)
    if item is None:
        raise AppError("not_found", f"{label} not found.", 404)
    return item


def register_student(db: Session, principal: Principal, payload) -> User:
    if principal.telegram_id is None:
        raise AppError("unauthorized", "Telegram identity is required.", 401)
    if principal.telegram_id != payload.telegram_id:
        raise AppError("forbidden", "Telegram identity does not match.", 403)

    university = _get(db, University, payload.university_id, "University")
    department = _get(db, Department, payload.department_id, "Department")
    year = _get(db, AcademicYear, payload.academic_year_id, "Academic year")
    semester = _get(db, Semester, payload.semester_id, "Semester")
    if str(department.university_id) != str(university.id):
        raise AppError("validation_error", "Department belongs to a different university.", 422)
    if str(year.university_id) != str(university.id) or str(year.department_id) != str(department.id):
        raise AppError("validation_error", "Academic year does not belong to this profile.", 422)
    if str(semester.university_id) != str(university.id):
        raise AppError("validation_error", "Semester belongs to a different university.", 422)
    if semester.academic_year_id and str(semester.academic_year_id) != str(year.id):
        raise AppError("validation_error", "Semester does not belong to this academic year.", 422)

    user = db.scalar(select(User).where(User.telegram_id == payload.telegram_id))
    if user is None:
        user = User(telegram_id=payload.telegram_id, role=Role.STUDENT)
        db.add(user)
    user.full_name = payload.full_name
    user.university_id = university.id
    user.department_id = department.id
    user.academic_year_id = year.id
    user.semester_id = semester.id
    user.is_active = True
    db.flush()
    return user


def get_student_for_principal(db: Session, principal: Principal) -> User:
    if principal.user_id:
        user = db.get(User, principal.user_id)
    elif principal.telegram_id is not None:
        user = db.scalar(select(User).where(User.telegram_id == principal.telegram_id))
    else:
        user = None
    if user is None:
        raise AppError("not_found", "Student profile not found.", 404)
    return user


def update_student(db: Session, principal: Principal, payload) -> User:
    user = get_student_for_principal(db, principal)
    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.semester_id is not None:
        semester = _get(db, Semester, payload.semester_id, "Semester")
        if user.university_id and str(semester.university_id) != str(user.university_id):
            raise AppError("validation_error", "Semester belongs to a different university.", 422)
        user.semester_id = semester.id
    if payload.notify_uploads is not None:
        user.notify_uploads = payload.notify_uploads
    if payload.notify_requests is not None:
        user.notify_requests = payload.notify_requests
    if payload.notify_moderation is not None:
        user.notify_moderation = payload.notify_moderation
    db.flush()
    return user


def profile_payload(db: Session, user: User) -> dict:
    university = db.get(University, user.university_id) if user.university_id else None
    department = db.get(Department, user.department_id) if user.department_id else None
    return {
        "id": str(user.id),
        "telegram_id": user.telegram_id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role.value if hasattr(user.role, "value") else str(user.role),
        "points": user.points,
        "university_id": str(user.university_id) if user.university_id else None,
        "department_id": str(user.department_id) if user.department_id else None,
        "academic_year_id": str(user.academic_year_id) if user.academic_year_id else None,
        "semester_id": str(user.semester_id) if user.semester_id else None,
        "university_name": university.name if university else None,
        "department_name": department.name if department else None,
        "notify_uploads": user.notify_uploads,
        "notify_requests": user.notify_requests,
        "notify_moderation": user.notify_moderation,
        "is_active": user.is_active,
        "is_banned": user.is_banned,
    }


def student_dashboard(db: Session, principal: Principal) -> dict:
    user = get_student_for_principal(db, principal)
    download_count = db.scalar(select(func.count()).select_from(Download).where(Download.user_id == user.id)) or 0
    unread = db.scalar(
        select(func.count()).select_from(Notification).where(
            Notification.user_id == user.id,
            Notification.read_at.is_(None),
        )
    ) or 0
    relevant = []
    if user.semester_id:
        relevant = db.scalars(
            select(Course).where(Course.semester_id == user.semester_id, Course.is_active.is_(True))
        ).all()
    return {
        "profile": profile_payload(db, user),
        "download_count": download_count,
        "unread_notification_count": unread,
        "relevant_courses": [
            {"id": str(course.id), "code": course.code, "name": course.name}
            for course in relevant
        ],
    }
