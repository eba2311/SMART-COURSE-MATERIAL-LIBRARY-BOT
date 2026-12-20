from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from backend.api.errors import register_exception_handlers
from backend.api.routes import (
    academic,
    admin,
    analytics,
    auth,
    files,
    moderation,
    notifications,
    reports,
    requests,
    resources,
    search,
    students,
    uploads,
)
from backend.api.routes import settings as settings_route
from backend.config import settings
from backend.db import SessionLocal
from backend.observability import register_observability
from backend.security.rate_limit import rate_limit_middleware
from backend.services.bootstrap import bootstrap
from backend.services.storage import get_storage


@asynccontextmanager
async def lifespan(_: FastAPI):
    get_storage().ensure_ready()
    db = SessionLocal()
    try:
        bootstrap(db)
        db.commit()
    finally:
        db.close()
    yield


app = FastAPI(title="SCML API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def apply_rate_limit(request: Request, call_next):
    return await rate_limit_middleware(request, call_next)


register_exception_handlers(app)
register_observability(app)

app.include_router(auth.router)
app.include_router(academic.router)
app.include_router(students.router)
app.include_router(resources.router)
app.include_router(search.router)
app.include_router(uploads.router)
app.include_router(moderation.router)
app.include_router(requests.router)
app.include_router(notifications.router)
app.include_router(reports.router)
app.include_router(settings_route.router)
app.include_router(files.router)
app.include_router(analytics.router)
app.include_router(admin.router)


@app.get("/health", tags=["ops"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    return {
        "name": "SCML API",
        "status": "ok",
        "health": "/health",
        "docs": "/docs",
        "dashboard": "http://127.0.0.1:5173",
    }


@app.get("/ready", tags=["ops"])
def ready() -> dict[str, str]:
    return {"status": "ready"}
