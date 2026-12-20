from fastapi import APIRouter, Depends
from fastapi.responses import Response

from backend.security.errors import AppError
from backend.security.tokens import decode_file_token
from backend.services.storage import StorageService, get_storage
from backend.utils import safe_filename

router = APIRouter(prefix="/api/v1/files", tags=["files"])


@router.get("/{token}")
def download_file(token: str, storage: StorageService = Depends(get_storage)):
    payload = decode_file_token(token)
    key = payload.get("key")
    filename = safe_filename(str(payload.get("filename") or "file"))
    if not key:
        raise AppError("invalid_file_token", "This download link is invalid.", 401)
    data = storage.read_bytes(key)
    content_type = storage.guess_type(filename)
    return Response(
        content=data,
        media_type=content_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
