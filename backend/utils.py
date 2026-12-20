import re
import unicodedata
from datetime import UTC, datetime


def utcnow() -> datetime:
    return datetime.now(UTC)


def slugify(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "").encode("ascii", "ignore").decode()
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value.lower()).strip("-")
    return value or "item"


def normalize_title(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "").encode("ascii", "ignore").decode()
    value = re.sub(r"[^\w\s]", " ", value.lower(), flags=re.UNICODE)
    return re.sub(r"\s+", " ", value).strip()


def build_search_text(*parts: str | None) -> str:
    return " ".join(str(part).lower().strip() for part in parts if part is not None and str(part).strip())


def safe_filename(value: str, fallback: str = "file") -> str:
    value = re.sub(r"[\r\n/\\;:*?\"<>|]", "_", value or "")
    value = value.replace("..", "_")
    value = value.lstrip(".")
    value = value.strip()
    value = value.strip("_")
    if not value:
        return fallback
    if len(value) > 255:
        root, dot, extension = value.rpartition(".")
        if dot:
            value = root[:255 - len(extension) - 1] + "." + extension
        else:
            value = value[:255]
    return value
