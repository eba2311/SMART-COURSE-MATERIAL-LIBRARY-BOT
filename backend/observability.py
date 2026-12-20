from fastapi import FastAPI
from sqlalchemy import text

from backend.db import SessionLocal
from backend.services.storage import get_storage


def register_observability(app: FastAPI) -> None:
    @app.get("/healthz", tags=["ops"])
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz", tags=["ops"])
    def readyz() -> dict[str, str]:
        db = SessionLocal()
        try:
            db.execute(text("SELECT 1"))
            get_storage().ensure_ready()
        finally:
            db.close()
        return {"status": "ready"}
