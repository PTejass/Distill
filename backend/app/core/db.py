from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


def _normalize_database_url(url: str) -> str:
    """Ensure Postgres URLs use the installed psycopg (v3) driver, with SQLite fallback."""
    cleaned = url.strip()
    if not cleaned:
        return "sqlite:///./dev.db"
    if cleaned.startswith("postgres://"):
        return cleaned.replace("postgres://", "postgresql+psycopg://", 1)
    if cleaned.startswith("postgresql://"):
        return cleaned.replace("postgresql://", "postgresql+psycopg://", 1)
    return cleaned


class Base(DeclarativeBase):
    """SQLAlchemy declarative base for all ORM models."""


settings = get_settings()
database_url = _normalize_database_url(settings.DATABASE_URL)

_engine_kwargs: dict = {"pool_pre_ping": True}
if database_url.startswith("sqlite"):
    _engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(database_url, **_engine_kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and close it after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
