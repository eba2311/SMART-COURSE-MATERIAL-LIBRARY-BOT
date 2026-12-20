from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models.accounts import User
from backend.models.activity import Download, ProblemReport, ResourceRequest
from backend.models.contributions import Upload
from backend.models.enums import RequestStatus, ResourceStatus, Role, UploadStatus
from backend.models.resources import Resource
from backend.security.rbac import Principal


def overview(db: Session, principal: Principal) -> dict:
    def scoped(stmt, model):
        if principal.is_super_admin:
            return stmt
        return stmt.where(model.university_id == principal.university_id)

    students_stmt = select(func.count()).select_from(User).where(User.role.in_([Role.STUDENT, Role.CONTRIBUTOR]))
    students_stmt = scoped(students_stmt, User)
    published_stmt = select(func.count()).select_from(Resource).where(Resource.status.in_([ResourceStatus.PUBLISHED, ResourceStatus.ACTIVE]))
    published_stmt = scoped(published_stmt, Resource)
    pending_stmt = select(func.count()).select_from(Upload).where(Upload.status == UploadStatus.PENDING)
    pending_stmt = scoped(pending_stmt, Upload)
    requests_stmt = select(func.count()).select_from(ResourceRequest).where(ResourceRequest.status == RequestStatus.OPEN)
    requests_stmt = scoped(requests_stmt, ResourceRequest)
    reports_stmt = select(func.count()).select_from(ProblemReport).where(ProblemReport.status == "open")
    downloads_count = db.scalar(select(func.count()).select_from(Download)) or 0
    return {
        "students": db.scalar(students_stmt) or 0,
        "published_resources": db.scalar(published_stmt) or 0,
        "pending_uploads": db.scalar(pending_stmt) or 0,
        "open_requests": db.scalar(requests_stmt) or 0,
        "downloads_today": downloads_count,
        "open_reports": db.scalar(reports_stmt) or 0,
    }
