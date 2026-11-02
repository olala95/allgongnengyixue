"""M00 DEV-03: PostgreSQL engine and transaction boundaries (no auto schema creation)."""
from __future__ import annotations
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterator
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.exc import SQLAlchemyError
from nutrition_agent.settings import Settings

EXPECTED_DB_DIALECT = "postgresql+psycopg"
EXPECTED_SCHEMA_REVISION = "m00_0001"


def create_db_engine(settings: Settings) -> Engine:
    """Create lazy SQLAlchemy engine; no eager login or side effects."""
    if not settings.db_enabled or settings.database_url is None:
        raise RuntimeError("Database intentionally disabled; set PN_DB_ENABLED=true for local/test")
    settings.assert_dev02_allowed()
    url = make_url(settings.database_url.get_secret_value())
    if url.drivername != EXPECTED_DB_DIALECT:
        raise RuntimeError("Unexpected database driver")
    return create_engine(
        url,
        pool_pre_ping=True, pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_timeout=settings.db_pool_timeout_seconds,
        connect_args={"connect_timeout": settings.db_connect_timeout_seconds,
                      "options": (f"-c statement_timeout={settings.db_statement_timeout_ms} "
                                  f"-c idle_in_transaction_session_timeout={settings.db_idle_tx_timeout_ms}")},
        hide_parameters=True,
        future=True,
    )


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@contextmanager
def transaction_scope(factory: sessionmaker[Session]) -> Iterator[Session]:
    """Commits exactly on normal return; rolls back on exception; always closes."""
    with factory.begin() as session:
        yield session


@dataclass(frozen=True)
class DBCheck:
    status: str  # DISABLED, UNREACHABLE, SCHEMA_MISSING, OUTDATED, READY
    error_code: str | None = None


def check_database(engine: Engine, expected_head: str) -> DBCheck:
    """Verify real SELECT and Alembic revision; no secrets/exceptions in public result."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            revisions = connection.execute(text("SELECT version_num FROM alembic_version")).scalars().all()
    except SQLAlchemyError as exc:
        # Do not forward raw DB error, URL, host, password or SQL to HTTP/logging.
        if getattr(exc, "orig", None) and getattr(exc.orig, "sqlstate", None) == "42P01":
            return DBCheck("SCHEMA_MISSING", "ALEMBIC_VERSION_MISSING")
        return DBCheck("UNREACHABLE", "DB_CHECK_FAILED")
    if revisions != [expected_head]:
        return DBCheck("OUTDATED", "SCHEMA_REVISION_MISMATCH")
    return DBCheck("READY")


def get_transaction_session(request):
    """Future FastAPI Depends(get_transaction_session) for trusted infrastructure endpoints.

    Only local/test DB-enabled apps get a factory. Session is per-request and
    commits on success/rolls back on exceptions. Do not use for unapproved
    health, payment, review or kitchen routes.
    """
    from nutrition_agent.errors import AppError
    factory = getattr(request.app.state, "db_session_factory", None)
    if factory is None:
        raise AppError(code="DATABASE_DISABLED", status_code=503,
                       public_message="数据库连接尚未启用", retryable=False)
    with transaction_scope(factory) as session:
        yield session
