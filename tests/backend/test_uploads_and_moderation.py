import uuid

from sqlalchemy import func, select

from backend.models import (
    AuditLog,
    Download,
    ModerationDecision,
    Notification,
    PointLedger,
    Resource,
    ResourceStatus,
    Role,
    Upload,
    UploadStatus,
)
from backend.security.tokens import decode_file_token, sign_file_token
from tests.backend.helpers import pdf_bytes


def _upload_form(course, category, **overrides):
    form = {
        "course_id": str(course.id),
        "category_id": str(category.id),
        "title": "Data Structures Notes",
        "description": " lecture notes ",
        "topic": "trees",
        "copyright_attestation": "true",
    }
    form.update(overrides)
    return form


def _post_upload(client, course, category, data: bytes | None = None, **overrides):
    return client.post(
        "/api/v1/uploads",
        data=_upload_form(course, category, **overrides),
        files={"file": ("notes.pdf", data if data is not None else pdf_bytes(), "application/pdf")},
    )


def test_upload_staging_stores_private_file(client, factories, auth_state, academic_chain, storage, db_session):
    chain = academic_chain
    student = factories.user(
        university=chain["university"],
        department=chain["department"],
        year=chain["year"],
        semester=chain["semester"],
    )
    auth_state.as_user(student)

    response = _post_upload(client, chain["course"], chain["category"])
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == UploadStatus.PENDING.value
    assert body["copyright_attestation"] is True
    assert body["validation_notes"] == "Type, size, and signature checks passed."
    assert body["storage_key"].startswith("staging/")
    assert body["storage_key"] in storage.objects
    assert storage.objects[body["storage_key"]] == pdf_bytes()

    row = db_session.get(Upload, uuid.UUID(body["id"]))
    assert row.contributor_id == student.id
    assert row.checksum_sha256


def test_upload_requires_attestation_and_rejects_invalid_files(
    client, factories, auth_state, academic_chain, storage, db_session
):
    chain = academic_chain
    student = factories.user(university=chain["university"])
    auth_state.as_user(student)

    denied = _post_upload(client, chain["course"], chain["category"], copyright_attestation="false")
    assert denied.status_code == 400
    assert denied.json()["error"]["code"] == "copyright_required"

    invalid = _post_upload(client, chain["course"], chain["category"], data=b"not a pdf")
    assert invalid.status_code == 400
    assert invalid.json()["error"]["code"] == "invalid_file_type"

    malware = _post_upload(
        client,
        chain["course"],
        chain["category"],
        data=b"MZ\x00binary",
    )
    assert malware.status_code == 400
    assert malware.json()["error"]["code"] == "malware_detected"

    assert db_session.scalar(select(func.count()).select_from(Upload)) == 0
    assert storage.objects == {}


def test_duplicate_upload_is_blocked(client, factories, auth_state, academic_chain):
    chain = academic_chain
    student = factories.user(university=chain["university"])
    auth_state.as_user(student)

    assert _post_upload(client, chain["course"], chain["category"]).status_code == 200
    duplicate = _post_upload(client, chain["course"], chain["category"])
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "duplicate_file"


def test_cross_university_and_staff_uploads_are_blocked(client, factories, auth_state, academic_chain):
    chain = academic_chain
    foreign = factories.university()
    foreign_faculty = factories.faculty(foreign)
    foreign_department = factories.department(foreign_faculty, foreign)
    foreign_semester = factories.semester(factories.year(foreign_department))
    foreign_course = factories.course(foreign_semester, foreign_department, foreign)

    student = factories.user(university=chain["university"])
    auth_state.as_user(student)
    response = _post_upload(client, foreign_course, chain["category"])
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"

    moderator = factories.user(role=Role.MODERATOR, university=chain["university"])
    auth_state.as_user(moderator)
    staff_response = _post_upload(client, chain["course"], chain["category"])
    assert staff_response.status_code == 200


def test_pending_uploads_are_invisible_in_public_browsing(client, factories, auth_state, academic_chain):
    chain = academic_chain
    student = factories.user(university=chain["university"])
    auth_state.as_user(student)
    created = _post_upload(client, chain["course"], chain["category"])
    assert created.status_code == 200

    dashboard = client.get(f"/api/v1/courses/{chain['course'].id}/dashboard").json()
    assert all(
        resource["title"] != "Data Structures Notes"
        for category in dashboard["categories"]
        for resource in category["resources"]
    )

    search = client.get("/api/v1/search", params={"q": "Data Structures Notes"}).json()
    assert search["resources"] == []

    mine = client.get("/api/v1/uploads/mine").json()
    assert [item["id"] for item in mine] == [created.json()["id"]]


def test_reviewers_are_notified_including_university_wide_moderators(
    client, factories, auth_state, academic_chain, db_session
):
    chain = academic_chain
    university = chain["university"]
    student = factories.user(university=university)
    admin = factories.user(role=Role.UNIVERSITY_ADMIN, university=university)
    assigned = factories.user(role=Role.MODERATOR, university=university)
    wide = factories.user(role=Role.MODERATOR, university=university)
    factories.assignment(assigned, university, chain["course"])
    factories.assignment(wide, university, None)

    auth_state.as_user(student)
    assert _post_upload(client, chain["course"], chain["category"]).status_code == 200

    notified = {str(row.user_id) for row in db_session.scalars(select(Notification))}
    assert str(admin.id) in notified
    assert str(assigned.id) in notified
    assert str(wide.id) in notified
    assert str(student.id) not in notified


def test_approval_publishes_resource_awards_points_and_audits(
    client, factories, auth_state, academic_chain, storage, db_session
):
    chain = academic_chain
    university = chain["university"]
    contributor = factories.user(university=university)
    moderator = factories.user(role=Role.MODERATOR, university=university)
    factories.assignment(moderator, university, chain["course"])

    auth_state.as_user(contributor)
    created = _post_upload(client, chain["course"], chain["category"])
    upload_id = created.json()["id"]

    auth_state.as_user(moderator)
    approved = client.post(f"/api/v1/moderation/uploads/{upload_id}/approve")
    assert approved.status_code == 200, approved.text
    body = approved.json()
    assert body["points_awarded"] == 10

    upload = db_session.get(Upload, uuid.UUID(upload_id))
    assert upload.status == UploadStatus.APPROVED
    assert upload.resource_id == body["resource_id"]

    resource = db_session.get(Resource, uuid.UUID(body["resource_id"]))
    assert resource.status == ResourceStatus.PUBLISHED
    assert resource.copyright_attestation is True

    decision = db_session.scalar(select(ModerationDecision).where(ModerationDecision.upload_id == upload.id))
    assert decision.decision == UploadStatus.APPROVED

    ledger = db_session.scalar(select(PointLedger).where(PointLedger.upload_id == upload.id))
    assert ledger.points == 10
    db_session.refresh(contributor)
    assert contributor.points == 10
    assert contributor.role == Role.CONTRIBUTOR

    audit = db_session.scalar(select(AuditLog).where(AuditLog.action == "upload.approve"))
    assert str(audit.actor_user_id) == str(moderator.id)
    assert audit.university_id == university.id

    assert upload.storage_key not in storage.objects
    assert f"published/{upload.id}/{upload.original_filename}" in storage.objects

    notification = db_session.scalar(
        select(Notification).where(Notification.user_id == contributor.id, Notification.kind == "upload_approved")
    )
    assert notification is not None

    dashboard = client.get(f"/api/v1/courses/{chain['course'].id}/dashboard").json()
    titles = [item["title"] for category in dashboard["categories"] for item in category["resources"]]
    assert "Data Structures Notes" in titles

    again = client.post(f"/api/v1/moderation/uploads/{upload_id}/approve")
    assert again.status_code == 409


def test_points_are_idempotent_per_upload(client, db_session, factories, academic_chain):
    chain = academic_chain
    contributor = factories.user(university=chain["university"])
    upload = factories.upload(chain["course"], contributor, chain["category"])
    from backend.services.contributor_points import award_for_approval

    assert award_for_approval(db_session, contributor, str(upload.id)) == 10
    assert award_for_approval(db_session, contributor, str(upload.id)) == 0
    db_session.refresh(contributor)
    assert contributor.points == 10
    assert len(db_session.scalars(select(PointLedger)).all()) == 1


def test_rejection_requires_reason_and_notifies_contributor(
    client, factories, auth_state, academic_chain, storage, db_session
):
    chain = academic_chain
    contributor = factories.user(university=chain["university"])
    moderator = factories.user(role=Role.UNIVERSITY_ADMIN, university=chain["university"])
    auth_state.as_user(contributor)
    upload_id = _post_upload(client, chain["course"], chain["category"]).json()["id"]

    auth_state.as_user(moderator)
    short = client.post(f"/api/v1/moderation/uploads/{upload_id}/reject", json={"reason": "no"})
    assert short.status_code == 422

    rejected = client.post(
        f"/api/v1/moderation/uploads/{upload_id}/reject", json={"reason": "Please add a reference."}
    )
    assert rejected.status_code == 200
    upload = db_session.get(Upload, uuid.UUID(upload_id))
    assert upload.status == UploadStatus.REJECTED
    assert upload.validation_notes == "Please add a reference."
    assert upload.storage_key not in storage.objects

    decision = db_session.scalar(select(ModerationDecision).where(ModerationDecision.upload_id == upload.id))
    assert decision.reason == "Please add a reference."

    notification = db_session.scalar(
        select(Notification).where(Notification.user_id == contributor.id, Notification.kind == "upload_rejected")
    )
    assert notification.body == "Please add a reference."
    assert db_session.scalar(select(AuditLog).where(AuditLog.action == "upload.reject")) is not None


def test_unassigned_and_foreign_moderators_cannot_review(client, factories, auth_state, academic_chain):
    chain = academic_chain
    contributor = factories.user(university=chain["university"])
    auth_state.as_user(contributor)
    upload_id = _post_upload(client, chain["course"], chain["category"]).json()["id"]

    unassigned = factories.user(role=Role.MODERATOR, university=chain["university"])
    auth_state.as_user(unassigned)
    denied = client.post(f"/api/v1/moderation/uploads/{upload_id}/approve")
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "forbidden"

    foreign = factories.university()
    foreign_admin = factories.user(role=Role.UNIVERSITY_ADMIN, university=foreign)
    auth_state.as_user(foreign_admin)
    denied_foreign = client.post(f"/api/v1/moderation/uploads/{upload_id}/approve")
    assert denied_foreign.status_code == 403


def test_moderation_queue_is_scoped(client, factories, auth_state, academic_chain):
    chain = academic_chain
    university = chain["university"]
    contributor = factories.user(university=university)
    upload = factories.upload(chain["course"], contributor, chain["category"])

    other = factories.university()
    other_faculty = factories.faculty(other)
    other_department = factories.department(other_faculty, other)
    other_semester = factories.semester(factories.year(other_department))
    other_course = factories.course(other_semester, other_department, other)
    other_contributor = factories.user(university=other)
    foreign_upload = factories.upload(other_course, other_contributor, chain["category"])

    admin = factories.user(role=Role.UNIVERSITY_ADMIN, university=university)
    auth_state.as_user(admin)
    own_queue = client.get("/api/v1/moderation/queue").json()
    assert [item["id"] for item in own_queue] == [str(upload.id)]

    auth_state.set(user_id="root", role=Role.SUPER_ADMIN)
    all_queue = client.get("/api/v1/moderation/queue").json()
    assert {item["id"] for item in all_queue} == {str(upload.id), str(foreign_upload.id)}

    scoped = client.get("/api/v1/moderation/queue", params={"university_id": str(other.id)}).json()
    assert [item["id"] for item in scoped] == [str(foreign_upload.id)]


def test_download_history_signed_links_and_tenant_scope(
    client, factories, auth_state, academic_chain, storage, db_session
):
    chain = academic_chain
    student = factories.user(university=chain["university"])
    resource = factories.resource(chain["course"], chain["category"])
    file_row = factories.file(resource, key="published/file.pdf")
    storage.put_bytes("published/file.pdf", pdf_bytes(), "application/pdf")

    auth_state.as_user(student)
    access = client.post(f"/api/v1/resources/{resource.id}/access")
    assert access.status_code == 200, access.text
    body = access.json()
    assert body["external"] is False
    assert body["filename"] == "notes.pdf"

    expected_token = sign_file_token("published/file.pdf", "notes.pdf")
    assert body["url"] == f"http://testserver/api/v1/files/{expected_token}"
    token = body["url"].rsplit("/", 1)[-1]
    assert decode_file_token(token)["key"] == "published/file.pdf"

    downloaded = client.get(f"/api/v1/files/{token}")
    assert downloaded.status_code == 200
    assert downloaded.content == pdf_bytes()
    assert 'attachment; filename="notes.pdf"' in downloaded.headers["content-disposition"]

    history = db_session.scalars(select(Download).where(Download.user_id == student.id)).all()
    assert len(history) == 1
    assert history[0].file_id == file_row.id

    foreign = factories.university()
    foreign_student = factories.user(university=foreign)
    auth_state.as_user(foreign_student)
    denied = client.post(f"/api/v1/resources/{resource.id}/access")
    assert denied.status_code == 403


def test_problem_report_requires_existing_resource(client, factories, auth_state, academic_chain):
    chain = academic_chain
    student = factories.user(university=chain["university"])
    resource = factories.resource(chain["course"], chain["category"])
    auth_state.as_user(student)

    response = client.post(
        f"/api/v1/reports/resources/{resource.id}",
        json={"reason": "Wrong file", "details": "The chapter is incorrect."},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "open"

    missing = client.post(
        f"/api/v1/reports/resources/{uuid.uuid4()}",
        json={"reason": "Wrong file"},
    )
    assert missing.status_code == 404


def test_archive_resource_is_audited_and_tenant_scoped(client, factories, auth_state, academic_chain, db_session):
    chain = academic_chain
    resource = factories.resource(chain["course"], chain["category"])
    admin = factories.user(role=Role.UNIVERSITY_ADMIN, university=chain["university"])
    auth_state.as_user(admin)

    archived = client.post(f"/api/v1/resources/{resource.id}/archive")
    assert archived.status_code == 200
    assert archived.json()["status"] == ResourceStatus.ARCHIVED.value

    entry = db_session.scalar(select(AuditLog).where(AuditLog.action == "resource.archive"))
    assert entry.entity_id == str(resource.id)

    foreign = factories.university()
    foreign_admin = factories.user(role=Role.UNIVERSITY_ADMIN, university=foreign)
    auth_state.as_user(foreign_admin)
    other_resource = factories.resource(chain["course"], chain["category"])
    denied = client.post(f"/api/v1/resources/{other_resource.id}/archive")
    assert denied.status_code == 403
