from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.academic import Course
from backend.models.activity import Download
from backend.models.enums import ResourceStatus
from backend.models.resources import Resource, ResourceCategory, ResourceFile
from backend.security.audit import record_audit
from backend.security.errors import AppError
from backend.security.rbac import Principal, assert_same_university
from backend.services.storage import StorageService


def get_published(db: Session, resource_id: str) -> Resource:
    resource = db.get(Resource, resource_id)
    if resource is None or resource.status not in {ResourceStatus.PUBLISHED, ResourceStatus.ACTIVE}:
        raise AppError("not_found", "Resource not found.", 404)
    return resource


def course_dashboard(db: Session, course_id: str) -> dict:
    course = db.get(Course, course_id)
    if course is None:
        raise AppError("not_found", "Course not found.", 404)
    resources = db.scalars(
        select(Resource).where(Resource.course_id == course.id,
                               Resource.status.in_([ResourceStatus.PUBLISHED, ResourceStatus.ACTIVE]))
    ).all()
    categories = db.scalars(
        select(ResourceCategory).where(
            (ResourceCategory.university_id == course.university_id) |
            (ResourceCategory.university_id.is_(None))
        )
    ).all()
    return {"course": {"id": str(course.id), "code": course.code, "name": course.name},
            "categories": [
                {
                    "id": str(category.id),
                    "name": category.name,
                    "slug": category.slug,
                    "resources": [
                        serialize_resource(db, resource)
                        for resource in resources
                        if resource.category_id == category.id
                    ],
                }
                for category in categories
            ],
            "resources": [serialize_resource(db, resource) for resource in resources]}


def serialize_resource(db: Session, resource: Resource, include_file: bool = False) -> dict:
    course = db.get(Course, resource.course_id)
    category = db.get(ResourceCategory, resource.category_id) if resource.category_id else None
    result = {
        "id": str(resource.id),
        "title": resource.title,
        "course_id": str(resource.course_id),
        "course_code": course.code if course else "",
        "category_name": category.name if category else "",
        "status": resource.status.value if hasattr(resource.status, "value") else str(resource.status),
        "rating_average": resource.rating_average,
    }
    if include_file:
        file = db.scalar(select(ResourceFile).where(ResourceFile.resource_id == resource.id,
                                                     ResourceFile.is_current.is_(True)))
        if file:
            result["filename"] = file.original_filename or file.filename
            result["content_type"] = file.content_type
    return result


def grant_access(db: Session, user_id: str, resource_id: str, storage: StorageService, principal: Principal) -> dict:
    resource = get_published(db, resource_id)
    assert_same_university(principal, str(resource.university_id))
    file = db.scalar(select(ResourceFile).where(ResourceFile.resource_id == resource.id,
                                                 ResourceFile.is_current.is_(True)))
    if file is None:
        raise AppError("not_found", "Resource file not found.", 404)
    db.add(Download(user_id=user_id, resource_id=resource.id, file_id=file.id))
    resource.download_count = (resource.download_count or 0) + 1
    db.flush()
    return {
        "external": False,
        "filename": file.original_filename or file.filename,
        "url": storage.signed_url(file.storage_key, file.original_filename or file.filename),
        "download_url": storage.signed_url(file.storage_key, file.original_filename or file.filename),
    }


def archive_resource(db: Session, principal: Principal, resource_id: str, ip_address: str) -> Resource:
    resource = db.get(Resource, resource_id)
    if resource is None:
        raise AppError("not_found", "Resource not found.", 404)
    assert_same_university(principal, str(resource.university_id))
    resource.status = ResourceStatus.ARCHIVED
    record_audit(db, principal=principal, action="resource.archive", entity_type="resource",
                 entity_id=str(resource.id), ip_address=ip_address)
    db.flush()
    return resource
