"""SQLAlchemy models for the SCML application."""
from backend.models.academic import (
    AcademicYear,
    Chapter,
    Course,
    Department,
    Faculty,
    Semester,
    University,
)
from backend.models.accounts import AppSetting, AuditLog, ModeratorAssignment, User
from backend.models.activity import (
    Download,
    Notification,
    ProblemReport,
    ResourceRequest,
)
from backend.models.base import Base
from backend.models.contributions import ModerationDecision, PointLedger, Upload
from backend.models.enums import (
    RequestStatus,
    ResourceStatus,
    Role,
    ScanStatus,
    UploadStatus,
)
from backend.models.resources import Resource, ResourceCategory, ResourceFile

__all__ = [
    "AcademicYear",
    "AppSetting",
    "AuditLog",
    "Base",
    "Chapter",
    "Course",
    "Department",
    "Download",
    "Faculty",
    "ModerationDecision",
    "ModeratorAssignment",
    "Notification",
    "PointLedger",
    "ProblemReport",
    "RequestStatus",
    "Resource",
    "ResourceCategory",
    "ResourceFile",
    "ResourceRequest",
    "ResourceStatus",
    "Role",
    "ScanStatus",
    "Semester",
    "University",
    "Upload",
    "UploadStatus",
    "User",
]
