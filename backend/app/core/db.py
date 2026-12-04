from collections.abc import Generator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


def _normalize_database_url(url: str) -> str:
    """Normalize Supabase Postgres URLs to use the psycopg (v3) driver."""
    cleaned = url.strip()
    if cleaned.startswith("postgres://"):
        return cleaned.replace("postgres://", "postgresql+psycopg://", 1)
    if cleaned.startswith("postgresql://"):
        return cleaned.replace("postgresql://", "postgresql+psycopg://", 1)
    return cleaned


class Base(DeclarativeBase):
    """SQLAlchemy declarative base for all ORM models."""


def _build_engine() -> Engine | None:
    database_url = _normalize_database_url(get_settings().DATABASE_URL)
    if not database_url:
        return None

    connect_args: dict = {}
    if "supabase.co" in database_url or "supabase.com" in database_url:
        if "sslmode=" not in database_url:
            connect_args["sslmode"] = "require"
        if ":6543/" in database_url:
            connect_args["prepare_threshold"] = None

    return create_engine(
        database_url,
        pool_pre_ping=True,
        pool_recycle=300,
        connect_args=connect_args,
    )


engine = _build_engine()
SessionLocal = (
    sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    if engine is not None
    else None
)


def get_db() -> Generator[Session, None, None]:
    """Yield a Postgres database session and close it after the request."""
    if SessionLocal is None:
        raise RuntimeError("DATABASE_URL is not configured")
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
