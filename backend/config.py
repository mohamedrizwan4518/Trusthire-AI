from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_INSECURE_SECRET_KEYS = {
    "",
    "trusthire-dev-secret-key-change-in-production-min-32-chars",
    "change-this-to-a-long-random-hex-secret-in-production",
    "replace-with-secure-secret-key",
    "secret",
    "changeme",
}


class Settings(BaseSettings):
    """Application configuration loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "TrustHire AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    ENABLE_DEMO_MODE: bool = True
    API_V1_PREFIX: str = "/api/v1"

    SECRET_KEY: str = "trusthire-dev-secret-key-change-in-production-min-32-chars"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    ALGORITHM: str = "HS256"

    DATABASE_URL: str = "sqlite:///./storage/trusthire_dev.db"
    UPLOAD_DIR: str = "./storage/uploads"
    MAX_UPLOAD_SIZE_MB: int = 10

    EMBEDDING_MODEL_NAME: str = "all-MiniLM-L6-v2"
    SPACY_MODEL_NAME: str = "en_core_web_sm"
    ALLOW_MODEL_DOWNLOAD: bool = True
    OCR_ENGINE: str = "auto"

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    CORS_ORIGIN_REGEX: Optional[str] = None

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        if self.APP_ENV.lower() == "production":
            key = (self.SECRET_KEY or "").strip()
            if key in _INSECURE_SECRET_KEYS or len(key) < 32:
                raise ValueError(
                    "Production environment requires a strong SECRET_KEY (>= 32 characters, not a default placeholder)."
                )
        return self

    @property
    def is_demo_enabled(self) -> bool:
        return bool(self.ENABLE_DEMO_MODE) and self.APP_ENV.lower() != "production"

    @property
    def effective_database_url(self) -> str:
        url = self.DATABASE_URL
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql://", 1)
        return url

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def upload_path(self) -> Path:
        path = Path(self.UPLOAD_DIR)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
