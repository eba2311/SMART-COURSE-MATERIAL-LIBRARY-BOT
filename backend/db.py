"""Database engine and session management."""
from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import sessionmaker

from backend.config import settings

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
            import uuid
            return uuid.UUID(str(value))
        except (ValueError, TypeError, AttributeError):
            return value

    return process


PG_UUID.bind_processor = _uuid_bind_processor
PG_UUID.result_processor = _uuid_result_processor

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
_engine = engine
_session_factory = SessionLocal


def get_db():
    """FastAPI dependency that yields a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
