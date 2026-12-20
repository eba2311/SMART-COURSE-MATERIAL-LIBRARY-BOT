"""
pytest fixtures for SCML backend tests.

Uses SQLite in-memory — no running PostgreSQL required.
PostgreSQL-specific features (full-text search) are bypassed in SQLite mode;
the search repository falls back to ILIKE automatically.

Environment variables are set by the root conftest.py before this runs.
"""
import uuid
from dataclasses import dataclass

import pytest

from backend.config import get_settings

get_settings.cache_clear()  # pick up env vars set by root conftest

from sqlalchemy.dialects.postgresql import UUID as PG_UUID

# ─────────────────────────────────────────────────────────────────────────────
# SQLite UUID compatibility (SQLAlchemy 2.x)
#
# `postgresql.UUID(as_uuid=True)` is `sqltypes.UUID` in SQLAlchemy 2.x.  Its
# character-based processors call `value.hex`, so passing a plain string id
# (as many tests do) raises AttributeError.  Patch the *processor factories*
# used by SQLAlchemy 2.x rather than the old TypeDecorator hooks; PostgreSQL
# keeps the original behaviour because the patch only applies to SQLite.
# ─────────────────────────────────────────────────────────────────────────────
_orig_uuid_bind_processor = PG_UUID.bind_processor
_orig_uuid_result_processor = PG_UUID.result_processor


def _uuid_bind_processor(self, dialect):
    if dialect.name != "sqlite":
        return _orig_uuid_bind_processor(self, dialect)

    def process(value):
        if value is None:
            return None
        return str(value)

    return process


def _uuid_result_processor(self, dialect, coltype):
    if dialect.name != "sqlite":
        return _orig_uuid_result_processor(self, dialect, coltype)

    def process(value):
        if value is None:
            return None
        try:
            return uuid.UUID(str(value))
        except (ValueError, TypeError, AttributeError):
            return value

    return process


PG_UUID.bind_processor = _uuid_bind_processor
PG_UUID.result_processor = _uuid_result_processor

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from backend import db as app_db
from backend.db import get_db
from backend.main import app
from backend.models.academic import (
    AcademicYear,
    Chapter,
    Course,
    Department,
    Faculty,
    Semester,
    University,
)
from backend.models.accounts import ModeratorAssignment, User
from backend.models.activity import Notification, ResourceRequest
from backend.models.base import Base
from backend.models.contributions import Upload
from backend.models.enums import (
    RequestStatus,
    ResourceStatus,
    Role,
    ScanStatus,
    UploadStatus,
)
from backend.models.resources import Resource, ResourceCategory, ResourceFile
from backend.security.passwords import hash_password
from backend.services.storage import StorageService
from backend.utils import build_search_text

# ─────────────────────────────────────────────────────────────────────────────
# In-memory SQLite engine – shared across the whole test session
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture()
def engine():
    eng = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(eng, "connect")
    def set_pragmas(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(eng)
    try:
        yield eng
    finally:
        Base.metadata.drop_all(eng)
        eng.dispose()


@pytest.fixture()
def db_session(engine):
    """Fresh session per test; tables are recreated per-test via engine fixture."""
    session = Session(engine, autoflush=False, autocommit=False)
    try:
        yield session
    finally:
        session.rollback()
        session.close()


# Alias used by some legacy test files
@pytest.fixture()
def db(db_session):
    return db_session


# ─────────────────────────────────────────────────────────────────────────────
# In-memory storage stub
# ─────────────────────────────────────────────────────────────────────────────

class FakeStorage(StorageService):
    """In-memory storage that records operations without touching the filesystem."""

    def __init__(self):
        self.objects: dict[str, bytes] = {}
        self.deleted: list[str] = []

    def ensure_ready(self): pass

    def put_bytes(self, key: str, data: bytes, content_type: str) -> None:
        self.objects[key] = data

    def copy(self, src: str, dst: str, content_type: str) -> None:
        self.objects[dst] = self.objects.get(src, b"content")

    def read_bytes(self, key: str) -> bytes:
        return self.objects[key]

    def delete(self, key: str) -> None:
        self.deleted.append(key)
        self.objects.pop(key, None)

    def signed_url(self, key: str, filename: str) -> str:
        from backend.security.tokens import sign_file_token
        token = sign_file_token(key, filename)
        return f"http://testserver/api/v1/files/{token}"


@pytest.fixture()
def storage():
    return FakeStorage()


# ─────────────────────────────────────────────────────────────────────────────
# Auth state – injected into the TestClient via dependency override
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class AuthState:
    _user_id: str | None = None
    _telegram_id: int | None = None
    _role: Role = Role.STUDENT
    _university_id: str | None = None

    def set(self, *, user_id: str | None = None, telegram_id: int | None = None,
            role: Role = Role.STUDENT, university_id: str | None = None):
        self._user_id = user_id
        self._telegram_id = telegram_id
        self._role = role
        self._university_id = university_id

    def as_user(self, user: User):
        self._user_id = str(user.id)
        self._telegram_id = user.telegram_id
        self._role = user.role
        self._university_id = str(user.university_id) if user.university_id else None

    def anonymous(self):
        self._user_id = None
        self._telegram_id = None
        self._role = Role.STUDENT
        self._university_id = None


# ─────────────────────────────────────────────────────────────────────────────
# TestClient wired to in-memory DB and fake storage
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture()
def auth_state():
    return AuthState()


@pytest.fixture()
def client(db_session, storage, auth_state, engine):
    from sqlalchemy.orm import sessionmaker

    import backend.main as main_mod
    from backend.security.auth import get_principal
    from backend.security.rbac import Principal
    from backend.services.storage import get_storage as _get_storage

    # Ensure app lifespan/bootstrap uses the same in-memory test DB.
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, class_=Session)
    old_session_local = main_mod.SessionLocal
    old_engine = app_db._engine
    old_factory = app_db._session_factory
    app_db._engine = engine
    app_db._session_factory = TestingSessionLocal
    main_mod.SessionLocal = TestingSessionLocal

    def override_db():
        yield db_session

    def override_principal():
        if auth_state._user_id is None and auth_state._telegram_id is None:
            from fastapi import HTTPException
            raise HTTPException(status_code=403, detail="Authentication required")
        return Principal(
            user_id=auth_state._user_id,
            telegram_id=auth_state._telegram_id,
            role=auth_state._role,
            university_id=auth_state._university_id,
            is_active=True,
        )

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_principal] = override_principal
    app.dependency_overrides[_get_storage] = lambda: storage

    # Lifespan runs bootstrap against the same in-memory test engine.
    try:
        with TestClient(app, raise_server_exceptions=False) as c:
            db_session.expire_all()
            yield c
    finally:
        app.dependency_overrides.clear()
        main_mod.SessionLocal = old_session_local
        app_db._engine = old_engine
        app_db._session_factory = old_factory


# ─────────────────────────────────────────────────────────────────────────────
# Factories – build model objects inside the current db_session
# ─────────────────────────────────────────────────────────────────────────────

class Factories:
    _counter = 0

    def __init__(self, session: Session, storage: FakeStorage):
        self._session = session
        self._storage = storage

    def _id(self) -> int:
        Factories._counter += 1
        return Factories._counter

    def university(self, name: str = "", *, active: bool = True) -> University:
        n = self._id()
        u = University(
            name=name or f"University {n}",
            short_name=f"U{n}",
            slug=f"u{n}",
            country="Ethiopia",
            city="Test",
            is_active=active,
        )
        self._session.add(u)
        self._session.flush()
        return u

    def faculty(self, university: University, *, active: bool = True) -> Faculty:
        n = self._id()
        f = Faculty(university_id=university.id, name=f"Faculty {n}", code=f"F{n}", is_active=active)
        self._session.add(f)
        self._session.flush()
        return f

    def department(self, faculty: Faculty, university: University, *, active: bool = True) -> Department:
        n = self._id()
        d = Department(
            faculty_id=faculty.id, university_id=university.id,
            name=f"Department {n}", code=f"D{n}", is_active=active,
        )
        self._session.add(d)
        self._session.flush()
        return d

    def year(self, department: Department, *, level: int = 1) -> AcademicYear:
        y = AcademicYear(
            department_id=department.id, university_id=department.university_id,
            label=f"Year {level}", level=level, is_active=True,
        )
        self._session.add(y)
        self._session.flush()
        return y

    def semester(self, year: AcademicYear, *, sort_order: int = 1) -> Semester:
        n = self._id()
        s = Semester(
            academic_year_id=year.id, department_id=year.department_id,
            university_id=year.university_id, name=f"Semester {n}",
            sort_order=sort_order, is_active=True,
        )
        self._session.add(s)
        self._session.flush()
        return s

    def course(self, semester: Semester, department: Department, university: University,
               *, code: str = "", name: str = "") -> Course:
        n = self._id()
        c = Course(
            semester_id=semester.id, department_id=department.id, university_id=university.id,
            code=code or f"CS{n}", name=name or f"Course {n}", description="",
            is_active=True,
            search_text=build_search_text(code or f"CS{n}", name or f"Course {n}"),
        )
        self._session.add(c)
        self._session.flush()
        return c

    def chapter(self, course: Course, *, title: str = "", sort_order: int = 1) -> Chapter:
        n = self._id()
        ch = Chapter(
            course_id=course.id, university_id=course.university_id,
            title=title or f"Chapter {n}", description="",
            sort_order=sort_order, is_active=True,
        )
        self._session.add(ch)
        self._session.flush()
        return ch

    def category(self, university: University | None = None, *, name: str = "") -> ResourceCategory:
        n = self._id()
        cat = ResourceCategory(
            university_id=university.id if university else None,
            slug=f"category-{n}",
            name=name or f"Category {n}",
            description="",
            is_active=True,
        )
        self._session.add(cat)
        self._session.flush()
        return cat

    def user(self, *, university: University | None = None, department: Department | None = None,
             year: AcademicYear | None = None, semester: Semester | None = None,
             role: Role = Role.STUDENT, telegram_id: int | None = None,
             email: str = "", password: str = "test-password",
             active: bool = True) -> User:
        n = self._id()
        u = User(
            telegram_id=telegram_id or (10000 + n),
            full_name=f"User {n}",
            email=email or f"user{n}@test.local",
            password_hash=hash_password(password) if password else None,
            role=role,
            university_id=university.id if university else None,
            department_id=department.id if department else None,
            academic_year_id=year.id if year else None,
            semester_id=semester.id if semester else None,
            is_active=active,
        )
        self._session.add(u)
        self._session.flush()
        return u

    def assignment(self, moderator: User, university: University, course: Course | None) -> ModeratorAssignment:
        a = ModeratorAssignment(
            user_id=moderator.id,
            university_id=university.id,
            course_id=course.id if course else None,
        )
        self._session.add(a)
        self._session.flush()
        return a

    def resource(self, course: Course, category: ResourceCategory, *,
                 title: str = "Test Resource", status: ResourceStatus = ResourceStatus.PUBLISHED) -> Resource:
        r = Resource(
            university_id=course.university_id,
            course_id=course.id,
            category_id=category.id,
            title=title,
            description="",
            topic="",
            status=status,
            copyright_attestation=True,
            search_text=build_search_text(title, str(course.code)),
        )
        self._session.add(r)
        self._session.flush()
        return r

    def file(self, resource: Resource, *, key: str = "published/file.pdf") -> ResourceFile:
        f = ResourceFile(
            resource_id=resource.id,
            version=1,
            storage_key=key,
            original_filename="notes.pdf",
            content_type="application/pdf",
            size_bytes=len(pdf_bytes()),
            checksum_sha256="abc123",
            is_current=True,
        )
        self._session.add(f)
        self._session.flush()
        return f

    def upload(self, course: Course, contributor: User, category: ResourceCategory,
               *, status: UploadStatus = UploadStatus.PENDING) -> Upload:
        n = self._id()
        u = Upload(
            university_id=course.university_id,
            course_id=course.id,
            contributor_id=contributor.id,
            category_id=category.id,
            title=f"Upload {n}",
            description="",
            topic="",
            original_filename="notes.pdf",
            content_type="application/pdf",
            size_bytes=len(pdf_bytes()),
            checksum_sha256=f"checksum{n}",
            storage_key=f"staging/{n}/notes.pdf",
            status=status,
            copyright_attestation=True,
            validation_notes="",
            malware_scan_status=ScanStatus.CLEAN,
        )
        self._session.add(u)
        self._session.flush()
        # Put a file in the fake storage so approve can read it
        self._storage.objects[u.storage_key] = pdf_bytes()
        return u

    def request(self, course: Course, requester: User, *,
                title: str = "Missing notes", normalized_title: str = "missing notes") -> ResourceRequest:
        r = ResourceRequest(
            university_id=course.university_id,
            course_id=course.id,
            requester_id=requester.id,
            title=title,
            normalized_title=normalized_title,
            details="",
            status=RequestStatus.OPEN,
        )
        self._session.add(r)
        self._session.flush()
        return r

    def notification(self, user: User, *, read: bool = False) -> Notification:
        from backend.utils import utcnow
        n = Notification(
            user_id=user.id,
            kind="test",
            title="Test notification",
            body="Body",
            payload_json="{}",
            read_at=utcnow() if read else None,
        )
        self._session.add(n)
        self._session.flush()
        return n


@pytest.fixture()
def factories(db_session, storage):
    return Factories(db_session, storage)


# ─────────────────────────────────────────────────────────────────────────────
# academic_chain – a complete university → course fixture used by most tests
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture()
def academic_chain(db_session, factories):
    """Build a complete academic hierarchy with one global category."""
    university = factories.university(name="Chain University")
    faculty = factories.faculty(university)
    department = factories.department(faculty, university)
    year = factories.year(department)
    semester = factories.semester(year)
    course = factories.course(semester, department, university, code="CHAIN101", name="Chain Course")
    category = factories.category(name="Lecture Notes")
    return {
        "university": university,
        "faculty": faculty,
        "department": department,
        "year": year,
        "semester": semester,
        "course": course,
        "category": category,
    }


@pytest.fixture()
def university(factories):
    return factories.university()


@pytest.fixture()
def faculty(factories, university):
    return factories.faculty(university)


@pytest.fixture()
def department(factories, faculty, university):
    return factories.department(faculty, university)


@pytest.fixture()
def academic_year(factories, department):
    return factories.year(department)


@pytest.fixture()
def semester(factories, academic_year):
    return factories.semester(academic_year)


@pytest.fixture()
def course(factories, semester, department, university):
    return factories.course(semester, department, university)


@pytest.fixture()
def student(factories, university, department, academic_year, semester):
    return factories.user(
        university=university,
        department=department,
        year=academic_year,
        semester=semester,
    )


@pytest.fixture()
def categories(factories, university):
    return [factories.category(university, name="Lecture Notes")]


@pytest.fixture()
def uni_admin(factories, university):
    return factories.user(university=university, role=Role.UNIVERSITY_ADMIN)


@pytest.fixture()
def moderator(factories, university):
    return factories.user(university=university, role=Role.MODERATOR)


# ─────────────────────────────────────────────────────────────────────────────
# Helpers used directly in test modules (also imported from tests.backend.helpers)
# ─────────────────────────────────────────────────────────────────────────────

from tests.backend.helpers import pdf_bytes
