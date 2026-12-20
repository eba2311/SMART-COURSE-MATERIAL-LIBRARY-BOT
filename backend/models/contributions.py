"""Contribution models: uploads, moderation decisions, point ledger."""

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from backend.models.base import Base, TimestampMixin, UUIDMixin
from backend.models.enums import ScanStatus, UploadStatus


class Upload(Base, UUIDMixin, TimestampMixin):
    """Pending upload awaiting moderation."""

    __tablename__ = "uploads"

    uploader_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    contributor_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    course_id = Column(UUID(as_uuid=True), ForeignKey("courses.id"), nullable=False)
    university_id = Column(UUID(as_uuid=True), ForeignKey("universities.id"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    staging_key = Column(String(500), nullable=True)
    storage_key = Column(String(500), nullable=True)
    filename = Column(String(255), nullable=True)
    original_filename = Column(String(255), nullable=True)
    content_type = Column(String(100), nullable=False)
    size_bytes = Column(Integer, nullable=False)
    checksum_sha256 = Column(String(64), nullable=True)
    category_id = Column(UUID(as_uuid=True), ForeignKey("resource_categories.id"), nullable=True)
    chapter_id = Column(UUID(as_uuid=True), ForeignKey("chapters.id"), nullable=True)
    request_id = Column(UUID(as_uuid=True), nullable=True)
    resource_id = Column(String(64), nullable=True)
    topic = Column(String(255), nullable=True)
    copyright_attestation = Column(Boolean, default=False, nullable=False)
    validation_notes = Column(Text, nullable=True)
    malware_scan_status = Column(Enum(ScanStatus), default=ScanStatus.PENDING, nullable=False)
    status = Column(Enum(UploadStatus), default=UploadStatus.PENDING, nullable=False)
    reviewed_at = Column(DateTime, nullable=True)
    reviewed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    rejection_reason = Column(Text, nullable=True)

    uploader = relationship("User", foreign_keys=[uploader_id], back_populates="uploads")
    course = relationship("Course")
    university = relationship("University")
    reviewer = relationship("User", foreign_keys=[reviewed_by])


class ModerationDecision(Base, UUIDMixin, TimestampMixin):
    """Record of moderation decision."""

    __tablename__ = "moderation_decisions"

    upload_id = Column(UUID(as_uuid=True), ForeignKey("uploads.id"), nullable=False)
    moderator_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    decision = Column(String(20), nullable=False)
    reason = Column(Text, nullable=True)

    upload = relationship("Upload")
    moderator = relationship("User")


class PointLedger(Base, UUIDMixin, TimestampMixin):
    """Points earned by contributors."""

    __tablename__ = "point_ledger"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    points = Column(Integer, nullable=False)
    source = Column(String(50), nullable=False)
    reference_id = Column(UUID(as_uuid=True), nullable=True)
    upload_id = Column(UUID(as_uuid=True), ForeignKey("uploads.id"), nullable=True)

    user = relationship("User")
