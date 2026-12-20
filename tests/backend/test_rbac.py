"""Unit tests for RBAC helpers — no database required."""
import pytest

from backend.models.enums import Role
from backend.security.errors import AppError
from backend.security.rbac import Principal, assert_same_university, enforce_university


def _principal(role: Role, university_id: str | None = None) -> Principal:
    return Principal(
        user_id="user-1",
        role=role,
        university_id=university_id,
        is_active=True,
    )


class TestAssertSameUniversity:
    def test_super_admin_always_passes(self):
        p = _principal(Role.SUPER_ADMIN)
        # Should not raise regardless of the university
        assert_same_university(p, "any-university")
        assert_same_university(p, None)

    def test_matching_university_passes(self):
        p = _principal(Role.UNIVERSITY_ADMIN, "uni-1")
        assert_same_university(p, "uni-1")  # no exception

    def test_different_university_raises(self):
        p = _principal(Role.UNIVERSITY_ADMIN, "uni-1")
        with pytest.raises(AppError) as exc_info:
            assert_same_university(p, "uni-2")
        assert exc_info.value.status_code == 403

    def test_missing_principal_university_raises(self):
        p = _principal(Role.UNIVERSITY_ADMIN, None)
        with pytest.raises(AppError):
            assert_same_university(p, "uni-1")

    def test_null_target_raises_for_non_super_admin(self):
        p = _principal(Role.UNIVERSITY_ADMIN, "uni-1")
        with pytest.raises(AppError):
            assert_same_university(p, None)


class TestEnforceUniversity:
    def test_super_admin_returns_requested(self):
        p = _principal(Role.SUPER_ADMIN)
        assert enforce_university(p, "uni-9") == "uni-9"

    def test_super_admin_returns_none_when_unset(self):
        p = _principal(Role.SUPER_ADMIN)
        assert enforce_university(p, None) is None

    def test_scoped_user_returns_own_university(self):
        p = _principal(Role.UNIVERSITY_ADMIN, "uni-5")
        assert enforce_university(p, None) == "uni-5"

    def test_scoped_user_accepts_own_university(self):
        p = _principal(Role.UNIVERSITY_ADMIN, "uni-5")
        assert enforce_university(p, "uni-5") == "uni-5"

    def test_scoped_user_rejects_other_university(self):
        p = _principal(Role.UNIVERSITY_ADMIN, "uni-5")
        with pytest.raises(AppError) as exc_info:
            enforce_university(p, "uni-9")
        assert exc_info.value.status_code == 403

    def test_no_university_scope_raises(self):
        p = _principal(Role.UNIVERSITY_ADMIN, None)
        with pytest.raises(AppError) as exc_info:
            enforce_university(p, None)
        assert exc_info.value.status_code == 403


class TestPrincipalProperties:
    def test_is_super_admin(self):
        assert _principal(Role.SUPER_ADMIN).is_super_admin is True
        assert _principal(Role.UNIVERSITY_ADMIN).is_super_admin is False

    def test_is_staff(self):
        for role in (Role.MODERATOR, Role.UNIVERSITY_ADMIN, Role.SUPER_ADMIN):
            assert _principal(role).is_staff is True
        for role in (Role.STUDENT, Role.CONTRIBUTOR):
            assert _principal(role).is_staff is False
