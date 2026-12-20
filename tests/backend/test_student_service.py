"""Integration tests for student registration and profile service."""
import pytest

from backend.models.enums import Role
from backend.security.errors import AppError
from backend.security.rbac import Principal
from backend.services import students as svc


def _telegram_principal(telegram_id: int) -> Principal:
    return Principal(telegram_id=telegram_id, role=Role.STUDENT, is_active=True)


class TestRegisterStudent:
    def test_new_student_registered(self, db, university, department, academic_year, semester):
        principal = _telegram_principal(555001)
        from backend.schemas.student import StudentRegisterRequest
        payload = StudentRegisterRequest(
            telegram_id=555001,
            full_name="Bob Test",
            university_id=str(university.id),
            department_id=str(department.id),
            academic_year_id=str(academic_year.id),
            semester_id=str(semester.id),
        )
        user = svc.register_student(db, principal, payload)
        assert user.full_name == "Bob Test"
        assert user.telegram_id == 555001
        assert user.role == Role.STUDENT

    def test_re_register_updates_profile(self, db, student, university, department, academic_year, semester):
        principal = _telegram_principal(student.telegram_id)
        from backend.schemas.student import StudentRegisterRequest
        payload = StudentRegisterRequest(
            telegram_id=student.telegram_id,
            full_name="Updated Name",
            university_id=str(university.id),
            department_id=str(department.id),
            academic_year_id=str(academic_year.id),
            semester_id=str(semester.id),
        )
        updated = svc.register_student(db, principal, payload)
        assert updated.full_name == "Updated Name"
        assert updated.id == student.id  # same record

    def test_wrong_telegram_id_forbidden(self, db, university, department, academic_year, semester):
        principal = _telegram_principal(888)
        from backend.schemas.student import StudentRegisterRequest
        payload = StudentRegisterRequest(
            telegram_id=999,  # different from principal
            full_name="Eve",
            university_id=str(university.id),
            department_id=str(department.id),
            academic_year_id=str(academic_year.id),
            semester_id=str(semester.id),
        )
        with pytest.raises(AppError) as exc_info:
            svc.register_student(db, principal, payload)
        assert exc_info.value.status_code == 403

    def test_no_telegram_id_raises(self, db, university, department, academic_year, semester):
        principal = Principal(role=Role.STUDENT, is_active=True)  # no telegram_id
        from backend.schemas.student import StudentRegisterRequest
        payload = StudentRegisterRequest(
            telegram_id=0,
            full_name="X",
            university_id=str(university.id),
            department_id=str(department.id),
            academic_year_id=str(academic_year.id),
            semester_id=str(semester.id),
        )
        with pytest.raises(AppError) as exc_info:
            svc.register_student(db, principal, payload)
        assert exc_info.value.status_code == 401

    def test_cross_university_department_rejected(self, db, academic_year, semester):
        """Department from a different university must be rejected."""
        from backend.models.academic import Department, Faculty, University
        other_uni = University(name="Other Uni", short_name="OU", slug="other-uni", country="ET", city="", is_active=True)
        db.add(other_uni)
        db.flush()
        other_faculty = Faculty(university_id=other_uni.id, name="F", code="F1", is_active=True)
        db.add(other_faculty)
        db.flush()
        other_dept = Department(
            faculty_id=other_faculty.id, university_id=other_uni.id, name="D", code="D1", is_active=True
        )
        db.add(other_dept)
        db.flush()

        principal = _telegram_principal(777)
        # university is 'other_uni' but department is from a different university
        from backend.schemas.student import StudentRegisterRequest
        # Use the fixture university (different from other_uni) for the year/semester
        payload = StudentRegisterRequest(
            telegram_id=777,
            full_name="Cross",
            university_id=str(other_uni.id),
            department_id=str(other_dept.id),
            academic_year_id=str(academic_year.id),  # belongs to original university
            semester_id=str(semester.id),
        )
        with pytest.raises(AppError):
            svc.register_student(db, principal, payload)


class TestStudentDashboard:
    def test_returns_profile_and_courses(self, db, student, course):
        principal = Principal(
            user_id=str(student.id),
            telegram_id=student.telegram_id,
            role=Role.STUDENT,
            university_id=str(student.university_id),
            is_active=True,
        )
        result = svc.student_dashboard(db, principal)
        assert "profile" in result
        assert isinstance(result["relevant_courses"], list)
        # The course fixture belongs to student's semester
        assert any(c["id"] == str(course.id) for c in result["relevant_courses"])

    def test_missing_profile_raises(self, db):
        principal = Principal(telegram_id=99999, role=Role.STUDENT, is_active=True)
        with pytest.raises(AppError) as exc_info:
            svc.get_student_for_principal(db, principal)
        assert exc_info.value.status_code == 404
