"""Tests for the in-app notification service."""
import pytest

from backend.security.errors import AppError
from backend.services.notifications import list_notifications, mark_read, notify


class TestNotify:
    def test_creates_notification(self, db, student):
        n = notify(db, student, kind="test", title="Hello", body="World")
        assert n is not None
        assert n.kind == "test"
        assert n.title == "Hello"

    def test_respects_uploads_preference(self, db, student):
        student.notify_uploads = False
        db.flush()
        result = notify(db, student, kind="x", title="t", body="b", preference="uploads")
        assert result is None

    def test_respects_requests_preference(self, db, student):
        student.notify_requests = False
        db.flush()
        result = notify(db, student, kind="x", title="t", body="b", preference="requests")
        assert result is None

    def test_respects_moderation_preference(self, db, student):
        student.notify_moderation = False
        db.flush()
        result = notify(db, student, kind="x", title="t", body="b", preference="moderation")
        assert result is None

    def test_inactive_user_skipped(self, db, student):
        student.is_active = False
        db.flush()
        result = notify(db, student, kind="x", title="t", body="b")
        assert result is None

    def test_payload_serialised(self, db, student):
        n = notify(db, student, kind="x", title="t", body="b", payload={"key": "value"})
        assert n is not None
        assert '"key"' in n.payload_json


class TestListAndMarkRead:
    def test_list_returns_notifications(self, db, student):
        notify(db, student, kind="k", title="N1", body="")
        notify(db, student, kind="k", title="N2", body="")
        db.flush()
        result = list_notifications(db, str(student.id))
        assert len(result) >= 2

    def test_mark_read_sets_timestamp(self, db, student):
        n = notify(db, student, kind="k", title="T", body="")
        db.flush()
        result = mark_read(db, str(student.id), str(n.id))
        assert result["read_at"] is not None

    def test_mark_read_other_user_raises(self, db, student, moderator):
        n = notify(db, student, kind="k", title="T", body="")
        db.flush()
        with pytest.raises(AppError) as exc_info:
            mark_read(db, str(moderator.id), str(n.id))
        assert exc_info.value.status_code == 404
