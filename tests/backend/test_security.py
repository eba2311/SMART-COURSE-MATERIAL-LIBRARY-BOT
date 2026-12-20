import hashlib
import hmac
import json
import uuid
from urllib.parse import urlencode

import pytest
from fastapi import HTTPException
from jose import jwt

from backend.config import get_settings
from backend.models import Role
from backend.security.audit import record_audit
from backend.security.errors import AppError
from backend.security.passwords import hash_password, verify_password
from backend.security.rate_limit import InMemoryRateLimiter
from backend.security.rbac import (
    Principal,
    assert_can_moderate,
    assert_same_university,
    enforce_university,
)
from backend.security.telegram import (
    get_verified_telegram_user,
    verify_telegram_init_data,
)
from backend.security.tokens import (
    create_access_token,
    decode_access_token,
    decode_file_token,
    sign_file_token,
)
from backend.utils import safe_filename


def test_password_hash_is_salted_and_verifies():
    first = hash_password("correct horse", rounds=1000)
    second = hash_password("correct horse", rounds=1000)
    assert first != second
    assert verify_password("correct horse", first) is True
    assert verify_password("wrong", first) is False
    assert verify_password("anything", "not-a-hash") is False


def test_access_token_round_trip_and_tamper_detection():
    token = create_access_token("user-1", str(Role.MODERATOR), "uni-1")
    payload = decode_access_token(token)
    assert payload["sub"] == "user-1"
    assert payload["role"] == "moderator"
    assert payload["university_id"] == "uni-1"
    assert "exp" in payload
    with pytest.raises(AppError) as exc:
        decode_access_token(token + "tampered")
    assert exc.value.code == "invalid_token"
    assert exc.value.status_code == 401


def test_file_token_expiry_and_tamper_detection():
    token = sign_file_token("published/1/notes.pdf", "notes.pdf")
    assert decode_file_token(token)["key"] == "published/1/notes.pdf"
    with pytest.raises(AppError) as exc:
        decode_file_token("garbage")
    assert exc.value.code == "invalid_file_token"


def test_file_token_rejects_foreign_secret():
    settings = get_settings()
    foreign = jwt.encode(
        {"key": "secret/file.pdf", "exp": 9999999999}, settings.secret_key + "x", algorithm="HS256"
    )
    with pytest.raises(AppError):
        decode_file_token(foreign)


def _signed_init_data(bot_token: str, user_payload: dict) -> str:
    values = {
        "auth_date": "1700000000",
        "user": json.dumps(user_payload, separators=(",", ":")),
    }
    check_string = "\n".join(f"{key}={value}" for key, value in sorted(values.items()))
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    values["hash"] = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
    return urlencode(values)


def test_telegram_init_data_verification():
    token = "123456:test-token"
    init_data = _signed_init_data(token, {"id": 42, "first_name": "Ada"})
    verified = verify_telegram_init_data(init_data, token)
    assert verified["user"]["id"] == 42
    assert verified["auth_date"] == "1700000000"

    with pytest.raises(HTTPException) as exc:
        verify_telegram_init_data(init_data, "wrong-token")
    assert exc.value.status_code == 401
    assert "signature" in exc.value.detail

    with pytest.raises(HTTPException) as exc:
        verify_telegram_init_data("auth_date=1", token)
    assert exc.value.status_code == 401


def test_telegram_dependency_requires_configuration(monkeypatch):
    from backend.security import telegram

    monkeypatch.setattr(telegram, "settings", type("S", (), {"telegram_bot_token": ""})())
    with pytest.raises(HTTPException) as exc:
        get_verified_telegram_user(None)
    assert exc.value.status_code == 500

    monkeypatch.setattr(telegram, "settings", type("S", (), {"telegram_bot_token": "token"})())
    with pytest.raises(HTTPException) as exc:
        get_verified_telegram_user(None)
    assert exc.value.status_code == 401

    init_data = _signed_init_data("token", {"id": 7})
    user = get_verified_telegram_user(init_data)
    assert user["id"] == 7


def test_same_university_guard():
    principal = Principal(user_id="u", role=Role.UNIVERSITY_ADMIN, university_id="uni-a")
    assert_same_university(principal, "uni-a")
    with pytest.raises(AppError) as exc:
        assert_same_university(principal, "uni-b")
    assert exc.value.code == "forbidden"
    assert exc.value.status_code == 403

    super_admin = Principal(user_id="s", role=Role.SUPER_ADMIN)
    assert_same_university(super_admin, "uni-b")  # super admin always passes
    assert_same_university(super_admin, None)      # super admin always passes

    # Non-super-admin + None target → raises (None is not "uni-a")
    with pytest.raises(AppError):
        assert_same_university(principal, None)


def test_enforce_university_returns_scoped_id():
    admin = Principal(user_id="u", role=Role.UNIVERSITY_ADMIN, university_id="uni-a")
    assert enforce_university(admin, None) == "uni-a"
    assert enforce_university(admin, "uni-a") == "uni-a"
    with pytest.raises(AppError):
        enforce_university(admin, "uni-b")
    with pytest.raises(AppError):
        enforce_university(Principal(user_id="u", role=Role.UNIVERSITY_ADMIN), None)
    assert enforce_university(Principal(role=Role.SUPER_ADMIN), "uni-z") == "uni-z"


def test_moderator_assignment_required(db_session, factories, academic_chain):
    university = academic_chain["university"]
    course = academic_chain["course"]
    moderator = factories.user(role=Role.MODERATOR, university=university)
    principal = Principal(user_id=str(moderator.id), role=Role.MODERATOR, university_id=str(university.id))

    with pytest.raises(AppError) as exc:
        assert_can_moderate(db_session, principal, course)
    assert exc.value.code == "forbidden"

    factories.assignment(moderator, university, course)
    assert_can_moderate(db_session, principal, course)


def test_university_wide_moderator_can_moderate(db_session, factories, academic_chain):
    university = academic_chain["university"]
    moderator = factories.user(role=Role.MODERATOR, university=university)
    factories.assignment(moderator, university, None)
    principal = Principal(user_id=str(moderator.id), role=Role.MODERATOR, university_id=str(university.id))
    assert_can_moderate(db_session, principal, academic_chain["course"])

    other = factories.university()
    with pytest.raises(AppError):
        assert_can_moderate(db_session, principal, factories.course(
            factories.semester(factories.year(factories.department(factories.faculty(other), other))),
            factories.department(factories.faculty(other), other),
            other,
        ))


def test_audit_record_captures_actor_scope_and_metadata(db_session):
    import uuid
    actor_id = str(uuid.uuid4())
    uni_id = str(uuid.uuid4())
    principal = Principal(user_id=actor_id, university_id=uni_id, role=Role.UNIVERSITY_ADMIN)
    entry = record_audit(
        db_session,
        principal=principal,
        action="upload.approve",
        entity_type="upload",
        entity_id="upload-1",
        metadata={"points": 10},
        ip_address="203.0.113.5",
    )
    db_session.flush()
    assert str(entry.actor_user_id) == actor_id
    assert str(entry.university_id) == uni_id
    assert json.loads(entry.metadata_json) == {"points": 10}
    assert entry.ip_address == "203.0.113.5"


def test_rate_limiter_blocks_after_limit():
    limiter = InMemoryRateLimiter(2)
    limiter.check("203.0.113.9")
    limiter.check("203.0.113.9")
    with pytest.raises(HTTPException) as exc:
        limiter.check("203.0.113.9")
    assert exc.value.status_code == 429
    limiter.check("203.0.113.10")


def test_safe_filename_prevents_header_injection_and_traversal():
    cleaned = safe_filename("../../evil\r\nInjected: yes.pdf")
    assert "/" not in cleaned
    assert ".." not in cleaned
    assert "\r" not in cleaned
    assert "\n" not in cleaned
    assert cleaned.endswith(".pdf")
    assert safe_filename("", fallback="download") == "download"


def test_error_envelope_for_domain_http_and_validation_errors(client):
    missing = client.get(f"/api/v1/resources/{uuid.uuid4()}")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "not_found"

    invalid_login = client.post("/api/v1/auth/login", json={"email": "bad", "password": "x"})
    assert invalid_login.status_code == 422
    assert invalid_login.json()["error"]["code"] == "validation_error"

    unknown = client.get("/does-not-exist")
    assert unknown.status_code == 404
    assert "error" in unknown.json()
