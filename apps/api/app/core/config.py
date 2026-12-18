from functools import lru_cache
from typing import List, Literal
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    PROJECT_NAME: str = "CodeMentor AI"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    SECRET_KEY: str = "change-this-in-production-super-secret-key-32-chars"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]

    # Database & Cache (Used in Phase 3+)
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/codementor"
    REDIS_URL: str = "redis://localhost:6379/0"
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_API_KEY: str | None = None
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    REVIEW_MODEL: str = "gpt-4o-mini"
    PERSISTENCE_ENABLED: bool = False
    REVIEW_PROCESSING_ENABLED: bool = True
    REQUIRE_AUTH: bool = False
    GITHUB_APP_ID: str | None = None
    GITHUB_PRIVATE_KEY: str | None = None
    GITHUB_WEBHOOK_SECRET: str | None = None

    # Code Submission Limits (Phase 5+)
    MAX_CODE_SIZE_BYTES: int = 102_400  # 100 KB per file
    SUPPORTED_LANGUAGES: List[str] = ["python"]

    # Optional AI Keys (Used in Phase 7+)
    AI_PROVIDER: Literal["openai", "gemini"] = "openai"
    OPENAI_API_KEY: str | None = None
    ANTHROPIC_API_KEY: str | None = None
    GEMINI_API_KEY: str | None = None

    @property
    def active_key(self) -> str | None:
        return self.GEMINI_API_KEY if self.AI_PROVIDER == "gemini" else self.OPENAI_API_KEY

    @property
    def model_url(self) -> str | None:
        if self.AI_PROVIDER == "gemini":
            return "https://generativelanguage.googleapis.com/v1beta/openai/"
        return None

    @model_validator(mode="after")
    def validate_production(self):
        if self.ENVIRONMENT == "production" and (
            not self.PERSISTENCE_ENABLED or len(self.SECRET_KEY) < 32 or self.SECRET_KEY.startswith("change-this")
        ):
            raise ValueError("Production requires durable storage and a private signing key of at least 32 characters.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
