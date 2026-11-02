"""Real PostgreSQL16 tests. Skipped locally without driver/PN_* DB; run in CI service."""
from __future__ import annotations
import os
from uuid import uuid4

import pytest
from sqlalchemy import text, select
from sqlalchemy.exc import IntegrityError
from nutrition_agent.db import check_database, create_db_engine, make_session_factory, transaction_scope
from nutrition_agent.models import OutboxEvent, InboxReceipt, IdempotencyRecord
from nutrition_agent.settings import Settings

pytestmark = pytest.mark.pg

@pytest.fixture(scope="module")
def pg_engine():
    if not os.getenv("PN_DB_ENABLED", "false").lower() in {"true", "1", "yes"} or not os.getenv("PN_DATABASE_URL"):
        pytest.skip("real PostgreSQL disabled; no DB env provided")
    pytest.importorskip("psycopg")
    engine = create_db_engine(Settings(environment="test", _env_file=None))
    try:
        assert check_database(engine, "m00_0001").status == "READY", "Run db_migrate.py upgrade first"
        with engine.connect() as conn:
            assert conn.execute(text("SHOW server_version_num")).scalar_one().startswith("16")
        yield engine
    finally:
        engine.dispose()


def test_postgres16_revision_and_tables(pg_engine):
    with pg_engine.connect() as conn:
        tables = conn.execute(text("SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename LIKE 'm00_%'")).scalars().all()
    assert set(tables) == {"m00_outbox_events", "m00_inbox_receipts", "m00_idempotency_records"}


def test_atomic_commit_persists_pg_outbox_and_idempotency(pg_engine):
    factory = make_session_factory(pg_engine)
    uid = str(uuid4()); event_id=uuid4()
    with transaction_scope(factory) as s:
        s.add(IdempotencyRecord(scope="test" + uid, key="k1", request_hash="a" * 64, state="STARTED"))
        s.add(OutboxEvent(event_id=event_id, event_type="test.event", schema_version=1,
                          aggregate_type="synthetic", aggregate_id=uid, aggregate_version=1,
                          payload={"synthetic": True}, status="PENDING", attempt_count=0))
    with factory() as s:
        assert s.get(IdempotencyRecord, {"scope": "test" + uid, "key": "k1"}) is not None
        assert s.get(OutboxEvent, event_id).payload == {"synthetic": True}
    with transaction_scope(factory) as s:
        s.delete(s.get(IdempotencyRecord, {"scope": "test"+uid,"key":"k1"}))
        s.delete(s.get(OutboxEvent, event_id))


def test_postgres_rollback_does_not_persist(pg_engine):
    factory = make_session_factory(pg_engine)
    scope = "test" + str(uuid4())
    with pytest.raises(RuntimeError, match="rollback"):
        with transaction_scope(factory) as s:
            s.add(IdempotencyRecord(scope=scope, key="k", request_hash="b"*64, state="STARTED"))
            s.flush()
            raise RuntimeError("rollback")
    with factory() as s:
        assert s.get(IdempotencyRecord, {"scope": scope, "key": "k"}) is None


def test_pg_duplicate_idempotency_key_rejected(pg_engine):
    factory = make_session_factory(pg_engine)
    scope = "test" + str(uuid4())
    with transaction_scope(factory) as s:
        s.add(IdempotencyRecord(scope=scope, key="one", request_hash="c"*64, state="STARTED"))
    with pytest.raises(IntegrityError):
        with transaction_scope(factory) as s:
            s.add(IdempotencyRecord(scope=scope, key="one", request_hash="d"*64, state="STARTED"))
            s.flush()
    with factory() as s:
        assert s.get(IdempotencyRecord, {"scope":scope,"key":"one"}).request_hash == "c"*64
    with transaction_scope(factory) as s:
        s.delete(s.get(IdempotencyRecord, {"scope":scope,"key":"one"}))


def test_pg_inbox_composite_key_dedup(pg_engine):
    factory=make_session_factory(pg_engine); event_id=uuid4(); consumer="test-"+str(uuid4())
    with transaction_scope(factory) as s:
        s.add(InboxReceipt(consumer_name=consumer, event_id=event_id))
    with pytest.raises(IntegrityError):
        with transaction_scope(factory) as s:
            s.add(InboxReceipt(consumer_name=consumer,event_id=event_id))
            s.flush()
    with factory() as s:
        assert s.get(InboxReceipt, {"consumer_name":consumer,"event_id":event_id}) is not None
    with transaction_scope(factory) as s:
        s.delete(s.get(InboxReceipt, {"consumer_name":consumer,"event_id":event_id}))


def test_pg_invalid_state_check_constraint(pg_engine):
    factory=make_session_factory(pg_engine)
    with pytest.raises(IntegrityError):
        with transaction_scope(factory) as s:
            s.add(IdempotencyRecord(scope="test-"+str(uuid4()),key="a",request_hash="d"*64,state="INVALID"))
            s.flush()


def test_pg_real_app_lifespan_opens_pool_and_disposes(pg_engine):
    from fastapi.testclient import TestClient
    from nutrition_agent.main import create_app
    app = create_app(Settings(environment="test", db_enabled=True, _env_file=None))
    with TestClient(app) as client:
        assert app.state.db_engine is not None
        assert app.state.db_session_factory is not None
        # DB is healthy but full production readiness stays blocked until auth/worker exist.
        assert client.get("/health/ready").status_code == 503
        assert client.get("/meta/build").json()["implementation"] == "M00-DEV-03"
    assert app.state.db_engine is None
