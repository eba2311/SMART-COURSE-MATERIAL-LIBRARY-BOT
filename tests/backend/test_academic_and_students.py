from sqlalchemy import select

from backend.models import AuditLog, Download, Role


def test_public_hierarchy_honours_active_only(client, factories):
    active = factories.university(name="Active University")
    archived = factories.university(name="Archived University", active=False)

    visible = client.get("/api/v1/universities").json()
    assert {item["id"] for item in visible} == {str(active.id)}

    everything = client.get("/api/v1/universities?active_only=false").json()
    assert {item["id"] for item in everything} == {str(active.id), str(archived.id)}

    faculty = factories.faculty(active)
    hidden_faculty = factories.faculty(active, active=False)
    faculties = client.get(f"/api/v1/universities/{active.id}/faculties").json()
    assert [item["id"] for item in faculties] == [str(faculty.id)]
    assert str(hidden_faculty.id) not in {item["id"] for item in faculties}


def test_hierarchy_navigation_chain(client, factories, academic_chain):
    chain = academic_chain
    university = chain["university"]

    departments = client.get(f"/api/v1/universities/{university.id}/faculties").json()
    assert departments[0]["id"] == str(chain["faculty"].id)

    department_rows = client.get(f"/api/v1/faculties/{chain['faculty'].id}/departments").json()
    assert department_rows[0]["id"] == str(chain["department"].id)

    years = client.get(f"/api/v1/departments/{chain['department'].id}/years").json()
    assert years[0]["id"] == str(chain["year"].id)

    semesters = client.get(f"/api/v1/years/{chain['year'].id}/semesters").json()
    assert semesters[0]["id"] == str(chain["semester"].id)

    courses = client.get(f"/api/v1/courses?university_id={university.id}").json()
    assert courses[0]["id"] == str(chain["course"].id)

    course = client.get(f"/api/v1/courses/{chain['course'].id}").json()
    assert course["code"] == chain["course"].code

    chapter = factories.chapter(chain["course"])
    chapters = client.get(f"/api/v1/courses/{chain['course'].id}/chapters").json()
    assert chapters[0]["id"] == str(chapter.id)

    categories = client.get(f"/api/v1/universities/{university.id}/categories").json()
    assert categories[0]["id"] == str(chain["category"].id)


def test_only_super_admin_creates_universities(client, auth_state, academic_chain):
    auth_state.set(user_id="admin", role=Role.UNIVERSITY_ADMIN, university_id=str(academic_chain["university"].id))
    denied = client.post(
        "/api/v1/universities",
        json={"name": "New University", "short_name": "NEWU"},
    )
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "forbidden"

    auth_state.set(user_id="root", role=Role.SUPER_ADMIN)
    created = client.post(
        "/api/v1/universities",
        json={"name": "New University", "short_name": "NEWU", "city": "Addis Ababa"},
    )
    assert created.status_code == 200, created.text
    assert created.json()["slug"] == "newu"


def test_staff_mutations_are_audited(db_session, client, auth_state):
    auth_state.set(user_id="root", role=Role.SUPER_ADMIN)
    response = client.post(
        "/api/v1/universities",
        json={"name": "Audit University", "short_name": "AUDITU"},
    )
    assert response.status_code == 200
    entry = db_session.scalar(select(AuditLog).where(AuditLog.action == "university.create"))
    assert entry is not None
    assert entry.actor_user_id == "root"
    assert entry.entity_type == "university"


def test_university_admin_cannot_create_faculty_elsewhere(client, auth_state, factories, academic_chain):
    own = academic_chain["university"]
    foreign_university = factories.university(name="Foreign University")

    auth_state.set(user_id="admin", role=Role.UNIVERSITY_ADMIN, university_id=str(own.id))
    denied = client.post(
        "/api/v1/faculties",
        json={"university_id": str(foreign_university.id), "name": "Foreign Faculty", "code": "FF"},
    )
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "forbidden"

    allowed = client.post(
        "/api/v1/faculties",
        json={"university_id": str(own.id), "name": "My Faculty", "code": "MF"},
    )
    assert allowed.status_code == 200


def test_registration_requires_matching_telegram_identity(client, auth_state, academic_chain):
    chain = academic_chain
    auth_state.set(telegram_id=7001, role=Role.STUDENT)
    payload = {
        "telegram_id": 7002,
        "full_name": "Ada Lovelace",
        "university_id": str(chain["university"].id),
        "department_id": str(chain["department"].id),
        "academic_year_id": str(chain["year"].id),
        "semester_id": str(chain["semester"].id),
    }
    denied = client.post("/api/v1/students/register", json=payload)
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "forbidden"

    payload["telegram_id"] = 7001
    registered = client.post("/api/v1/students/register", json=payload)
    assert registered.status_code == 200, registered.text
    assert registered.json()["full_name"] == "Ada Lovelace"
    assert registered.json()["university_id"] == str(chain["university"].id)


def test_registration_rejects_cross_university_profile(client, auth_state, factories, academic_chain):
    other = factories.university()
    other_faculty = factories.faculty(other)
    foreign_department = factories.department(other_faculty, other)
    chain = academic_chain
    auth_state.set(telegram_id=7003, role=Role.STUDENT)

    response = client.post(
        "/api/v1/students/register",
        json={
            "telegram_id": 7003,
            "full_name": "Grace Hopper",
            "university_id": str(chain["university"].id),
            "department_id": str(foreign_department.id),
            "academic_year_id": str(chain["year"].id),
            "semester_id": str(chain["semester"].id),
        },
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_profile_update_and_personal_dashboard(client, factories, auth_state, academic_chain, db_session):
    chain = academic_chain
    student = factories.user(
        university=chain["university"],
        department=chain["department"],
        year=chain["year"],
        semester=chain["semester"],
        telegram_id=7004,
    )
    factories.notification(student)
    factories.notification(student, read=True)
    category = chain["category"]
    resource = factories.resource(chain["course"], category)
    db_session.add(Download(user_id=student.id, resource_id=resource.id))
    db_session.flush()
    auth_state.as_user(student)

    profile = client.get("/api/v1/students/me")
    assert profile.status_code == 200
    assert profile.json()["telegram_id"] == 7004

    dashboard = client.get("/api/v1/students/me/dashboard").json()
    assert dashboard["download_count"] == 1
    assert dashboard["unread_notification_count"] == 1
    assert {item["id"] for item in dashboard["relevant_courses"]} == {str(chain["course"].id)}

    updated = client.patch(
        "/api/v1/students/me",
        json={"full_name": "Updated Name", "notify_uploads": False},
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Updated Name"
    assert updated.json()["notify_uploads"] is False


def test_admin_login_issues_bearer_token(client, factories):
    from backend.security.tokens import decode_access_token

    factories.user(role=Role.SUPER_ADMIN, email="root@scml.test", password="strong-password")
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "root@scml.test", "password": "strong-password"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert decode_access_token(body["access_token"])["role"] == "super_admin"

    denied = client.post(
        "/api/v1/auth/login",
        json={"email": "root@scml.test", "password": "wrong-password"},
    )
    assert denied.status_code == 401
