"""DEV-03 checks without external services; never treat these as real PostgreSQL results."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
from pydantic import ValidationError
from sqlalchemy import Column, Integer, MetaData, Table, create_engine, insert, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

from nutrition_agent.db import DBCheck, check_database, create_db_engine, make_session_factory, transaction_scope
from nutrition_agent.models import Base, OutboxEvent, InboxReceipt, IdempotencyRecord
from nutrition_agent.settings import Settings

ROOT = Path(__file__).resolve().parents[2]


def test_db_disabled_is_default(monkeypatch):
    monkeypatch.delenv("PN_DB_ENABLED", raising=False)
    monkeypatch.delenv("PN_DATABASE_URL", raising=False)
    settings = Settings(environment="test", _env_file=None)
    assert settings.db_enabled is False
    assert settings.database_url is None
    with pytest.raises(RuntimeError, match="disabled"):
        create_db_engine(settings)


def test_db_enabled_requires_url():
    with pytest.raises(ValidationError, match="PN_DATABASE_URL"):
        Settings(environment="test", db_enabled=True, database_url=None, _env_file=None)


@pytest.mark.parametrize("url", [
    "sqlite:///temp.db", "postgresql://x:y@localhost/db", "mysql+pymysql://x:y@localhost/db",
    "postgresql+psycopg://x:y@/db", "not-a-url", "postgresql+psycopg://localhost/db",
])
def test_nonpg_or_malformed_database_url_fail_closed(url):
    with pytest.raises(ValidationError):
        Settings(environment="test", db_enabled=True, database_url=url, _env_file=None)


def test_password_is_secret_in_repr_and_model_dump():
    settings = Settings(environment="test", db_enabled=True,
                        database_url="postgresql+psycopg://demo:ULTRA_SUPERSECRET@localhost/db", _env_file=None)
    assert "ULTRA_SUPERSECRET" not in repr(settings)
    assert "ULTRA_SUPERSECRET" not in str(settings.model_dump())


def test_database_url_in_prod_must_still_not_bypass_environment_guard():
    s = Settings(environment="production", db_enabled=True,
                 database_url="postgresql+psycopg://demo:x@localhost/db", _env_file=None)
    with pytest.raises(RuntimeError, match="not approved"):
        create_db_engine(s)


def test_transaction_scope_commits_on_success_and_rolls_back_on_exception():
    # SQLite validates SQLAlchemy transaction API only; PostgreSQL behavior is tested separately.
    engine = create_engine("sqlite+pysqlite:///:memory:")
    md = MetaData()
    entries = Table("test_entries", md, Column("id", Integer, primary_key=True))
    md.create_all(engine)
    factory = make_session_factory(engine)
    with transaction_scope(factory) as s:
        s.execute(insert(entries).values(id=1))
    with pytest.raises(ValueError):
        with transaction_scope(factory) as s:
            s.execute(insert(entries).values(id=2))
            raise ValueError("synthetic rollback")
    with factory() as s:
        assert s.execute(select(entries.c.id).order_by(entries.c.id)).scalars().all() == [1]
    engine.dispose()


def test_pg_models_only_define_three_m00_tables():
    assert set(Base.metadata.tables) == {"m00_outbox_events", "m00_inbox_receipts", "m00_idempotency_records"}
    assert set(OutboxEvent.__table__.columns.keys()) >= {"event_id", "schema_version", "aggregate_version", "payload"}
    assert set(InboxReceipt.__table__.primary_key.columns.keys()) == {"event_id", "consumer_name"}
    assert set(IdempotencyRecord.__table__.primary_key.columns.keys()) == {"scope", "key"}
    assert all(t.name.startswith("m00_") for t in Base.metadata.tables.values())


def test_database_check_ready_with_fake_engine():
    conn = Mock()
    conn.execute.side_effect = [Mock(), Mock(**{"scalars.return_value.all.return_value": ["m00_0001"]})]
    manager = Mock()
    manager.__enter__ = Mock(return_value=conn)
    manager.__exit__ = Mock(return_value=False)
    engine = Mock()
    engine.connect.return_value = manager
    result = check_database(engine, "m00_0001")
    assert result == DBCheck("READY")
    assert conn.execute.call_count == 2


def test_database_check_outdated_with_fake_engine():
    conn = Mock()
    conn.execute.side_effect = [Mock(), Mock(**{"scalars.return_value.all.return_value": ["obsolete"]})]
    manager = Mock()
    manager.__enter__ = Mock(return_value=conn)
    manager.__exit__ = Mock(return_value=False)
    engine = Mock()
    engine.connect.return_value = manager
    assert check_database(engine, "m00_0001") == DBCheck("OUTDATED", "SCHEMA_REVISION_MISMATCH")


def test_db_check_masks_sqlalchemy_errors():
    engine = Mock()
    manager = Mock()
    manager.__enter__ = Mock(side_effect=OperationalError("secret query", {}, Exception("DB_URL_SECRET")))
    manager.__exit__ = Mock(return_value=False)
    engine.connect.return_value = manager
    result = check_database(engine, "m00_0001")
    assert result == DBCheck("UNREACHABLE", "DB_CHECK_FAILED")
    assert "SECRET" not in str(result)


def test_alembic_offline_postgres_migration_emits_expected_sql():
    env = dict(os.environ)
    env.update(PN_ENVIRONMENT="test", PN_DB_ENABLED="true",
               PN_DATABASE_URL="postgresql+psycopg://synthetic:TEST_SECRET@localhost/nutrition_test")
    proc = subprocess.run(["alembic", "upgrade", "head", "--sql"], cwd=ROOT,
                          env=env, text=True, capture_output=True, timeout=30, check=False)
    assert proc.returncode == 0, proc.stderr[-1600:]
    for name in ["m00_outbox_events", "m00_inbox_receipts", "m00_idempotency_records", "alembic_version"]:
        assert "CREATE TABLE " + name in proc.stdout
    assert "JSONB" in proc.stdout
    assert "m00_0001" in proc.stdout
    assert "TEST_SECRET" not in proc.stdout
    assert "TEST_SECRET" not in proc.stderr
    # not a successful DB migration! Merely generated PostgreSQL dialect SQL.


def test_alembic_does_not_run_when_db_disabled():
    env = dict(os.environ)
    env.update(PN_ENVIRONMENT="test", PN_DB_ENABLED="false", PN_DATABASE_URL="postgresql+psycopg://x:y@localhost/db")
    proc = subprocess.run(["alembic", "upgrade", "head", "--sql"], cwd=ROOT,
                          env=env, text=True, capture_output=True, timeout=30)
    assert proc.returncode != 0
    assert "PN_DB_ENABLED" in proc.stderr


def test_migration_wrapper_rejects_downgrade():
    proc = subprocess.run([sys.executable, "scripts/db_migrate.py", "downgrade"], cwd=ROOT,
                          text=True, capture_output=True, timeout=15)
    assert proc.returncode == 2
    assert "upgrade|current" in proc.stdout


def test_health_remains_503_even_when_db_slice_implemented(client):
    assert client.get("/health/live").status_code == 200
    assert client.get("/health/ready").status_code == 503
    assert client.post("/v1/health-fact-proposals").status_code == 404
    assert client.post("/v1/payments").status_code == 404


def test_schema_revision_constant_matches_alembic_head():
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    from nutrition_agent.db import EXPECTED_SCHEMA_REVISION
    assert ScriptDirectory.from_config(Config(str(ROOT / "alembic.ini"))).get_current_head() == EXPECTED_SCHEMA_REVISION


def test_app_lifespan_does_not_allocate_db_when_disabled():
    from fastapi.testclient import TestClient
    from nutrition_agent.main import create_app
    app = create_app(Settings(environment="test", db_enabled=False, _env_file=None))
    with TestClient(app) as client:
        assert app.state.db_engine is None
        assert client.get("/health/live").status_code == 200
    assert app.state.db_session_factory is None
