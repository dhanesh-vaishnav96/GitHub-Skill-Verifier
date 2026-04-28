"""
VeriSkill AI - Application Configuration
Loads settings from environment variables with sensible defaults.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache
import os
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    """Application settings loaded from .env file."""

    # --- Application ---
    APP_NAME: str = "VeriSkill AI"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    SECRET_KEY: str = "change-me-in-production"

    # --- Database ---
    DATABASE_URL: str = "postgresql://veriskill:veriskill_pass@localhost:5432/veriskill_db"

    # --- Redis ---
    REDIS_URL: str = "redis://localhost:6379/0"

    # --- GitHub API ---
    GITHUB_TOKEN: str = ""

    # --- LLM ---
    LLM_PROVIDER: str = "groq"  # "groq" or "openai"
    GROQ_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    LLM_MODEL: str = "llama-3.3-70b-versatile"

    # --- JWT ---
    JWT_SECRET_KEY: str = "change-me-jwt-secret"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRY_MINUTES: int = 43200  # 30 days

    # --- Celery ---
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # --- Analysis ---
    MAX_FILES_TO_ANALYZE: int = 200
    MAX_FILE_SIZE_KB: int = 500
    CACHE_TTL_HOURS: int = 24
    GITHUB_API_BASE: str = "https://api.github.com"

    from pydantic import field_validator

    @field_validator("GITHUB_TOKEN", "GROQ_API_KEY", "OPENAI_API_KEY", mode="before")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        """Strip whitespace and newlines from tokens and keys."""
        if v is None:
            return ""
        if isinstance(v, bytes):
            v = v.decode('utf-8', errors='replace')
        if isinstance(v, str):
            return v.strip().replace('\n', '').replace('\r', '')
        return v

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
