import uuid

from sqlalchemy import select

from backend.models import Notification, RequestStatus, ResourceStatus, Role
from backend.services.notifications import notify
from tests.backend.helpers import pdf_bytes


def _request_payload(course, title="Missing notes", **overrides):
    payload = {"course_id": str(course.id), "title": title, "details": "Please upload it."}
    payload.update(overrides)
    return payload


def test_request_creation_deduplication_and_contributor_notification(client, factories, auth_state, academic_chain, db_session):
    chain = academic_chain
    requester = factories.user(
        university=chain["university"],
        department=chain["department"],
        semester=chain["semester"],
    )
    second = factories.user(
        university=chain["university"],
        department=chain["department"],
        semester=chain["semester"],
    )
    auth_state.as_user(requester)

    first = client.post("/api/v1/requests", json=_request_payload(chain["course"]))
    assert first.status_code == 200, first.text
    assert first.json()["status"] == RequestStatus.OPEN.value

    auth_state.as_user(second)
    duplicate = client.post("/api/v1/requests", json=_request_payload(chain["course"], title="  missing   NOTES "))
    assert duplicate.status_code == 200
    assert duplicate.json()["status"] == RequestStatus.DUPLICATE.value
    assert duplicate.json()["duplicate_of_id"] == first.json()["id"]

    notices = db_session.scalars(
        select(Notification).where(Notification.kind == "material_requested")
    ).all()
    assert {str(row.user_id) for row in notices} == {str(second.id)}


def test_request_creation_respects_university_scope(client, factories, auth_state, academic_chain):
    foreign = factories.university()
    foreign_faculty = factories.faculty(foreign)
    foreign_department = factories.department(foreign_faculty, foreign)
    foreign_semester = factories.semester(factories.year(foreign_department))
    foreign_course = factories.course(foreign_semester, foreign_department, foreign)

    student = factories.user(university=academic_chain["university"])
    auth_state.as_user(student)
    response = client.post("/api/v1/requests", json=_request_payload(foreign_course))
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"


def test_request_listing_is_scoped_and_mine_is_own(client, factories, auth_state, academic_chain):
    chain = academic_chain
    university = chain["university"]
    student = factories.user(university=university)
    other_student = factories.user(university=university)
    foreign = factories.university()
    foreign_student = factories.user(university=foreign)

    own = factories.request(chain["course"], student, title="Own request", normalized_title="own request")
    other = factories.request(chain["course"], other_student, title="Other request", normalized_title="other request")

    auth_state.as_user(student)
    visible = client.get("/api/v1/requests").json()
    assert {item["id"] for item in visible} == {str(own.id), str(other.id)}

    mine = client.get("/api/v1/requests", params={"mine": "true"}).json()
    assert [item["id"] for item in mine] == [str(own.id)]

    with_foreign_filter = client.get(
        "/api/v1/requests", params={"university_id": str(foreign.id)}
    )
    assert with_foreign_filter.status_code == 403

    auth_state.as_user(foreign_student)
    assert client.get("/api/v1/requests").json() == []

    auth_state.anonymous()
    assert client.get("/api/v1/requests").status_code == 403


def test_cancel_request_is_owner_only(client, factories, auth_state, academic_chain):
    chain = academic_chain
    owner = factories.user(university=chain["university"])
    stranger = factories.user(university=chain["university"])
    item = factories.request(chain["course"], owner)

    auth_state.as_user(stranger)
    denied = client.post(f"/api/v1/requests/{item.id}/cancel")
    assert denied.status_code == 403

    auth_state.as_user(owner)
    cancelled = client.post(f"/api/v1/requests/{item.id}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == RequestStatus.CANCELLED.value

    again = client.post(f"/api/v1/requests/{item.id}/cancel")
    assert again.status_code == 409


def test_approved_upload_fulfills_linked_request(client, factories, auth_state, academic_chain):
    chain = academic_chain
    university = chain["university"]
    requester = factories.user(university=university)
    contributor = factories.user(university=university)
    moderator = factories.user(role=Role.UNIVERSITY_ADMIN, university=university)
    item = factories.request(chain["course"], requester)

    auth_state.as_user(contributor)
    uploaded = client.post(
        "/api/v1/uploads",
        data={
            "course_id": str(chain["course"].id),
            "category_id": str(chain["category"].id),
            "title": "Fulfilling file",
            "copyright_attestation": "true",
            "request_id": str(item.id),
        },
        files={"file": ("notes.pdf", pdf_bytes("fulfillment"), "application/pdf")},
    )
    assert uploaded.status_code == 200

    auth_state.as_user(moderator)
    approved = client.post(f"/api/v1/moderation/uploads/{uploaded.json()['id']}/approve")
    assert approved.status_code == 200

    auth_state.as_user(requester)
    requests = client.get("/api/v1/requests", params={"mine": "true"}).json()
    assert requests[0]["status"] == RequestStatus.FULFILLED.value
    assert requests[0]["fulfilled_resource_id"] == approved.json()["resource_id"]


def test_search_returns_published_resources_and_hierarchy_filters(client, factories, academic_chain):
    chain = academic_chain
    published = factories.resource(chain["course"], chain["category"], title="Published notes")
    factories.resource(chain["course"], chain["category"], status=ResourceStatus.DRAFT, title="Draft notes")

    results = client.get("/api/v1/search", params={"q": "notes"}).json()
    assert results["query"] == "notes"
    assert {item["id"] for item in results["resources"]} == {str(published.id)}

    filtered = client.get(
        "/api/v1/search",
        params={"q": "notes", "university_id": str(chain["university"].id), "category_id": str(chain["category"].id)},
    ).json()
    assert len(filtered["resources"]) == 1
    assert filtered["courses"] == []

    unmatched = client.get(
        "/api/v1/search", params={"q": "notes", "university_id": str(uuid.uuid4())}
    ).json()
    assert unmatched["resources"] == []

    invalid = client.get("/api/v1/search", params={"q": "notes", "limit": 0})
    assert invalid.status_code == 422


def test_notification_preferences_and_read_ownership(client, factories, auth_state, db_session):
    user = factories.user(university=None)
    opt_out = factories.user(university=None, active=True)
    opt_out.notify_requests = False
    db_session.flush()

    delivered = notify(db_session, user, kind="test", title="Yes", body="body", preference="requests")
    suppressed = notify(db_session, opt_out, kind="test", title="No", body="body", preference="requests")
    db_session.flush()
    assert delivered is not None
    assert suppressed is None

    notification = factories.notification(user)
    auth_state.as_user(user)
    listed = client.get("/api/v1/notifications").json()
    assert {item["id"] for item in listed} >= {str(notification.id)}

    marked = client.post(f"/api/v1/notifications/{notification.id}/read")
    assert marked.status_code == 200
    assert marked.json()["read_at"] is not None

    other = factories.user()
    auth_state.as_user(other)
    denied = client.post(f"/api/v1/notifications/{notification.id}/read")
    assert denied.status_code == 404


def test_settings_scope_and_points_are_super_admin_only(client, factories, auth_state, academic_chain):
    chain = academic_chain
    university = chain["university"]
    foreign = factories.university()
    admin = factories.user(role=Role.UNIVERSITY_ADMIN, university=university)
    super_admin = factories.user(role=Role.SUPER_ADMIN)

    auth_state.as_user(admin)
    denied = client.get("/api/v1/settings", params={"university_id": str(foreign.id)})
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "forbidden"

    own = client.get("/api/v1/settings")
    assert own.status_code == 200
    assert own.json()["university_id"] == str(university.id)

    points = client.patch("/api/v1/settings", json={"points_per_approval": 25})
    assert points.status_code == 403

    auth_state.as_user(super_admin)
    updated = client.patch("/api/v1/settings", json={"points_per_approval": 25})
    assert updated.status_code == 200
    assert updated.json()["points_per_approval"] == 25


def test_analytics_overview_is_university_scoped(client, factories, auth_state, academic_chain):
    chain = academic_chain
    university = chain["university"]
    factory_two = factories.university()
    faculty_two = factories.faculty(factory_two)
    department_two = factories.department(faculty_two, factory_two)
    semester_two = factories.semester(factories.year(department_two))
    course_two = factories.course(semester_two, department_two, factory_two)
    category_two = factories.category(factory_two)

    factories.user(university=university, role=Role.STUDENT)
    factories.user(university=factory_two, role=Role.STUDENT)
    factories.resource(chain["course"], chain["category"])
    factories.resource(course_two, category_two)

    admin = factories.user(role=Role.UNIVERSITY_ADMIN, university=university)
    auth_state.as_user(admin)
    overview = client.get("/api/v1/analytics/overview").json()
    assert overview["published_resources"] == 1
    assert overview["students"] == 1

    auth_state.set(user_id="root", role=Role.SUPER_ADMIN)
    all_overview = client.get("/api/v1/analytics/overview").json()
    assert all_overview["published_resources"] == 2
    assert all_overview["students"] == 2
