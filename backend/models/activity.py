"""Activity tracking models: downloads, notifications, requests."""

from sqlalchemy import Column, DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from backend.models.base import Base, TimestampMixin, UUIDMixin
from backend.models.enums import RequestStatus


class Download(Base, UUIDMixin, TimestampMixin):
    """Tracks resource downloads."""

    __tablename__ = "downloads"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    resource_id = Column(UUID(as_uuid=True), ForeignKey("resources.id"), nullable=False)
    file_id = Column(UUID(as_uuid=True), ForeignKey("resource_files.id"), nullable=True)

    user = relationship("User", foreign_keys="[Download.user_id]")
    resource = relationship("Resource")


class Notification(Base, UUIDMixin, TimestampMixin):
    """User notification."""

    __tablename__ = "notifications"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    title = Column(String(255), nullable=False)
    body = Column(Text, nullable=True)
    notification_type = Column(String(50), nullable=True)
    kind = Column(String(50), nullable=True)
    payload_json = Column(Text, nullable=True)
    payload = Column(Text, nullable=True)
    read_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="notifications")


class ResourceRequest(Base, UUIDMixin, TimestampMixin):
    """Request for a resource."""

    __tablename__ = "resource_requests"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    requester_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    course_id = Column(UUID(as_uuid=True), ForeignKey("courses.id"), nullable=False)
    university_id = Column(UUID(as_uuid=True), ForeignKey("universities.id"), nullable=False)
    title = Column(String(255), nullable=False)
    normalized_title = Column(String(255), nullable=True)
    description = Column(Text, nullable=True)
    details = Column(Text, nullable=True)
    fulfilled_resource_id = Column(UUID(as_uuid=True), ForeignKey("resources.id"), nullable=True)
    duplicate_of_id = Column(UUID(as_uuid=True), ForeignKey("resource_requests.id"), nullable=True)
    status = Column(Enum(RequestStatus), default=RequestStatus.OPEN, nullable=False)

    user = relationship("User", foreign_keys="[ResourceRequest.user_id]")
    requester = relationship("User", foreign_keys="[ResourceRequest.requester_id]")
    course = relationship("Course")
    university = relationship("University")


class ProblemReport(Base, UUIDMixin, TimestampMixin):
    """Problem report submitted for a published resource."""

    __tablename__ = "problem_reports"

    resource_id = Column(UUID(as_uuid=True), ForeignKey("resources.id"), nullable=False)
    university_id = Column(UUID(as_uuid=True), ForeignKey("universities.id"), nullable=True)
    reporter_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    reason = Column(String(100), nullable=False)
    details = Column(Text, nullable=True)
    status = Column(String(20), default="open", nullable=False)

    resource = relationship("Resource")
    reporter = relationship("User")
