"""Resource and file models."""

from sqlalchemy import Boolean, Column, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from backend.models.base import Base, TimestampMixin, UUIDMixin
from backend.models.enums import ResourceStatus, ScanStatus


class ResourceCategory(Base, UUIDMixin, TimestampMixin):
    """Category for resources (global or university-specific)."""

    __tablename__ = "resource_categories"

    name = Column(String(100), nullable=False)
    slug = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=True)
    university_id = Column(UUID(as_uuid=True), ForeignKey("universities.id"), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    university = relationship("University")
    resources = relationship("Resource", back_populates="category")


class Resource(Base, UUIDMixin, TimestampMixin):
    """Approved resource uploaded by contributors."""

    __tablename__ = "resources"

    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    course_id = Column(UUID(as_uuid=True), ForeignKey("courses.id"), nullable=False)
    university_id = Column(UUID(as_uuid=True), ForeignKey("universities.id"), nullable=False)
    category_id = Column(UUID(as_uuid=True), ForeignKey("resource_categories.id"), nullable=True)
    chapter_id = Column(UUID(as_uuid=True), ForeignKey("chapters.id"), nullable=True)
    uploader_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    topic = Column(String(255), nullable=True)
    copyright_attestation = Column(Boolean, default=False, nullable=False)
    rating_average = Column(Integer, nullable=True)
    status = Column(Enum(ResourceStatus), default=ResourceStatus.ACTIVE, nullable=False)
    download_count = Column(Integer, default=0, nullable=False)
    search_text = Column(Text, nullable=True)

    course = relationship("Course", back_populates="resources")
    university = relationship("University", back_populates="resources")
    category = relationship("ResourceCategory", back_populates="resources")
    chapter = relationship("Chapter")
    uploader = relationship("User")
    files = relationship("ResourceFile", back_populates="resource", cascade="all, delete-orphan")


class ResourceFile(Base, UUIDMixin, TimestampMixin):
    """File attached to a resource."""

    __tablename__ = "resource_files"

    resource_id = Column(UUID(as_uuid=True), ForeignKey("resources.id"), nullable=False)
    filename = Column(String(255), nullable=True)
    original_filename = Column(String(255), nullable=True)
    version = Column(Integer, default=1, nullable=False)
    storage_key = Column(String(500), nullable=False)
    content_type = Column(String(100), nullable=False)
    size_bytes = Column(Integer, nullable=False)
    checksum_sha256 = Column(String(64), nullable=True)
    is_current = Column(Boolean, default=True, nullable=False)
    scan_status = Column(Enum(ScanStatus), default=ScanStatus.PENDING, nullable=False)

    resource = relationship("Resource", back_populates="files")
