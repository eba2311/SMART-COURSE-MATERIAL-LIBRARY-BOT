"""Storage service abstraction for file storage."""
import mimetypes
from abc import ABC, abstractmethod

from backend.config import settings


class StorageService(ABC):
    """Abstract base class for storage services."""

    @abstractmethod
    def ensure_ready(self) -> None:
        """Ensure storage is ready (create buckets, directories, etc.)."""

    @abstractmethod
    def put_bytes(self, key: str, data: bytes, content_type: str) -> None:
        """Store data at the given key."""

    @abstractmethod
    def copy(self, src: str, dst: str, content_type: str) -> None:
        """Copy data from src to dst."""

    @abstractmethod
    def read_bytes(self, key: str) -> bytes:
        """Read data from the given key."""

    @abstractmethod
    def delete(self, key: str) -> None:
        """Delete data at the given key."""

    @abstractmethod
    def signed_url(self, key: str, filename: str) -> str:
        """Generate a signed URL for downloading the file."""

    def guess_type(self, filename: str) -> str:
        """Guess the content type from filename."""
        guessed, _ = mimetypes.guess_type(filename)
        return guessed or "application/octet-stream"


class LocalStorage(StorageService):
    """Local filesystem storage."""

    def __init__(self, base_path: str):
        self.base_path = base_path

    def ensure_ready(self) -> None:
        import os
        os.makedirs(self.base_path, exist_ok=True)

    def _path(self, key: str) -> str:
        import os
        return os.path.join(self.base_path, key)

    def put_bytes(self, key: str, data: bytes, content_type: str) -> None:
        import os
        path = self._path(key)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)

    def copy(self, src: str, dst: str, content_type: str) -> None:
        import os
        import shutil
        destination = self._path(dst)
        os.makedirs(os.path.dirname(destination), exist_ok=True)
        shutil.copy(self._path(src), destination)

    def read_bytes(self, key: str) -> bytes:
        with open(self._path(key), "rb") as f:
            return f.read()

    def delete(self, key: str) -> None:
        import os
        os.remove(self._path(key))

    def signed_url(self, key: str, filename: str) -> str:
        from backend.security.tokens import sign_file_token

        token = sign_file_token(key, filename)
        base_url = settings.public_base_url.rstrip("/")
        return f"{base_url}/api/v1/files/{token}"


_storage_instance: StorageService | None = None


def get_storage() -> StorageService:
    """Get the storage service instance."""
    global _storage_instance
    if _storage_instance is None:
        if settings.storage_backend == "local":
            _storage_instance = LocalStorage(settings.storage_local_path)
        else:
            raise ValueError(f"Unknown storage backend: {settings.storage_backend}")
    return _storage_instance
