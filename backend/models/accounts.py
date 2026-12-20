"""User and authentication models."""

from sqlalchemy import (
    Boolean,
    Column,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from backend.models.base import Base, TimestampMixin, UUIDMixin
from backend.models.enums import Role


class User(Base, UUIDMixin, TimestampMixin):
    """User account."""

    __tablename__ = "users"

    telegram_id = Column(Integer, unique=True, nullable=True, index=True)
    email = Column(String(255), unique=True, nullable=True, index=True)
    password_hash = Column(String(255), nullable=True)
    full_name = Column(String(255), nullable=True)
    role = Column(Enum(Role), default=Role.STUDENT, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_banned = Column(Boolean, default=False, nullable=False)
    points = Column(Integer, default=0, nullable=False)
    department_id = Column(UUID(as_uuid=True), ForeignKey("departments.id"), nullable=True)
    academic_year_id = Column(UUID(as_uuid=True), ForeignKey("academic_years.id"), nullable=True)
    semester_id = Column(UUID(as_uuid=True), ForeignKey("semesters.id"), nullable=True)
    notify_uploads = Column(Boolean, default=True, nullable=False)
    notify_requests = Column(Boolean, default=True, nullable=False)
    notify_moderation = Column(Boolean, default=True, nullable=False)
    university_id = Column(UUID(as_uuid=True), ForeignKey("universities.id"), nullable=True)

    university = relationship("University", back_populates="users")
    uploads = relationship("Upload", foreign_keys="Upload.uploader_id", back_populates="uploader")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    moderator_assignments = relationship("ModeratorAssignment", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<User {self.id} role={self.role.value}>"


class ModeratorAssignment(Base, UUIDMixin, TimestampMixin):
    """Assigns a moderator to a university or course."""

    __tablename__ = "moderator_assignments"
    __table_args__ = (
        UniqueConstraint("user_id", "course_id", name="uq_moderator_course"),
        UniqueConstraint("user_id", "university_id", "course_id", name="uq_moderator_uni_course"),
    )

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    university_id = Column(UUID(as_uuid=True), ForeignKey("universities.id"), nullable=True)
    course_id = Column(UUID(as_uuid=True), ForeignKey("courses.id"), nullable=True)

    user = relationship("User", back_populates="moderator_assignments")
    university = relationship("University")
    course = relationship("Course")


class AppSetting(Base, UUIDMixin, TimestampMixin):
    """Application settings."""

    __tablename__ = "app_settings"

    key = Column(String(100), unique=True, nullable=False)
    value = Column(Text, nullable=False)


class AuditLog(Base, UUIDMixin, TimestampMixin):
    """Immutable administrative action record."""

    __tablename__ = "audit_logs"

    actor_user_id = Column(String(64), nullable=True)
    university_id = Column(UUID(as_uuid=True), nullable=True)
    action = Column(String(100), nullable=False)
    entity_type = Column(String(100), nullable=False)
    entity_id = Column(String(64), nullable=True)
    metadata_json = Column(Text, nullable=True)
    ip_address = Column(String(64), nullable=True)
