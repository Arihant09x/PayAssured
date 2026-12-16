"""SQLAlchemy 2.0 engine, session management, and declarative base."""

import logging
import ssl
from collections.abc import Generator
from contextlib import contextmanager
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Base declarative class for all SQLAlchemy ORM models."""


def _can_load_psycopg3() -> bool:
    """Return True if Psycopg 3 native/C/libpq bindings can be loaded on this host."""
    try:
        import psycopg  # noqa: F401
        return True
    except Exception as exc:
        logger.warning("Psycopg 3 unavailable (%s); falling back to pure-Python pg8000.", exc)
        return False


def resolve_sqlalchemy_engine_config(database_url: str) -> tuple[str, dict[str, Any]]:
    """Resolve SQLAlchemy URL and driver connect_args, supporting Psycopg 3 primary with pg8000 fallback."""
    if not database_url.startswith("postgresql+psycopg://") or _can_load_psycopg3():
        return database_url, {}

    parsed = urlparse(database_url)
    query_params = parse_qs(parsed.query, keep_blank_values=True)
    ssl_mode = (query_params.pop("sslmode", [""])[0] or "").lower()
    query_params.pop("channel_binding", None)

    rebuilt_query = urlencode([(k, v) for k, vals in query_params.items() for v in vals])
    pg8000_url = urlunparse(
        parsed._replace(scheme="postgresql+pg8000", query=rebuilt_query)
    )

    connect_args: dict[str, Any] = {}
    if ssl_mode in {"require", "verify-ca", "verify-full"}:
        connect_args["ssl_context"] = ssl.create_default_context()

    return pg8000_url, connect_args


def _create_engine():
    settings = get_settings()
    resolved_url, connect_args = resolve_sqlalchemy_engine_config(settings.database_url)
    return create_engine(
        resolved_url,
        connect_args=connect_args,
        pool_pre_ping=True,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_recycle=settings.db_pool_recycle_seconds,
        future=True,
    )


engine = _create_engine()
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    class_=Session,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def db_session_scope() -> Generator[Session, None, None]:
    """Transactional context manager for CLI scripts and background jobs."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def check_database_connectivity(db: Session) -> bool:
    """Verify live PostgreSQL connectivity via lightweight probe."""
    result = db.execute(text("SELECT 1")).scalar_one()
    return result == 1
