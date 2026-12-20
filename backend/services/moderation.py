from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.academic import Course
from backend.models.accounts import User
from backend.models.activity import ResourceRequest
from backend.models.contributions import ModerationDecision, Upload
from backend.models.enums import RequestStatus, ResourceStatus, ScanStatus, UploadStatus
from backend.models.resources import Resource, ResourceFile
from backend.security.audit import record_audit
from backend.security.errors import AppError
from backend.security.rbac import Principal, assert_can_moderate
from backend.services.contributor_points import award_for_approval
from backend.services.notifications import notify
from backend.services.storage import StorageService
from backend.utils import build_search_text


def list_queue(db: Session, principal: Principal, university_id: str | None = None):
    stmt = select(Upload).where(Upload.status == UploadStatus.PENDING)
    if not principal.is_super_admin:
        university_id = principal.university_id
    if university_id:
        stmt = stmt.where(Upload.university_id == university_id)
    stmt = stmt.order_by(Upload.created_at.desc())
    return db.scalars(stmt).all()


def approve_upload(db: Session, principal: Principal, upload_id: str, storage: StorageService) -> dict:
    upload = db.get(Upload, upload_id)
    if upload is None:
        raise AppError("not_found", "Upload not found.", 404)
    if upload.status != UploadStatus.PENDING:
        raise AppError("conflict", "Upload has already been reviewed.", 409)
    course = db.get(Course, upload.course_id)
    assert_can_moderate(db, principal, course)
    key = upload.storage_key or upload.staging_key
    published_key = f"published/{upload.id}/{upload.original_filename or upload.filename}"
    storage.copy(key, published_key, upload.content_type)

    resource = Resource(
        university_id=upload.university_id,
        course_id=upload.course_id,
        category_id=upload.category_id,
        chapter_id=upload.chapter_id,
        uploader_id=upload.contributor_id or upload.uploader_id,
        title=upload.title,
        description=upload.description,
        topic=upload.topic,
        status=ResourceStatus.PUBLISHED,
        copyright_attestation=upload.copyright_attestation,
        search_text=build_search_text(upload.title, course.code if course else "", upload.topic),
    )
    db.add(resource)
    db.flush()
    resource_file = ResourceFile(
        resource_id=resource.id,
        filename=upload.original_filename or upload.filename,
        original_filename=upload.original_filename or upload.filename,
        version=1,
        storage_key=published_key,
        content_type=upload.content_type,
        size_bytes=upload.size_bytes,
        checksum_sha256=upload.checksum_sha256,
        is_current=True,
        scan_status=ScanStatus.CLEAN,
    )
    db.add(resource_file)
    upload.resource_id = str(resource.id)
    if upload.request_id:
        request = db.get(ResourceRequest, upload.request_id)
        if request:
            request.status = RequestStatus.FULFILLED
            request.fulfilled_resource_id = resource.id
            requester = db.get(User, request.requester_id or request.user_id)
            if requester:
                notify(db, requester, kind="request_fulfilled", title="Requested material fulfilled",
                       body=resource.title, payload={"resource_id": str(resource.id)})
    upload.status = UploadStatus.APPROVED
    db.add(ModerationDecision(upload_id=upload.id, moderator_id=principal.user_id, decision=UploadStatus.APPROVED.value))
    storage.delete(key)
    contributor = db.get(User, upload.contributor_id or upload.uploader_id)
    points = award_for_approval(db, contributor, str(upload.id)) if contributor else 0
    if contributor:
        notify(db, contributor, kind="upload_approved", title="Upload approved",
               body=upload.title, payload={"resource_id": str(resource.id)}, preference="moderation")
    record_audit(db, principal=principal, action="upload.approve", entity_type="upload", entity_id=str(upload.id),
                 metadata={"resource_id": str(resource.id), "points": points})
    db.flush()
    return {"resource_id": str(resource.id), "points_awarded": points}


def reject_upload(db: Session, principal: Principal, upload_id: str, reason: str,
                  storage: StorageService) -> dict:
    if not reason or len(reason.strip()) < 3:
        raise AppError("validation_error", "A rejection reason is required.", 422)
    upload = db.get(Upload, upload_id)
    if upload is None:
        raise AppError("not_found", "Upload not found.", 404)
    if upload.status != UploadStatus.PENDING:
        raise AppError("conflict", "Upload has already been reviewed.", 409)
    course = db.get(Course, upload.course_id)
    assert_can_moderate(db, principal, course)
    upload.status = UploadStatus.REJECTED
    upload.rejection_reason = reason.strip()
    upload.validation_notes = reason.strip()
    db.add(ModerationDecision(upload_id=upload.id, moderator_id=principal.user_id, decision=UploadStatus.REJECTED.value, reason=reason.strip()))
    key = upload.storage_key or upload.staging_key
    storage.delete(key)
    contributor = db.get(User, upload.contributor_id or upload.uploader_id)
    if contributor:
        notify(db, contributor, kind="upload_rejected", title="Upload rejected",
               body=reason.strip(), payload={"reason": reason.strip()}, preference="moderation")
    record_audit(db, principal=principal, action="upload.reject", entity_type="upload", entity_id=str(upload.id),
                 metadata={"reason": reason.strip()})
    db.flush()
    return {"status": "rejected", "reason": reason.strip()}
