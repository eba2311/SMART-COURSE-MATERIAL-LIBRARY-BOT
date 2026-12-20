from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.academic import Course
from backend.models.accounts import ModeratorAssignment
from backend.models.enums import Role
from backend.security.errors import AppError


@dataclass
class Principal:
    user_id: str | None = None
    telegram_id: int | None = None
    role: Role = Role.STUDENT
    university_id: str | None = None
    is_active: bool = True

    @property
    def is_super_admin(self) -> bool:
        return self.role == Role.SUPER_ADMIN

    @property
    def is_staff(self) -> bool:
        return self.role in {Role.MODERATOR, Role.UNIVERSITY_ADMIN, Role.SUPER_ADMIN}


def assert_same_university(principal: Principal, university_id: str | None) -> None:
    if principal.is_super_admin:
        return
    if university_id is None or principal.university_id is None or principal.university_id != str(university_id):
        raise AppError("forbidden", "Forbidden for this university.", 403)


def enforce_university(principal: Principal, university_id: str | None) -> str | None:
    if principal.is_super_admin:
        return str(university_id) if university_id is not None else None
    if principal.university_id is None:
        raise AppError("forbidden", "University scope is required.", 403)
    if university_id is not None and str(university_id) != principal.university_id:
        raise AppError("forbidden", "Forbidden for this university.", 403)
    return principal.university_id


def assert_can_moderate(db: Session, principal: Principal, course: Course) -> None:
    if principal.is_super_admin:
        return
    assert_same_university(principal, str(course.university_id))
    if principal.role == Role.UNIVERSITY_ADMIN:
        return
    assignment = db.scalar(
        select(ModeratorAssignment).where(
            ModeratorAssignment.user_id == principal.user_id,
            (
                (ModeratorAssignment.course_id == course.id)
                | (ModeratorAssignment.course_id.is_(None))
            ),
            ModeratorAssignment.university_id == course.university_id,
        )
    )
    if assignment is None:
        raise AppError("forbidden", "No moderation assignment for this course.", 403)
