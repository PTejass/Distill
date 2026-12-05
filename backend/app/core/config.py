from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=(str(_ROOT_ENV), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    COOKIE_SECURE: bool = True
    GEMINI_API_KEY: str = ""
    GEMINI_API_KEYS: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_FALLBACK_MODELS: str = "gemini-3.7-flash,gemini-3.8-flash,gemini-3.5-flash,gemini-3.6-flash"
    GEMINI_RATE_LIMIT_COOLDOWN_SECONDS: int = 60
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = ""
    AI_TIMEOUT_SECONDS: int = 20
    RATE_LIMIT_SUBMIT: str = "5/hour"
    FRONTEND_ORIGIN: str = "http://localhost:3000"


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
