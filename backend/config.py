"""Application configuration loaded from environment variables."""
from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings populated from environment variables."""

    # Database
    database_url: str = "sqlite:///./scml.db"

    # Security
    secret_key: str = "dev-secret-key-change-in-production"
    access_token_expire_minutes: int = 30
    superadmin_email: str = "admin@scml.local"
    superadmin_password: str = "change-me-now"

    # CORS
    cors_origins: str = "*"

    # Storage
    storage_backend: str = "local"
    storage_local_path: str = "./uploads"
    storage_s3_bucket: str = ""
    storage_s3_region: str = ""
    storage_s3_access_key: str = ""
    storage_s3_secret_key: str = ""

    # Telegram Bot
    telegram_bot_token: str = ""
    api_base_url: str = "http://localhost:8000"
    public_base_url: str = "http://localhost:8000"

    # Rate limiting
    rate_limit_requests: int = 100
    rate_limit_window_seconds: int = 60
    max_upload_bytes: int = 25 * 1024 * 1024

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS origins as a list."""
        if self.cors_origins == "*":
            return ["*"]
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()


settings = get_settings()
