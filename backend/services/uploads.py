import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.academic import Course
from backend.models.accounts import ModeratorAssignment, User
from backend.models.contributions import Upload
from backend.models.enums import Role, ScanStatus, UploadStatus
from backend.models.resources import ResourceCategory
from backend.security.errors import AppError
from backend.security.rbac import Principal, assert_same_university
from backend.services.file_safety import validate_upload
from backend.services.notifications import notify
from backend.services.storage import StorageService


def _get(db: Session, model, entity_id: str, label: str):
    item = db.get(model, entity_id)
    if item is None:
        raise AppError("not_found", f"{label} not found.", 404)
    return item


def stage_upload(db: Session, principal: Principal, *, course_id: str, category_id: str,
                 chapter_id: str | None, title: str, description: str, topic: str,
                 copyright_attestation: bool, request_id: str | None, filename: str,
                 data: bytes, storage: StorageService, max_bytes: int) -> Upload:
    if not principal.user_id:
        raise AppError("profile_required", "Create your student profile to continue.", 403)
    if principal.role not in {
        Role.STUDENT,
        Role.CONTRIBUTOR,
        Role.MODERATOR,
        Role.UNIVERSITY_ADMIN,
        Role.SUPER_ADMIN,
    }:
        raise AppError("forbidden", "You do not have permission to upload.", 403)
    if not copyright_attestation:
        raise AppError("copyright_required", "Copyright attestation is required.", 400)
    course = _get(db, Course, course_id, "Course")
    assert_same_university(principal, str(course.university_id)) if principal.university_id else None
    category = _get(db, ResourceCategory, category_id, "Category")
    try:
        clean = validate_upload(filename, data, max_bytes)
    except AppError as exc:
        if exc.status_code == 422:
            raise AppError(exc.code, exc.message, 400, exc.details) from exc
        raise
    duplicate = db.scalar(
        select(Upload).where(
            Upload.course_id == course.id,
            Upload.contributor_id == principal.user_id,
            Upload.checksum_sha256 == clean.checksum_sha256,
            Upload.status == UploadStatus.PENDING,
        )
    )
    if duplicate:
        raise AppError("duplicate_file", "This file has already been submitted.", 409)
    key = f"staging/{uuid.uuid4()}/{clean.filename}"
    storage.ensure_ready()
    storage.put_bytes(key, data, clean.content_type)
    upload = Upload(
        university_id=course.university_id,
        course_id=course.id,
        contributor_id=principal.user_id,
        uploader_id=principal.user_id,
        category_id=category.id,
        chapter_id=chapter_id,
        request_id=request_id,
        title=title,
        description=description,
        topic=topic,
        original_filename=clean.filename,
        filename=clean.filename,
        content_type=clean.content_type,
        size_bytes=clean.size_bytes,
        checksum_sha256=clean.checksum_sha256,
        staging_key=key,
        storage_key=key,
        status=UploadStatus.PENDING,
        copyright_attestation=True,
        malware_scan_status=ScanStatus.CLEAN,
        validation_notes="Type, size, and signature checks passed.",
    )
    db.add(upload)
    db.flush()
    reviewers = db.scalars(
        select(User).where(User.university_id == course.university_id,
                           User.role.in_([Role.MODERATOR, Role.UNIVERSITY_ADMIN]))
    ).all()
    assignments = {
        str(a.user_id): a
        for a in db.scalars(
            select(ModeratorAssignment).where(ModeratorAssignment.university_id == course.university_id)
        ).all()
    }
    for reviewer in reviewers:
        if reviewer.role == Role.UNIVERSITY_ADMIN:
            notify(db, reviewer, kind="upload_submitted", title="Upload submitted",
                   body=upload.title, preference="moderation")
            continue
        assignment = assignments.get(str(reviewer.id))
        if assignment and (assignment.course_id is None or str(assignment.course_id) == str(course.id)):
            notify(db, reviewer, kind="upload_submitted", title="Upload submitted",
                   body=upload.title, preference="moderation")
    return upload


def list_my_uploads(db: Session, user_id: str):
    stmt = select(Upload).where(
        (Upload.contributor_id == user_id) | (Upload.uploader_id == user_id)
    ).order_by(Upload.created_at.desc())
    return db.scalars(stmt).all()


def serialize_upload(db: Session, upload: Upload) -> dict:
    course = db.get(Course, upload.course_id)
    category = db.get(ResourceCategory, upload.category_id) if upload.category_id else None
    return {
        "id": str(upload.id),
        "title": upload.title,
        "course_id": str(upload.course_id),
        "course_code": course.code if course else "",
        "category_id": str(upload.category_id) if upload.category_id else None,
        "category_name": category.name if category else "",
        "original_filename": upload.original_filename or upload.filename,
        "status": upload.status.value if hasattr(upload.status, "value") else str(upload.status),
        "contributor_id": str(upload.contributor_id or upload.uploader_id),
        "topic": upload.topic,
        "copyright_attestation": upload.copyright_attestation,
        "validation_notes": upload.validation_notes,
        "storage_key": upload.storage_key or upload.staging_key,
    }
