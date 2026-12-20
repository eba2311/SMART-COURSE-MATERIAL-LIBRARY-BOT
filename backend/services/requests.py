from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.academic import Course
from backend.models.accounts import User
from backend.models.activity import ResourceRequest
from backend.models.enums import RequestStatus, Role
from backend.security.errors import AppError
from backend.security.rbac import Principal
from backend.services.notifications import notify
from backend.utils import normalize_title


def create_request(db: Session, principal: Principal, payload) -> ResourceRequest:
    if not principal.user_id:
        raise AppError("profile_required", "Create your student profile to continue.", 403)
    course = db.get(Course, payload.course_id)
    if course is None:
        raise AppError("not_found", "Course not found.", 404)
    if principal.university_id and str(course.university_id) != principal.university_id:
        raise AppError("forbidden", "Resource request is outside your university scope.", 403)
    normalized = normalize_title(payload.title)
    existing = db.scalar(
        select(ResourceRequest).where(
            ResourceRequest.course_id == course.id,
            ResourceRequest.normalized_title == normalized,
            ResourceRequest.status == RequestStatus.OPEN,
        )
    )
    if existing:
        item = ResourceRequest(
            university_id=course.university_id,
            course_id=course.id,
            requester_id=principal.user_id,
            user_id=principal.user_id,
            title=payload.title,
            normalized_title=normalized,
            details=payload.details or "",
            description=payload.details or "",
            status=RequestStatus.DUPLICATE,
            duplicate_of_id=existing.id,
        )
        db.add(item)
        db.flush()
        requester = db.get(User, principal.user_id)
        if requester:
            notify(db, requester, kind="material_requested", title="Request matches existing material", body=payload.title)
        return item
    item = ResourceRequest(
        university_id=course.university_id,
        course_id=course.id,
        requester_id=principal.user_id,
        user_id=principal.user_id,
        title=payload.title,
        normalized_title=normalized,
        details=payload.details or "",
        description=payload.details or "",
        status=RequestStatus.OPEN,
    )
    db.add(item)
    db.flush()
    return item


def list_requests(db: Session, principal: Principal, course_id: str | None = None,
                  mine: bool = False, university_id: str | None = None):
    stmt = select(ResourceRequest)
    if mine and principal.user_id:
        stmt = stmt.where(ResourceRequest.requester_id == principal.user_id)
    if course_id:
        stmt = stmt.where(ResourceRequest.course_id == course_id)
    if university_id:
        if principal.role != Role.SUPER_ADMIN and principal.university_id and str(university_id) != principal.university_id:
            raise AppError("forbidden", "University scope mismatch.", 403)
        stmt = stmt.where(ResourceRequest.university_id == university_id)
    if not principal.is_super_admin and principal.university_id:
        stmt = stmt.where(ResourceRequest.university_id == principal.university_id)
    return db.scalars(stmt.order_by(ResourceRequest.created_at.desc())).all()


def cancel_request(db: Session, principal: Principal, request_id: str) -> ResourceRequest:
    item = db.get(ResourceRequest, request_id)
    if item is None:
        raise AppError("not_found", "Request not found.", 404)
    if principal.user_id and str(item.requester_id or item.user_id) != principal.user_id:
        raise AppError("forbidden", "Only the requester can cancel this request.", 403)
    if item.status != RequestStatus.OPEN:
        raise AppError("conflict", "Only open requests can be cancelled.", 409)
    item.status = RequestStatus.CANCELLED
    db.flush()
    return item


def serialize_request(db: Session, item: ResourceRequest) -> dict:
    course = db.get(Course, item.course_id)
    return {
        "id": str(item.id),
        "course_id": str(item.course_id),
        "course_code": course.code if course else "",
        "title": item.title,
        "details": item.details or item.description,
        "status": item.status.value if hasattr(item.status, "value") else str(item.status),
        "requester_id": str(item.requester_id or item.user_id),
        "duplicate_of_id": str(item.duplicate_of_id) if item.duplicate_of_id else None,
        "fulfilled_resource_id": str(item.fulfilled_resource_id) if item.fulfilled_resource_id else None,
    }
