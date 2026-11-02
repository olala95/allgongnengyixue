"""Alembic DEV-03: migration URL from explicit secret environment only."""
from __future__ import annotations
import os
from alembic import context
from sqlalchemy import engine_from_config, pool
from sqlalchemy.engine import make_url
from nutrition_agent.models import Base

config = context.config
target_metadata = Base.metadata

def _url() -> str:
    if os.environ.get("PN_ENVIRONMENT", "local") not in {"local", "test"}:
        raise RuntimeError("DEV-03 migrations forbidden outside local/test")
    if os.environ.get("PN_DB_ENABLED", "false").lower() not in {"true", "1", "yes"}:
        raise RuntimeError("PN_DB_ENABLED must be true before migrations")
    value = os.environ.get("PN_DATABASE_URL")
    if not value:
        raise RuntimeError("PN_DATABASE_URL missing")
    url = make_url(value)
    if url.drivername != "postgresql+psycopg":
        raise RuntimeError("DEV-03 migration requires postgresql+psycopg")
    return value

def run_migrations_offline() -> None:
    url = _url()
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True,
                      dialect_opts={"paramstyle": "named"}, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online() -> None:
    url = _url()
    # Ensure migrations use a single dedicated connection; never autogenerate at runtime.
    connectable = engine_from_config({"sqlalchemy.url": url}, prefix="sqlalchemy.",
                                     poolclass=pool.NullPool, hide_parameters=True,
                                     connect_args={"connect_timeout": 5, "options":"-c statement_timeout=30000"})
    try:
        with connectable.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata,
                              compare_type=True, transaction_per_migration=True)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        connectable.dispose()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
