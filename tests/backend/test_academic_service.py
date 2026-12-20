"""Integration tests for the academic hierarchy service using SQLite."""
import pytest

from backend.models.enums import Role
from backend.security.errors import AppError
from backend.security.rbac import Principal
from backend.services import academic as svc


def _super() -> Principal:
    return Principal(user_id="sa", role=Role.SUPER_ADMIN, is_active=True)


def _uniadmin(university_id: str) -> Principal:
    return Principal(user_id="ua", role=Role.UNIVERSITY_ADMIN, university_id=university_id, is_active=True)


class TestListUniversities:
    def test_active_only(self, db, university):
        result = svc.list_universities(db, active_only=True)
        assert any(u.id == university.id for u in result)

    def test_inactive_filtered_out(self, db, university):
        university.is_active = False
        db.flush()
        result = svc.list_universities(db, active_only=True)
        assert not any(u.id == university.id for u in result)

    def test_all_returned_when_active_only_false(self, db, university):
        university.is_active = False
        db.flush()
        result = svc.list_universities(db, active_only=False)
        assert any(u.id == university.id for u in result)


class TestCreateUniversity:
    def test_super_admin_can_create(self, db):
        from backend.schemas.academic import UniversityCreate
        payload = UniversityCreate(name="New Uni", short_name="NU", country="Ethiopia", city="Addis")
        result = svc.create_university(db, _super(), payload)
        assert result.name == "New Uni"
        assert result.slug  # auto-generated

    def test_non_super_admin_forbidden(self, db, university):
        from backend.schemas.academic import UniversityCreate
        payload = UniversityCreate(name="X", short_name="X1", country="ET", city="")
        with pytest.raises(AppError) as exc_info:
            svc.create_university(db, _uniadmin(str(university.id)), payload)
        assert exc_info.value.status_code == 403

    def test_duplicate_slug_rejected(self, db, university):
        from backend.schemas.academic import UniversityCreate
        payload = UniversityCreate(
            name="Test University Clone",
            short_name=university.short_name,  # same short_name → same slug
            country="ET",
            city="",
        )
        with pytest.raises(AppError) as exc_info:
            svc.create_university(db, _super(), payload)
        assert exc_info.value.status_code == 409


class TestHierarchyNavigation:
    def test_list_faculties(self, db, faculty, university):
        result = svc.list_faculties(db, str(university.id), active_only=True)
        assert any(f.id == faculty.id for f in result)

    def test_list_departments(self, db, department, faculty):
        result = svc.list_departments(db, str(faculty.id), active_only=True)
        assert any(d.id == department.id for d in result)

    def test_list_years(self, db, academic_year, department):
        result = svc.list_years(db, str(department.id), active_only=True)
        assert any(y.id == academic_year.id for y in result)

    def test_list_semesters(self, db, semester, academic_year):
        result = svc.list_semesters(db, str(academic_year.id), active_only=True)
        assert any(s.id == semester.id for s in result)

    def test_list_courses(self, db, course, semester):
        result = svc.list_courses(db, semester_id=str(semester.id), active_only=True)
        assert any(c.id == course.id for c in result)

    def test_missing_university_raises(self, db):
        import uuid
        fake_id = str(uuid.uuid4())
        with pytest.raises(AppError) as exc_info:
            svc.list_faculties(db, fake_id, active_only=True)
        assert exc_info.value.status_code == 404


class TestCreateCourse:
    def test_creates_with_search_text(self, db, semester, university):
        from backend.schemas.academic import CourseCreate
        payload = CourseCreate(semester_id=str(semester.id), code="CS999", name="Advanced Topics")
        result = svc.create_course(db, _uniadmin(str(university.id)), payload)
        assert result.code == "CS999"
        assert result.search_text  # populated

    def test_duplicate_code_rejected(self, db, course, semester, university):
        from backend.schemas.academic import CourseCreate
        payload = CourseCreate(semester_id=str(semester.id), code=course.code, name="Duplicate")
        with pytest.raises(AppError) as exc_info:
            svc.create_course(db, _uniadmin(str(university.id)), payload)
        assert exc_info.value.status_code == 409
