"""Tests for the contributor points service — REQ-009."""

from backend.models.contributions import PointLedger, Upload
from backend.models.enums import Role, ScanStatus, UploadStatus
from backend.services.contributor_points import award_for_approval


def _dummy_upload(db, university, course, student, categories) -> Upload:
    category = categories[0]
    upload = Upload(
        university_id=university.id,
        course_id=course.id,
        contributor_id=student.id,
        category_id=category.id,
        title="Upload",
        description="",
        topic="",
        original_filename="f.pdf",
        content_type="application/pdf",
        size_bytes=100,
        checksum_sha256="deadbeef",
        storage_key="staging/x/f.pdf",
        status=UploadStatus.APPROVED,
        copyright_attestation=True,
        validation_notes="",
        malware_scan_status=ScanStatus.CLEAN,
    )
    db.add(upload)
    db.flush()
    return upload


class TestAwardForApproval:
    def test_awards_points_once(self, db, university, course, student, categories):
        upload = _dummy_upload(db, university, course, student, categories)
        awarded = award_for_approval(db, student, str(upload.id))
        assert awarded > 0
        assert student.points == awarded

    def test_idempotent_second_call_returns_zero(self, db, university, course, student, categories):
        upload = _dummy_upload(db, university, course, student, categories)
        award_for_approval(db, student, str(upload.id))
        second = award_for_approval(db, student, str(upload.id))
        assert second == 0  # already awarded

    def test_student_promoted_to_contributor(self, db, university, course, student, categories):
        assert student.role == Role.STUDENT
        upload = _dummy_upload(db, university, course, student, categories)
        award_for_approval(db, student, str(upload.id))
        assert student.role == Role.CONTRIBUTOR

    def test_contributor_keeps_role(self, db, university, course, student, categories):
        student.role = Role.CONTRIBUTOR
        db.flush()
        upload = _dummy_upload(db, university, course, student, categories)
        award_for_approval(db, student, str(upload.id))
        assert student.role == Role.CONTRIBUTOR

    def test_ledger_entry_created(self, db, university, course, student, categories):
        upload = _dummy_upload(db, university, course, student, categories)
        award_for_approval(db, student, str(upload.id))
        from sqlalchemy import select
        ledger = db.scalar(select(PointLedger).where(PointLedger.upload_id == upload.id))
        assert ledger is not None
        assert ledger.points > 0
        assert ledger.user_id == student.id
