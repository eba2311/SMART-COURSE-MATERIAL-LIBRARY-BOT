from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.academic import (
    AcademicYear,
    Chapter,
    Course,
    Department,
    Faculty,
    Semester,
    University,
)
from backend.models.enums import Role
from backend.models.resources import ResourceCategory
from backend.security.audit import record_audit
from backend.security.errors import AppError
from backend.security.rbac import Principal, assert_same_university
from backend.utils import build_search_text, slugify


def _get(db: Session, model, entity_id: str, label: str = "Item"):
    item = db.get(model, entity_id)
    if item is None:
        raise AppError("not_found", f"{label} not found.", 404)
    return item


def list_universities(db: Session, active_only: bool = True):
    stmt = select(University).order_by(University.created_at)
    if active_only:
        stmt = stmt.where(University.is_active.is_(True))
    return db.scalars(stmt).all()


def create_university(db: Session, principal: Principal, payload):
    if principal.role != Role.SUPER_ADMIN:
        raise AppError("forbidden", "Only super admins can create universities.", 403)
    slug = slugify(payload.slug or payload.short_name or payload.name)
    if db.scalar(select(University).where(University.slug == slug)):
        raise AppError("conflict", "A university with this slug already exists.", 409)
    item = University(
        name=payload.name,
        short_name=payload.short_name,
        slug=slug,
        country=payload.country,
        city=payload.city,
        is_active=True,
    )
    db.add(item)
    db.flush()
    record_audit(db, principal=principal, action="university.create", entity_type="university", entity_id=str(item.id))
    return item


def update_university(db: Session, principal: Principal, university_id: str, payload):
    item = _get(db, University, university_id, "University")
    assert_same_university(principal, str(item.id))
    if principal.role != Role.SUPER_ADMIN:
        raise AppError("forbidden", "Only super admins can update universities.", 403)
    for field in ("name", "short_name", "country", "city", "is_active"):
        value = getattr(payload, field)
        if value is not None:
            setattr(item, field, value)
    return item


def list_faculties(db: Session, university_id: str, active_only: bool = True):
    _get(db, University, university_id, "University")
    stmt = select(Faculty).where(Faculty.university_id == university_id).order_by(Faculty.created_at)
    if active_only:
        stmt = stmt.where(Faculty.is_active.is_(True))
    return db.scalars(stmt).all()


def create_faculty(db: Session, principal: Principal, payload):
    university_id = payload.university_id
    if principal.role != Role.SUPER_ADMIN:
        if not university_id:
            university_id = principal.university_id
        assert_same_university(principal, university_id)
    if not university_id:
        raise AppError("validation_error", "University is required.", 422)
    university = _get(db, University, university_id, "University")
    item = Faculty(
        university_id=university.id,
        name=payload.name,
        code=payload.code,
        slug=slugify(payload.code),
        is_active=True,
    )
    db.add(item)
    db.flush()
    record_audit(db, principal=principal, action="faculty.create", entity_type="faculty", entity_id=str(item.id))
    return item


def list_departments(db: Session, faculty_id: str, active_only: bool = True):
    _get(db, Faculty, faculty_id, "Faculty")
    stmt = select(Department).where(Department.faculty_id == faculty_id).order_by(Department.created_at)
    if active_only:
        stmt = stmt.where(Department.is_active.is_(True))
    return db.scalars(stmt).all()


def create_department(db: Session, principal: Principal, payload):
    faculty = _get(db, Faculty, payload.faculty_id, "Faculty")
    assert_same_university(principal, str(faculty.university_id))
    item = Department(
        faculty_id=faculty.id,
        university_id=faculty.university_id,
        name=payload.name,
        code=payload.code,
        slug=slugify(payload.code),
        is_active=True,
    )
    db.add(item)
    db.flush()
    record_audit(db, principal=principal, action="department.create", entity_type="department", entity_id=str(item.id))
    return item


def list_years(db: Session, department_id: str, active_only: bool = True):
    _get(db, Department, department_id, "Department")
    stmt = select(AcademicYear).where(AcademicYear.department_id == department_id).order_by(AcademicYear.level)
    if active_only:
        stmt = stmt.where(AcademicYear.is_active.is_(True))
    return db.scalars(stmt).all()


def create_year(db: Session, principal: Principal, payload):
    department = _get(db, Department, payload.department_id, "Department")
    assert_same_university(principal, str(department.university_id))
    item = AcademicYear(
        department_id=department.id,
        university_id=department.university_id,
        year=payload.level,
        label=payload.label,
        level=payload.level,
        is_active=True,
    )
    db.add(item)
    db.flush()
    record_audit(db, principal=principal, action="year.create", entity_type="academic_year", entity_id=str(item.id))
    return item


def list_semesters(db: Session, year_id: str, active_only: bool = True):
    year = _get(db, AcademicYear, year_id, "Academic year")
    stmt = select(Semester).where(
        (Semester.academic_year_id == year.id) | (Semester.year_id == year.id)
    ).order_by(Semester.sort_order)
    if active_only:
        stmt = stmt.where(Semester.is_active.is_(True))
    return db.scalars(stmt).all()


def create_semester(db: Session, principal: Principal, payload):
    year = _get(db, AcademicYear, payload.academic_year_id, "Academic year")
    assert_same_university(principal, str(year.university_id))
    item = Semester(
        year_id=year.id,
        academic_year_id=year.id,
        department_id=year.department_id,
        university_id=year.university_id,
        name=payload.name,
        sort_order=payload.sort_order,
        is_active=True,
    )
    db.add(item)
    db.flush()
    record_audit(db, principal=principal, action="semester.create", entity_type="semester", entity_id=str(item.id))
    return item


def list_courses(db: Session, semester_id: str | None = None, department_id: str | None = None,
                 university_id: str | None = None, active_only: bool = True):
    stmt = select(Course)
    if semester_id:
        stmt = stmt.where(Course.semester_id == semester_id)
    if department_id:
        stmt = stmt.where(Course.department_id == department_id)
    if university_id:
        stmt = stmt.where(Course.university_id == university_id)
    if active_only:
        stmt = stmt.where(Course.is_active.is_(True))
    stmt = stmt.order_by(Course.created_at)
    return db.scalars(stmt).all()


def get_course(db: Session, course_id: str, active_only: bool = True):
    course = _get(db, Course, course_id, "Course")
    if active_only and not course.is_active:
        raise AppError("not_found", "Course not found.", 404)
    return course


def create_course(db: Session, principal: Principal, payload):
    semester = _get(db, Semester, payload.semester_id, "Semester")
    university_id = semester.university_id
    assert_same_university(principal, str(university_id))
    if db.scalar(select(Course).where(Course.code == payload.code, Course.university_id == university_id)):
        raise AppError("conflict", "Course code already exists.", 409)
    item = Course(
        semester_id=semester.id,
        department_id=semester.department_id,
        university_id=university_id,
        code=payload.code,
        name=payload.name,
        description=payload.description or "",
        credit_hours=payload.credit_hours,
        search_text=build_search_text(payload.code, payload.name),
        is_active=True,
    )
    db.add(item)
    db.flush()
    record_audit(db, principal=principal, action="course.create", entity_type="course", entity_id=str(item.id))
    return item


def update_course(db: Session, principal: Principal, course_id: str, payload):
    course = _get(db, Course, course_id, "Course")
    assert_same_university(principal, str(course.university_id))
    for field in ("name", "description", "credit_hours", "is_active"):
        value = getattr(payload, field)
        if value is not None:
            setattr(course, field, value)
    course.search_text = build_search_text(course.code, course.name)
    return course


def list_chapters(db: Session, course_id: str, active_only: bool = True):
    course = _get(db, Course, course_id, "Course")
    stmt = select(Chapter).where(Chapter.course_id == course.id)
    stmt = stmt.order_by(Chapter.sort_order)
    return db.scalars(stmt).all()


def create_chapter(db: Session, principal: Principal, payload):
    course = _get(db, Course, payload.course_id, "Course")
    assert_same_university(principal, str(course.university_id))
    item = Chapter(
        course_id=course.id,
        university_id=course.university_id,
        title=payload.title,
        description=payload.description or "",
        sort_order=payload.sort_order,
        is_active=True,
    )
    db.add(item)
    db.flush()
    return item


def list_categories(db: Session, university_id: str):
    _get(db, University, university_id, "University")
    stmt = select(ResourceCategory).where(
        (ResourceCategory.university_id == university_id) | (ResourceCategory.university_id.is_(None))
    ).where(ResourceCategory.is_active.is_(True)).order_by(ResourceCategory.created_at.desc())
    rows = db.scalars(stmt).all()
    unique = []
    seen_names = set()
    preferred = {}
    for row in rows:
        if row.name not in preferred or row.slug.startswith("category-"):
            preferred[row.name] = row
    for row in rows:
        if row.name in seen_names:
            continue
        row = preferred[row.name]
        seen_names.add(row.name)
        unique.append(row)
    return unique


def create_category(db: Session, principal: Principal, payload):
    university_id = payload.university_id
    if university_id:
        assert_same_university(principal, university_id)
    elif principal.role != Role.SUPER_ADMIN:
        raise AppError("forbidden", "University scope is required.", 403)
    item = ResourceCategory(
        university_id=university_id,
        name=payload.name,
        slug=slugify(payload.slug or payload.name),
        description=payload.description or "",
        is_active=True,
    )
    db.add(item)
    db.flush()
    return item
