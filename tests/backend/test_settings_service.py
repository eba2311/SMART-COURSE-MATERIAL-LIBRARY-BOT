"""Tests for the application settings service."""
import pytest

from backend.models.enums import Role
from backend.security.errors import AppError
from backend.security.rbac import Principal
from backend.services.settings import (
    get_value,
    update_settings,
    uploads_enabled,
)


def _super() -> Principal:
    return Principal(user_id="sa", role=Role.SUPER_ADMIN, is_active=True)


def _uniadmin(university_id: str) -> Principal:
    return Principal(user_id="ua", role=Role.UNIVERSITY_ADMIN, university_id=university_id, is_active=True)


class TestGetValue:
    def test_returns_default_when_missing(self, db):
        value = get_value(db, "announcement", None)
        assert isinstance(value, str)

    def test_uploads_enabled_defaults_true(self, db, university):
        assert uploads_enabled(db, str(university.id)) is True


class TestUpdateSettings:
    def test_uniadmin_can_set_announcement(self, db, university):
        class Payload:
            university_id = str(university.id)
            announcement = "Hello!"
            uploads_enabled = None
            points_per_approval = None

        result = update_settings(db, _uniadmin(str(university.id)), Payload())
        assert result["announcement"] == "Hello!"

    def test_uniadmin_can_disable_uploads(self, db, university):
        class Payload:
            university_id = str(university.id)
            announcement = None
            uploads_enabled = False
            points_per_approval = None

        update_settings(db, _uniadmin(str(university.id)), Payload())
        assert uploads_enabled(db, str(university.id)) is False

    def test_only_super_admin_can_set_points(self, db, university):
        class Payload:
            university_id = str(university.id)
            announcement = None
            uploads_enabled = None
            points_per_approval = 20

        with pytest.raises(AppError) as exc_info:
            update_settings(db, _uniadmin(str(university.id)), Payload())
        assert exc_info.value.status_code == 403

    def test_super_admin_can_set_points(self, db, university):
        class Payload:
            university_id = None
            announcement = None
            uploads_enabled = None
            points_per_approval = 15

        result = update_settings(db, _super(), Payload())
        assert result["points_per_approval"] == 15
