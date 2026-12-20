from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.services.search import search as search_svc

router = APIRouter(prefix="/api/v1", tags=["search"])


@router.get("/search")
def search(
    q: str = Query(default="", max_length=200),
    university_id: str | None = None,
    department_id: str | None = None,
    course_id: str | None = None,
    category_id: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> dict:
    result = search_svc(
        db,
        q,
        university_id=university_id,
        department_id=department_id,
        course_id=course_id,
        category_id=category_id,
        limit=limit,
    )
    result["query"] = q
    return result
