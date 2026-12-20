"""Enumerations used across models."""
import enum


class Role(str, enum.Enum):
    """User roles."""

    STUDENT = "student"
    CONTRIBUTOR = "contributor"
    MODERATOR = "moderator"
    UNIVERSITY_ADMIN = "university_admin"
    SUPER_ADMIN = "super_admin"


class UploadStatus(str, enum.Enum):
    """Upload processing status."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class ResourceStatus(str, enum.Enum):
    """Resource visibility status."""

    ACTIVE = "active"
    HIDDEN = "hidden"
    PUBLISHED = "published"
    ARCHIVED = "archived"
    DRAFT = "draft"


class ScanStatus(str, enum.Enum):
    """File safety scan status."""

    PENDING = "pending"
    CLEAN = "clean"
    INFECTED = "infected"
    ERROR = "error"


class RequestStatus(str, enum.Enum):
    """Resource request status."""

    OPEN = "open"
    FULFILLED = "fulfilled"
    CLOSED = "closed"
    CANCELLED = "cancelled"
    DUPLICATE = "duplicate"
