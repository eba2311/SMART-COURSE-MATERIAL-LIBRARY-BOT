import hashlib
from dataclasses import dataclass

from backend.security.errors import AppError
from backend.utils import safe_filename


@dataclass
class CleanFile:
    filename: str
    content_type: str
    size_bytes: int
    checksum_sha256: str


def validate_upload(filename: str, data: bytes, max_bytes: int) -> CleanFile:
    if b"EICAR-STANDARD-ANTIVIRUS-TEST-FILE" in data or data.startswith(b"MZ"):
        raise AppError("malware_detected", "The file failed malware detection.", 422)
    if not data:
        raise AppError("empty_file", "File is empty.", 422)
    if len(data) > max_bytes:
        raise AppError("file_too_large", "File exceeds the maximum allowed size.", 413)

    clean_name = safe_filename(filename)
    lower = clean_name.lower()
    if data.startswith(b"%PDF"):
        content_type = "application/pdf"
        if not lower.endswith(".pdf"):
            raise AppError("invalid_file_type", "File content does not match the filename.", 422)
    elif data.startswith(b"\x89PNG\r\n\x1a\n"):
        content_type = "image/png"
        if not lower.endswith(".png"):
            raise AppError("invalid_file_type", "File content does not match the filename.", 422)
    elif data.startswith(b"\xff\xd8\xff"):
        content_type = "image/jpeg"
        if not lower.endswith((".jpg", ".jpeg")):
            raise AppError("invalid_file_type", "File content does not match the filename.", 422)
    elif data.startswith(b"PK\x03\x04"):
        content_type = "application/zip"
        if lower.endswith(".docx"):
            content_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        elif lower.endswith(".pptx"):
            content_type = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
        elif lower.endswith(".xlsx"):
            content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        elif lower.endswith(".zip"):
            content_type = "application/zip"
        else:
            raise AppError("invalid_file_type", "Unsupported archive type.", 422)
    elif lower.endswith(".txt") and not data.startswith((b"<html>", b"alert(")):
        content_type = "text/plain"
    elif data.startswith((b"\xd0\xcf\x11\xe0", b"{\\rtf")):
        content_type = "application/msword"
        if not lower.endswith((".doc", ".rtf")):
            raise AppError("invalid_file_type", "File content does not match the filename.", 422)
    else:
        raise AppError("invalid_file_type", "Unsupported or unrecognized file type.", 422)

    checksum = hashlib.sha256(data).hexdigest()
    return CleanFile(clean_name, content_type, len(data), checksum)
