"""Integration tests for the upload moderation workflow."""
import pytest

from backend.models.contributions import Upload
from backend.models.enums import Role, ScanStatus, UploadStatus
from backend.security.errors import AppError
from backend.security.rbac import Principal
from backend.services.moderation import approve_upload, list_queue, reject_upload


class _FakeStorage:
    """Minimal storage stub that records operations."""
    def __init__(self):
        self.stored: dict[str, bytes] = {}
        self.deleted: list[str] = []

    def put_bytes(self, key: str, data: bytes, content_type: str) -> None:
        self.stored[key] = data

    def copy(self, src: str, dst: str, content_type: str) -> None:
        self.stored[dst] = self.stored.get(src, b"content")

    def delete(self, key: str) -> None:
        self.deleted.append(key)
        self.stored.pop(key, None)

    def read_bytes(self, key: str) -> bytes:
        return self.stored.get(key, b"")

    def signed_url(self, key: str, filename: str) -> str:
        return f"http://local/{key}"


def _make_upload(db, university, course, student, categories) -> Upload:
    category = categories[0]
    upload = Upload(
        university_id=university.id,
        course_id=course.id,
        contributor_id=student.id,
        category_id=category.id,
        title="Test Material",
        description="",
        topic="",
        original_filename="notes.pdf",
        content_type="application/pdf",
        size_bytes=1024,
        checksum_sha256="abc123",
        storage_key="staging/test/notes.pdf",
        status=UploadStatus.PENDING,
        copyright_attestation=True,
        validation_notes="",
        malware_scan_status=ScanStatus.CLEAN,
    )
    db.add(upload)
    db.flush()
    return upload


def _moderator_principal(university, moderator) -> Principal:
    return Principal(
        user_id=str(moderator.id),
        role=Role.MODERATOR,
        university_id=str(university.id),
        is_active=True,
    )


def _uniadmin_principal(university, uni_admin) -> Principal:
    return Principal(
        user_id=str(uni_admin.id),
        role=Role.UNIVERSITY_ADMIN,
        university_id=str(university.id),
        is_active=True,
    )


class TestListQueue:
    def test_pending_uploads_appear(self, db, university, course, student, categories):
        upload = _make_upload(db, university, course, student, categories)
        principal = Principal(user_id=str(student.id), role=Role.SUPER_ADMIN, is_active=True)
        queue = list_queue(db, principal, None)
        assert any(u.id == upload.id for u in queue)

    def test_non_pending_excluded(self, db, university, course, student, categories):
        upload = _make_upload(db, university, course, student, categories)
        upload.status = UploadStatus.APPROVED
        db.flush()
        principal = Principal(user_id="x", role=Role.SUPER_ADMIN, is_active=True)
        queue = list_queue(db, principal, None)
        assert not any(u.id == upload.id for u in queue)


class TestApproveUpload:
    def test_approve_creates_resource(self, db, university, course, student, categories, uni_admin):
        upload = _make_upload(db, university, course, student, categories)
        storage = _FakeStorage()
        storage.stored["staging/test/notes.pdf"] = b"content"
        principal = _uniadmin_principal(university, uni_admin)
        result = approve_upload(db, principal, str(upload.id), storage)
        assert "resource_id" in result
        assert upload.status == UploadStatus.APPROVED

    def test_approve_awards_points(self, db, university, course, student, categories, uni_admin):
        upload = _make_upload(db, university, course, student, categories)
        storage = _FakeStorage()
        storage.stored["staging/test/notes.pdf"] = b"content"
        principal = _uniadmin_principal(university, uni_admin)
        result = approve_upload(db, principal, str(upload.id), storage)
        assert result["points_awarded"] > 0
        db.refresh(student)
        assert student.points > 0

    def test_approve_staging_key_deleted(self, db, university, course, student, categories, uni_admin):
        upload = _make_upload(db, university, course, student, categories)
        storage = _FakeStorage()
        storage.stored["staging/test/notes.pdf"] = b"content"
        principal = _uniadmin_principal(university, uni_admin)
        approve_upload(db, principal, str(upload.id), storage)
        assert "staging/test/notes.pdf" in storage.deleted

    def test_approve_already_approved_raises_conflict(self, db, university, course, student, categories, uni_admin):
        upload = _make_upload(db, university, course, student, categories)
        storage = _FakeStorage()
        storage.stored["staging/test/notes.pdf"] = b"content"
        principal = _uniadmin_principal(university, uni_admin)
        approve_upload(db, principal, str(upload.id), storage)
        # Second approval attempt
        with pytest.raises(AppError) as exc_info:
            approve_upload(db, principal, str(upload.id), storage)
        assert exc_info.value.status_code == 409


class TestRejectUpload:
    def test_reject_sets_status(self, db, university, course, student, categories, uni_admin):
        upload = _make_upload(db, university, course, student, categories)
        storage = _FakeStorage()
        storage.stored["staging/test/notes.pdf"] = b"x"
        principal = _uniadmin_principal(university, uni_admin)
        reject_upload(db, principal, str(upload.id), "Copyright violation", storage)
        assert upload.status == UploadStatus.REJECTED
        assert "staging/test/notes.pdf" in storage.deleted

    def test_reject_empty_reason_raises(self, db, university, course, student, categories, uni_admin):
        upload = _make_upload(db, university, course, student, categories)
        storage = _FakeStorage()
        principal = _uniadmin_principal(university, uni_admin)
        with pytest.raises(AppError) as exc_info:
            reject_upload(db, principal, str(upload.id), "  ", storage)
        assert exc_info.value.status_code == 422

    def test_cross_university_moderator_blocked(self, db, university, course, student, categories):
        """A moderator from another university cannot moderate this upload."""
        from backend.models.academic import University
        other_uni = University(name="Other", short_name="OT", slug="other", country="ET", city="", is_active=True)
        db.add(other_uni)
        db.flush()
        from backend.models.accounts import User
        from backend.security.passwords import hash_password
        other_mod = User(
            email="othermod@x.local",
            full_name="Other Mod",
            role=Role.MODERATOR,
            university_id=other_uni.id,
            password_hash=hash_password("x"),
            is_active=True,
        )
        db.add(other_mod)
        db.flush()
        upload = _make_upload(db, university, course, student, categories)
        storage = _FakeStorage()
        principal = Principal(
            user_id=str(other_mod.id),
            role=Role.MODERATOR,
            university_id=str(other_uni.id),
            is_active=True,
        )
        with pytest.raises(AppError) as exc_info:
            reject_upload(db, principal, str(upload.id), "nope", storage)
        assert exc_info.value.status_code == 403
