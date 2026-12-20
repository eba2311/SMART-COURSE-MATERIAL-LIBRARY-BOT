"""Unit tests for password hashing and verification."""

from backend.security.passwords import hash_password, verify_password


def test_hash_is_deterministically_structured():
    encoded = hash_password("secret")
    parts = encoded.split("$")
    assert len(parts) == 4
    assert parts[0] == "pbkdf2_sha256"
    assert parts[1].isdigit()


def test_verify_correct_password():
    encoded = hash_password("my-password")
    assert verify_password("my-password", encoded) is True


def test_reject_wrong_password():
    encoded = hash_password("correct-horse")
    assert verify_password("battery-staple", encoded) is False


def test_reject_empty_password():
    encoded = hash_password("real-pass")
    assert verify_password("", encoded) is False


def test_reject_malformed_hash():
    assert verify_password("anything", "not-a-valid-hash") is False
    assert verify_password("x", "a$b$c") is False


def test_hashes_are_unique():
    h1 = hash_password("same")
    h2 = hash_password("same")
    # Different salts → different digests
    assert h1 != h2
    assert verify_password("same", h1)
    assert verify_password("same", h2)
