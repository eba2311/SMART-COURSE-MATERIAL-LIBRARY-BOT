from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from backend.models.academic import Course
from backend.models.enums import ResourceStatus
from backend.models.resources import Resource, ResourceCategory


def search(db: Session, q: str = "", *, university_id: str | None = None,
           department_id: str | None = None, course_id: str | None = None,
           category_id: str | None = None, limit: int = 20) -> dict:
    course_stmt = select(Course)
    if university_id:
        course_stmt = course_stmt.where(Course.university_id == university_id)
    if department_id:
        course_stmt = course_stmt.where(Course.department_id == department_id)
    if course_id:
        course_stmt = course_stmt.where(Course.id == course_id)
    if q:
        like = f"%{q.lower()}%"
        course_stmt = course_stmt.where(
            or_(Course.code.ilike(like), Course.name.ilike(like), Course.search_text.ilike(like))
        )
    courses = [] if category_id else db.scalars(course_stmt.limit(limit)).all()

    stmt = select(Resource).where(
        Resource.status.in_([ResourceStatus.PUBLISHED, ResourceStatus.ACTIVE])
    )
    if university_id:
        stmt = stmt.where(Resource.university_id == university_id)
    if course_id:
        stmt = stmt.where(Resource.course_id == course_id)
    if category_id:
        stmt = stmt.where(Resource.category_id == category_id)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(or_(Resource.title.ilike(like), Resource.search_text.ilike(like)))
    resources = db.scalars(stmt.limit(limit)).all()
    return {
        "resources": [
            {
                "id": str(resource.id),
                "title": resource.title,
                "university_name": str(resource.university_id),
                "course_code": db.get(Course, resource.course_id).code if db.get(Course, resource.course_id) else "",
                "category_name": db.get(ResourceCategory, resource.category_id).name if resource.category_id and db.get(ResourceCategory, resource.category_id) else "",
                "status": resource.status.value if hasattr(resource.status, "value") else str(resource.status),
                "rating_average": resource.rating_average,
            }
            for resource in resources
        ],
        "courses": [
            {"id": str(course.id), "code": course.code, "name": course.name}
            for course in courses
        ],
    }
