"""Two-session PostgreSQL 16 concurrency and idempotency tests for Issue #26."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from queue import Queue
from threading import Event, Thread
import json
import time
import uuid

import psycopg
from psycopg.types.json import Jsonb

TENANT_A = "00000000-0000-4000-8000-000000000001"
TENANT_B = "00000000-0000-4000-8000-000000000002"
HASH = "a" * 64


def connect(application_name: str) -> psycopg.Connection:
    conn = psycopg.connect()
    conn.execute("SELECT set_config('application_name', %s, false)", (application_name,))
    conn.execute("SET statement_timeout = '10s'")
    conn.commit()
    return conn


def begin_m00(conn: psycopg.Connection, tenant_id: str) -> None:
    conn.execute("BEGIN")
    conn.execute("SET LOCAL ROLE fm_v14_m00")
    conn.execute("SELECT set_config('fm_v14.tenant_id', %s, true)", (tenant_id,))


def event_values(tenant_id: str, event_id: uuid.UUID, occurred_at: datetime,
                 aggregate_ref: uuid.UUID) -> tuple:
    return (
        tenant_id, event_id, occurred_at, aggregate_ref, 1,
        "synthetic.event.created", 1, "SYNTHETIC", "SYNTHETIC",
        str(aggregate_ref), 1, "issue26-concurrency-trace",
        Jsonb({"object_ref": str(aggregate_ref), "aggregate_version": 1, "reason_code": "SYNTHETIC_TEST"}),
    )


def insert_identity_and_outbox(conn: psycopg.Connection, values: tuple) -> None:
    conn.execute(
        """INSERT INTO fm_v14.m00_event_identity
           (tenant_id,event_id,producer,payload_hash,occurred_at)
           VALUES (%s,%s,'SYNTHETIC',%s,%s)""",
        (values[0], values[1], HASH, values[2]),
    )
    conn.execute(
        """INSERT INTO fm_v14.m00_outbox
           (tenant_id,event_id,occurred_at,aggregate_ref,aggregate_version,event_type,schema_version,
            producer,aggregate_type,aggregate_id,sequence_no,trace_id,payload)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        values,
    )


def wait_for_lock(application_name: str) -> dict:
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        with psycopg.connect() as monitor:
            row = monitor.execute(
                "SELECT wait_event_type,wait_event,state FROM pg_stat_activity WHERE application_name=%s",
                (application_name,),
            ).fetchone()
        if row and row[0] == "Lock":
            return {"wait_event_type": row[0], "wait_event": row[1], "state": row[2]}
        time.sleep(0.05)
    raise AssertionError(f"second session did not wait on a database lock: {application_name}")


def blocked_event_duplicate(app: str, values: tuple, started: Event, results: Queue) -> None:
    conn = connect(app)
    try:
        begin_m00(conn, values[0])
        started.set()
        identity_rows = conn.execute(
            """INSERT INTO fm_v14.m00_event_identity
               (tenant_id,event_id,producer,payload_hash,occurred_at)
               VALUES (%s,%s,'SYNTHETIC',%s,%s) ON CONFLICT DO NOTHING""",
            (values[0], values[1], HASH, values[2]),
        ).rowcount
        outbox_rows = conn.execute(
            """INSERT INTO fm_v14.m00_outbox
               (tenant_id,event_id,occurred_at,aggregate_ref,aggregate_version,event_type,schema_version,
                producer,aggregate_type,aggregate_id,sequence_no,trace_id,payload)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
               ON CONFLICT (tenant_id,occurred_at,event_id) DO NOTHING""",
            values,
        ).rowcount
        conn.commit()
        results.put(("ok", {"identity_inserted": identity_rows, "outbox_inserted": outbox_rows}))
    except Exception as exc:
        conn.rollback()
        results.put(("error", type(exc).__name__))
    finally:
        conn.close()


def blocked_inbox_duplicate(app: str, tenant: str, consumer: str, event_id: uuid.UUID,
                            started: Event, results: Queue) -> None:
    conn = connect(app)
    try:
        begin_m00(conn, tenant)
        started.set()
        inserted = conn.execute(
            """INSERT INTO fm_v14.m00_inbox
               (tenant_id,consumer,event_id,payload_hash,receipt_ref)
               VALUES (%s,%s,%s,%s,'SYNTHETIC_CONCURRENT_RECEIPT')
               ON CONFLICT (tenant_id,consumer,event_id) DO NOTHING""",
            (tenant, consumer, event_id, HASH),
        ).rowcount
        conn.commit()
        results.put(("ok", {"inbox_inserted": inserted}))
    except Exception as exc:
        conn.rollback()
        results.put(("error", type(exc).__name__))
    finally:
        conn.close()


def assert_count(conn: psycopg.Connection, query: str, params: tuple, expected: int) -> None:
    actual = conn.execute(query, params).fetchone()[0]
    if actual != expected:
        raise AssertionError(f"expected {expected} rows, got {actual}: {query}")


def main() -> None:
    with psycopg.connect() as conn:
        version = int(conn.execute("SHOW server_version_num").fetchone()[0])
        database = conn.execute("SELECT current_database()").fetchone()[0]
        if not 160000 <= version < 170000 or not database.startswith("fm_v14_synthetic_"):
            raise RuntimeError(f"synthetic PG16 database required; version={version}, database={database}")

    event_id = uuid.uuid4()
    occurred_at = datetime.now(timezone.utc)
    values = event_values(TENANT_A, event_id, occurred_at, uuid.uuid4())

    winner = connect("issue26-event-a")
    started = Event()
    results: Queue = Queue()
    thread = Thread(target=blocked_event_duplicate, args=("issue26-event-b", values, started, results), daemon=True)
    try:
        begin_m00(winner, TENANT_A)
        insert_identity_and_outbox(winner, values)
        thread.start()
        if not started.wait(5):
            raise AssertionError("event duplicate session did not start")
        try:
            event_wait = wait_for_lock("issue26-event-b")
        except Exception:
            winner.rollback()
            thread.join(12)
            raise
        winner.commit()
        thread.join(12)
        if thread.is_alive():
            raise AssertionError("event duplicate session did not finish")
        status, event_duplicate_result = results.get(timeout=2)
        if status != "ok" or event_duplicate_result != {"identity_inserted": 0, "outbox_inserted": 0}:
            raise AssertionError(f"event duplicate did not become a no-op: {status}, {event_duplicate_result}")
    finally:
        if not winner.closed:
            winner.close()

    with psycopg.connect() as verify:
        assert_count(verify, "SELECT count(*) FROM fm_v14.m00_event_identity WHERE tenant_id=%s AND event_id=%s",
                     (TENANT_A, event_id), 1)
        assert_count(verify, "SELECT count(*) FROM fm_v14.m00_outbox WHERE tenant_id=%s AND event_id=%s",
                     (TENANT_A, event_id), 1)

    consumer = "issue26-concurrency-consumer"
    inbox_winner = connect("issue26-inbox-a")
    inbox_started = Event()
    inbox_results: Queue = Queue()
    inbox_winner.execute("BEGIN")
    inbox_winner.execute("SET LOCAL ROLE fm_v14_m00")
    inbox_winner.execute("SELECT set_config('fm_v14.tenant_id', %s, true)", (TENANT_A,))
    inbox_winner.execute(
        """INSERT INTO fm_v14.m00_inbox
           (tenant_id,consumer,event_id,payload_hash,receipt_ref)
           VALUES (%s,%s,%s,%s,'SYNTHETIC_CONCURRENT_RECEIPT')""",
        (TENANT_A, consumer, event_id, HASH),
    )
    inbox_thread = Thread(
        target=blocked_inbox_duplicate,
        args=("issue26-inbox-b", TENANT_A, consumer, event_id, inbox_started, inbox_results),
        daemon=True,
    )
    try:
        inbox_thread.start()
        if not inbox_started.wait(5):
            raise AssertionError("inbox duplicate session did not start")
        try:
            inbox_wait = wait_for_lock("issue26-inbox-b")
        except Exception:
            inbox_winner.rollback()
            inbox_thread.join(12)
            raise
        inbox_winner.commit()
        inbox_thread.join(12)
        if inbox_thread.is_alive():
            raise AssertionError("inbox duplicate session did not finish")
        status, inbox_duplicate_result = inbox_results.get(timeout=2)
        if status != "ok" or inbox_duplicate_result != {"inbox_inserted": 0}:
            raise AssertionError(f"inbox duplicate did not become a no-op: {status}, {inbox_duplicate_result}")
    finally:
        if not inbox_winner.closed:
            inbox_winner.close()

    tenant_b_values = event_values(TENANT_B, event_id, occurred_at + timedelta(seconds=1), uuid.uuid4())
    tenant_b_conn = connect("issue26-tenant-b")
    try:
        begin_m00(tenant_b_conn, TENANT_B)
        insert_identity_and_outbox(tenant_b_conn, tenant_b_values)
        tenant_b_conn.commit()
    finally:
        tenant_b_conn.close()

    with psycopg.connect() as verify:
        for tenant in (TENANT_A, TENANT_B):
            assert_count(verify, "SELECT count(*) FROM fm_v14.m00_event_identity WHERE tenant_id=%s AND event_id=%s",
                         (tenant, event_id), 1)
            assert_count(verify, "SELECT count(*) FROM fm_v14.m00_outbox WHERE tenant_id=%s AND event_id=%s",
                         (tenant, event_id), 1)
        assert_count(verify, "SELECT count(*) FROM fm_v14.m00_inbox WHERE tenant_id=%s AND consumer=%s AND event_id=%s",
                     (TENANT_A, consumer, event_id), 1)

    evidence = {
        "status": "PASS",
        "scope": "SYNTHETIC_DEV_SANDBOX_ONLY",
        "postgres_server_version_num": version,
        "database": database,
        "event_identity_outbox_concurrency": {
            "second_transaction": event_duplicate_result,
            "observed_wait": event_wait,
        },
        "inbox_idempotency_concurrency": {
            "second_transaction": inbox_duplicate_result,
            "observed_wait": inbox_wait,
        },
        "same_event_uuid_in_two_tenants": "PASS",
        "production_usable": False,
    }
    evidence_dir = Path("evidence")
    evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / "issue26_pg16_concurrency.json").write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("ISSUE26_PG16_CONCURRENCY_PASS")


if __name__ == "__main__":
    main()
