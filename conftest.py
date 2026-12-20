"""
Root conftest.py — sets critical environment variables before any test module
is imported. This prevents SQLAlchemy from attempting to load the psycopg
PostgreSQL driver (which may not be installed in the test environment).

Must be at the repository root so it runs before any test-directory conftest.
"""
import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_scml.db")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-tests-only")
os.environ.setdefault("STORAGE_BACKEND", "local")
os.environ.setdefault("STORAGE_LOCAL_PATH", "/tmp/scml_test_storage")
os.environ.setdefault("TELEGRAM_BOT_TOKEN", "0:test_token_for_tests")
os.environ.setdefault("API_BASE_URL", "http://localhost:8000")
os.environ.setdefault("PUBLIC_BASE_URL", "http://localhost:8000")


def pdf_bytes(label: str = "test") -> bytes:
    return (
        b"%PDF-1.4 1 0 obj<</Type/Catalog>>endobj\nxref\n0 0\n"
        b"trailer<</Size 1>>\nstartxref\n9\n%%EOF"
        + label.encode()
    )
