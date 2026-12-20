from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.schemas.academic import (
    CategoryCreate,
    ChapterCreate,
    CourseCreate,
    CourseUpdate,
    DepartmentCreate,
    FacultyCreate,
    SemesterCreate,
    UniversityCreate,
    UniversityUpdate,
    YearCreate,
)
from backend.security.auth import require_staff
from backend.security.rbac import Principal
from backend.services import academic as svc

router = APIRouter(prefix="/api/v1", tags=["academic"])


@router.get("/universities")
def list_universities(active_only: bool = True, db: Session = Depends(get_db)) -> list[dict]:
    return [
        {"id": str(u.id), "name": u.name, "short_name": u.short_name, "slug": u.slug, "city": u.city, "country": u.country, "is_active": u.is_active}
        for u in svc.list_universities(db, active_only=active_only)
    ]


@router.post("/universities")
def create_university(payload: UniversityCreate, db: Session = Depends(get_db), principal: Principal = Depends(require_staff)) -> dict:
    item = svc.create_university(db, principal, payload)
    db.commit()
    return {"id": str(item.id), "name": item.name, "slug": item.slug}


@router.patch("/universities/{university_id}")
def update_university(university_id: str, payload: UniversityUpdate, db: Session = Depends(get_db), principal: Principal = Depends(require_staff)) -> dict:
    item = svc.update_university(db, principal, university_id, payload)
    db.commit()
    return {"id": str(item.id), "name": item.name, "is_active": item.is_active}


@router.get("/universities/{university_id}/faculties")
def list_faculties(university_id: str, active_only: bool = True, db: Session = Depends(get_db)) -> list[dict]:
    return [{"id": str(f.id), "university_id": str(f.university_id), "name": f.name, "code": f.code, "is_active": f.is_active} for f in svc.list_faculties(db, university_id, active_only)]


@router.post("/faculties")
def create_faculty(payload: FacultyCreate, db: Session = Depends(get_db), principal: Principal = Depends(require_staff)) -> dict:
    item = svc.create_faculty(db, principal, payload)
    db.commit()
    return {"id": str(item.id), "name": item.name}


@router.get("/faculties/{faculty_id}/departments")
def list_departments(faculty_id: str, active_only: bool = True, db: Session = Depends(get_db)) -> list[dict]:
    return [{"id": str(d.id), "faculty_id": str(d.faculty_id), "university_id": str(d.university_id), "name": d.name, "code": d.code, "is_active": d.is_active} for d in svc.list_departments(db, faculty_id, active_only)]


@router.post("/departments")
def create_department(payload: DepartmentCreate, db: Session = Depends(get_db), principal: Principal = Depends(require_staff)) -> dict:
    item = svc.create_department(db, principal, payload)
    db.commit()
    return {"id": str(item.id), "name": item.name}


@router.get("/departments/{department_id}/years")
def list_years(department_id: str, active_only: bool = True, db: Session = Depends(get_db)) -> list[dict]:
    return [{"id": str(y.id), "department_id": str(y.department_id), "label": y.label, "level": y.level, "is_active": y.is_active} for y in svc.list_years(db, department_id, active_only)]


@router.post("/years")
def create_year(payload: YearCreate, db: Session = Depends(get_db), principal: Principal = Depends(require_staff)) -> dict:
    item = svc.create_year(db, principal, payload)
    db.commit()
    return {"id": str(item.id), "label": item.label, "level": item.level}


@router.get("/years/{year_id}/semesters")
def list_semesters(year_id: str, active_only: bool = True, db: Session = Depends(get_db)) -> list[dict]:
    return [{"id": str(s.id), "academic_year_id": str(s.academic_year_id), "name": s.name, "sort_order": s.sort_order, "is_active": s.is_active} for s in svc.list_semesters(db, year_id, active_only)]


@router.post("/semesters")
def create_semester(payload: SemesterCreate, db: Session = Depends(get_db), principal: Principal = Depends(require_staff)) -> dict:
    item = svc.create_semester(db, principal, payload)
    db.commit()
    return {"id": str(item.id), "name": item.name}


@router.get("/courses")
def list_courses(
    semester_id: str | None = None,
    department_id: str | None = None,
    university_id: str | None = None,
    active_only: bool = True,
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = svc.list_courses(db, semester_id=semester_id, department_id=department_id, university_id=university_id, active_only=active_only)
    return [{"id": str(c.id), "semester_id": str(c.semester_id), "department_id": str(c.department_id), "university_id": str(c.university_id), "code": c.code, "name": c.name, "description": c.description, "credit_hours": c.credit_hours, "is_active": c.is_active} for c in rows]


@router.post("/courses")
def create_course(payload: CourseCreate, db: Session = Depends(get_db), principal: Principal = Depends(require_staff)) -> dict:
    item = svc.create_course(db, principal, payload)
    db.commit()
    return {"id": str(item.id), "code": item.code, "name": item.name}


@router.patch("/courses/{course_id}")
def update_course(course_id: str, payload: CourseUpdate, db: Session = Depends(get_db), principal: Principal = Depends(require_staff)) -> dict:
    item = svc.update_course(db, principal, course_id, payload)
    db.commit()
    return {"id": str(item.id), "code": item.code, "name": item.name, "is_active": item.is_active}


@router.get("/courses/{course_id}")
def get_course(course_id: str, db: Session = Depends(get_db)) -> dict:
    c = svc.get_course(db, course_id, active_only=True)
    return {"id": str(c.id), "semester_id": str(c.semester_id), "department_id": str(c.department_id), "university_id": str(c.university_id), "code": c.code, "name": c.name, "description": c.description, "credit_hours": c.credit_hours, "is_active": c.is_active}


@router.get("/courses/{course_id}/chapters")
def list_chapters(course_id: str, active_only: bool = True, db: Session = Depends(get_db)) -> list[dict]:
    return [{"id": str(ch.id), "course_id": str(ch.course_id), "title": ch.title, "description": ch.description, "sort_order": ch.sort_order, "is_active": ch.is_active} for ch in svc.list_chapters(db, course_id, active_only)]


@router.post("/chapters")
def create_chapter(payload: ChapterCreate, db: Session = Depends(get_db), principal: Principal = Depends(require_staff)) -> dict:
    item = svc.create_chapter(db, principal, payload)
    db.commit()
    return {"id": str(item.id), "title": item.title}


@router.get("/universities/{university_id}/categories")
def list_categories(university_id: str, db: Session = Depends(get_db)) -> list[dict]:
    return [{"id": str(c.id), "name": c.name, "slug": c.slug, "description": c.description, "is_active": c.is_active} for c in svc.list_categories(db, university_id)]


@router.post("/categories")
def create_category(payload: CategoryCreate, db: Session = Depends(get_db), principal: Principal = Depends(require_staff)) -> dict:
    item = svc.create_category(db, principal, payload)
    db.commit()
    return {"id": str(item.id), "name": item.name, "slug": item.slug}
