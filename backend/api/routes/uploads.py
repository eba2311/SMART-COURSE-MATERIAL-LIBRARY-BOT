from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from backend.config import settings
from backend.db import get_db
from backend.security.auth import get_principal
from backend.security.rbac import Principal
from backend.services.storage import StorageService, get_storage
from backend.services.uploads import list_my_uploads, serialize_upload, stage_upload

router = APIRouter(prefix="/api/v1/uploads", tags=["uploads"])


@router.post("")
async def create_upload(
    course_id: str = Form(...),
    category_id: str = Form(...),
    title: str = Form(...),
    description: str = Form(""),
    topic: str = Form(""),
    chapter_id: str | None = Form(None),
    request_id: str | None = Form(None),
    copyright_attestation: bool = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    principal: Principal = Depends(get_principal),
    storage: StorageService = Depends(get_storage),
) -> dict:
    data = await file.read()
    upload = stage_upload(
        db,
        principal,
        course_id=course_id,
        category_id=category_id,
        chapter_id=chapter_id,
        title=title,
        description=description,
        topic=topic,
        copyright_attestation=copyright_attestation,
        request_id=request_id,
        filename=file.filename or "upload.bin",
        data=data,
        storage=storage,
        max_bytes=settings.max_upload_bytes,
    )
    db.commit()
    return serialize_upload(db, upload)


@router.get("/mine")
def mine(db: Session = Depends(get_db), principal: Principal = Depends(get_principal)) -> list[dict]:
    if not principal.user_id:
        return []
    return [serialize_upload(db, u) for u in list_my_uploads(db, principal.user_id)]
