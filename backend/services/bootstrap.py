"""Bootstrap service to initialize database with required data."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.models.accounts import User
from backend.models.enums import Role
from backend.models.resources import ResourceCategory
from backend.security.passwords import hash_password

# Default global categories
GLOBAL_CATEGORIES: list[dict] = [
    {"slug": "lecture-notes", "name": "Lecture Notes", "description": "Notes from lectures"},
    {"slug": "assignments", "name": "Assignments", "description": "Assignment solutions"},
    {"slug": "past-papers", "name": "Past Papers", "description": "Previous examination papers"},
    {"slug": "textbooks", "name": "Textbooks", "description": "Textbook materials"},
    {"slug": "ppt-presentations", "name": "PPT / Presentation", "description": "PowerPoint and presentation materials"},
    {"slug": "exam", "name": "Exam", "description": "Examination questions and solutions"},
]


def ensure_categories(session: Session) -> None:
    """Ensure global resource categories exist."""
    for cat_data in GLOBAL_CATEGORIES:
        existing = session.scalar(
            ResourceCategory.__table__.select().where(
                ResourceCategory.university_id.is_(None),
                ResourceCategory.slug == cat_data["slug"],
            )
        )
        if existing is None:
            existing = session.scalar(
                ResourceCategory.__table__.select().where(
                    ResourceCategory.university_id.is_(None),
                    ResourceCategory.name == cat_data["name"],
                )
            )
        if not existing:
            category = ResourceCategory(**cat_data, university_id=None)
            session.add(category)


def bootstrap(session: Session) -> None:
    """Initialize the database with required data."""
    ensure_categories(session)
    settings = get_settings()
    if settings.superadmin_email and settings.superadmin_password:
        existing = session.scalar(select(User).where(User.email == settings.superadmin_email.lower()))
        if not existing:
            session.add(User(
                email=settings.superadmin_email.lower(),
                full_name="System Administrator",
                password_hash=hash_password(settings.superadmin_password),
                role=Role.SUPER_ADMIN,
                is_active=True,
            ))
