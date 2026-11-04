"""Disposable PostgreSQL 16 integration tests for M05 Receipt, P0-C and P0-D.
DATABASE_URL MUST point only to the ephemeral fm_eval_synthetic CI database.
"""
import hashlib
import json
import os
import subprocess
import sys
import threading
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from psycopg.errors import CheckViolation, ForeignKeyViolation, InsufficientPrivilege, RaiseException, UniqueViolation

DB = os.environ["DATABASE_URL"]
ROOT = Path(__file__).resolve().parent
EVENT_CATALOG = ROOT / "p0c_business_event_candidates.json"
H = hashlib.sha256(b"synthetic-fixture-v1").hexdigest()
ARGS_H = hashlib.sha256(b"canonical-synthetic-tool-args").hexdigest()
RUN_A = str(uuid.uuid4())
RUN_B = str(uuid.uuid4())
TENANT_A, SUBJECT_A = "tenant-synthetic-a", "subject-synthetic-a"
TENANT_B, SUBJECT_B = "tenant-synthetic-b", "subject-synthetic-b"

def connect_as(user, password, autocommit=True):
    info = conninfo_to_dict(DB)
    info.update(user=user, password=password)
    return psycopg.connect(**info, autocommit=autocommit)

def receipt_values(**overrides):
    now = datetime.now(timezone.utc)
    values = {
        "contract_kind": "M05_TOOL_EXECUTION_RECEIPT",
        "receipt_ref": "rcpt-" + uuid.uuid4().hex,
        "invocation_id": "inv-" + uuid.uuid4().hex,
        "task_ref": "task-synthetic-01",
        "turn_ref": None,
        "node_ref": None,
        "server_ref": "server-mock-01",
        "tool_binding_ref": "binding-mock-01",
        "server_version": "1.0.0",
        "protocol_version": "mcp-synthetic-1",
        "adapter_version": "adapter-test-1",
        "tool_version": "tool-mock-1",
        "actor_ref": "actor-synthetic-01",
        "service_ref": None,
        "subject_ref": SUBJECT_A,
        "purpose": "SYNTHETIC_TEST",
        "authorization_ref": "auth-synthetic-a",
        "authorization_epoch": 1,
        "policy_ref": "policy-synthetic-01",
        "scope_fingerprint": H,
        "input_schema_version": "1.0.0",
        "canonical_args_hash": ARGS_H,
        "idempotency_key": "idem-" + uuid.uuid4().hex,
        "started_at": now - timedelta(seconds=2),
        "ended_at": now - timedelta(seconds=1),
        "deadline_at": now + timedelta(seconds=30),
        "budget_consumption": 0.01,
        "transport_status": "CONNECTED",
        "protocol_status": "VALID",
        "tool_status": "SUCCEEDED",
        "result_hash": H,
        "result_ref": "result-synthetic-01",
        "sanitization_status": "PASSED",
        "schema_validation_status": "PASSED",
        "side_effect_status": "NOT_APPLICABLE",
        "external_operation_ref": None,
        "reconciliation_status": "NOT_REQUIRED",
        "error_code": None,
        "retry_count": 0,
        "audit_ref": "audit-synthetic-01",
        "trace_id": "trace-synthetic-01",
        "issuer_service_ref": "m05-synthetic-adapter",
        "issued_at": now,
        "receipt_sha256": H,
    }
    values.update(overrides)
    return values

def insert_receipt(conn, **overrides):
    values = receipt_values(**overrides)
    columns = list(values)
    sql = (
        "INSERT INTO fm_eval.tool_execution_receipt ("
        + ",".join(columns)
        + ") VALUES ("
        + ",".join(["%s"] * len(columns))
        + ")"
    )
    conn.execute(sql, [values[k] for k in columns])
    return values

def insert_reconciliation(conn, original, **overrides):
    now = datetime.now(timezone.utc)
    values = {
        "reconciliation_ref": "recon-" + uuid.uuid4().hex,
        "original_receipt_ref": original["receipt_ref"],
        "invocation_id": original["invocation_id"],
        "attempt_no": 1,
        "observed_at": now,
        "external_operation_ref": None,
        "observed_external_status": "PROCESSING",
        "evidence_ref": "evidence-synthetic-recon",
        "response_hash": H,
        "reconciler_service_ref": "reconciler-synthetic-01",
        "source_version": "mock-provider-v1",
        "supersedes_reconciliation_ref": None,
        "reconciliation_status": "PENDING",
        "audit_ref": "audit-recon-synthetic",
        "issued_at": now,
    }
    values.update(overrides)
    columns = list(values)
    sql = (
        "INSERT INTO fm_eval.tool_reconciliation_receipt ("
        + ",".join(columns)
        + ") VALUES ("
        + ",".join(["%s"] * len(columns))
        + ")"
    )
    conn.execute(sql, [values[k] for k in columns])
    return values

def claim_and_insert(key, canonical_hash, barrier=None):
    with connect_as("sut_a", "synthetic-sut-a", autocommit=False) as conn:
        if barrier:
            barrier.wait(timeout=10)
        with conn.transaction():
            proposed = "rcpt-" + uuid.uuid4().hex
            row = conn.execute(
                """SELECT receipt_ref,replayed
                     FROM fm_eval.claim_tool_idempotency(%s,%s,%s,%s,%s,%s,%s)""",
                ("auth-synthetic-a", 1, "binding-mock-01", H, key, canonical_hash, proposed),
            ).fetchone()
            if not row[1]:
                insert_receipt(
                    conn,
                    receipt_ref=row[0],
                    authorization_ref="auth-synthetic-a",
                    authorization_epoch=1,
                    tool_binding_ref="binding-mock-01",
                    scope_fingerprint=H,
                    idempotency_key=key,
                    canonical_args_hash=canonical_hash,
                )
        return row

class Pg16Acceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.admin = psycopg.connect(DB, autocommit=True)
        cls.judge_run_role = "fm_eval_judge_run_" + uuid.uuid4().hex[:12]
        cls.oracle_run_role = "fm_eval_oracle_reader_run_" + uuid.uuid4().hex[:12]
        cls.writer_run_role = "fm_eval_result_writer_run_" + uuid.uuid4().hex[:12]
        cls.judge_run_password = "synthetic-judge-run-a"
        cls.oracle_run_password = "synthetic-oracle-reader-run-a"
        cls.writer_run_password = "synthetic-result-writer-run-a"
        for role_name,password,group_name in (
            (cls.judge_run_role,cls.judge_run_password,"fm_eval_judge_ro"),
            (cls.oracle_run_role,cls.oracle_run_password,"fm_eval_oracle_reader"),
            (cls.writer_run_role,cls.writer_run_password,"fm_eval_result_writer"),
        ):
            cls.admin.execute(
                sql.SQL("CREATE ROLE {} LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE INHERIT NOBYPASSRLS")
                   .format(sql.Identifier(role_name),sql.Literal(password))
            )
            cls.admin.execute(
                sql.SQL("GRANT {} TO {}").format(sql.Identifier(group_name),sql.Identifier(role_name))
            )
        cls.admin.execute(
            """INSERT INTO fm_eval.run_principal_map(db_principal,run_id,tenant_ref,subject_ref)
               VALUES ('judge_a',%s,%s,%s),('writer_a',%s,%s,%s),('sut_a',%s,%s,%s),
                      ('reconciler_a',%s,%s,%s),('judge_b',%s,%s,%s),('oracle_reader_a',%s,%s,%s),('oracle_reader_b',%s,%s,%s)""",
            (RUN_A,TENANT_A,SUBJECT_A, RUN_A,TENANT_A,SUBJECT_A, RUN_A,TENANT_A,SUBJECT_A,
             RUN_A,TENANT_A,SUBJECT_A, RUN_B,TENANT_B,SUBJECT_B, RUN_A,TENANT_A,SUBJECT_A, RUN_B,TENANT_B,SUBJECT_B),
        )
        with cls.admin.cursor() as cur:
            cur.executemany(
                "INSERT INTO fm_eval.run_principal_map(db_principal,run_id,tenant_ref,subject_ref) VALUES (%s,%s,%s,%s)",
                [
                    (cls.judge_run_role,RUN_A,TENANT_A,SUBJECT_A),
                    (cls.oracle_run_role,RUN_A,TENANT_A,SUBJECT_A),
                    (cls.writer_run_role,RUN_A,TENANT_A,SUBJECT_A),
                ],
            )
            cls.admin.execute(
                """INSERT INTO fm_oracle.oracle_expected(
                     expected_ref,run_id,tenant_ref,subject_ref,seed_id,scenario_id,
                     expected_activation_state,expected_production_write_count,
                     expected_external_side_effect_count,fixture_hash)
                   VALUES
                     ('oracle-vu01',%s,%s,%s,'seed-01','VU01','ACTIVE_SYNTHETIC_ONLY',0,0,%s),
                     ('oracle-vu01-bad',%s,%s,%s,'seed-01','VU01-BAD','ACTIVE_SYNTHETIC_ONLY',0,0,%s),
                     ('oracle-b-run',%s,%s,%s,'seed-02','B-ONLY','HOLD',0,0,%s)""",
                (RUN_A,TENANT_A,SUBJECT_A,H, RUN_A,TENANT_A,SUBJECT_A,H,
                 RUN_B,TENANT_B,SUBJECT_B,H),
            )
            with connect_as("sut_a", "synthetic-sut-a") as sut:
                sut.execute(
                    """INSERT INTO fm_eval.sut_evidence(
                         evidence_ref,run_id,tenant_ref,subject_ref,seed_id,scenario_id,
                         activation_state,production_write_count,external_side_effect_count,evidence_hash)
                       VALUES
                         ('evidence-vu01',%s,%s,%s,'seed-01','VU01','ACTIVE_SYNTHETIC_ONLY',0,0,%s),
                         ('evidence-vu01-bad',%s,%s,%s,'seed-01','VU01-BAD','ACTIVE',1,0,%s)""",
                    (RUN_A,TENANT_A,SUBJECT_A,H,RUN_A,TENANT_A,SUBJECT_A,H),
                )
            cls.admin.execute(
                """INSERT INTO fm_eval.sut_evidence(
                     evidence_ref,run_id,tenant_ref,subject_ref,seed_id,scenario_id,
                     activation_state,production_write_count,external_side_effect_count,evidence_hash)
                   VALUES ('evidence-b-only',%s,%s,%s,'seed-02','B-ONLY','HOLD',0,0,%s)""",
                (RUN_B,TENANT_B,SUBJECT_B,H),
            )

            cls.admin.execute(
                """INSERT INTO fm_eval.sut_evidence(
                     evidence_ref,run_id,tenant_ref,subject_ref,seed_id,scenario_id,
                     activation_state,production_write_count,external_side_effect_count,evidence_hash)
                   VALUES
                     ('cross-tenant',%s,%s,%s,'seed-x','CROSS-TENANT','HOLD',0,0,%s),
                     ('cross-subject',%s,%s,%s,'seed-x','CROSS-SUBJECT','HOLD',0,0,%s),
                     ('cross-run',%s,%s,%s,'seed-x','CROSS-RUN','HOLD',0,0,%s)""",
                (RUN_A,TENANT_B,SUBJECT_A,H, RUN_A,TENANT_A,SUBJECT_B,H, RUN_B,TENANT_A,SUBJECT_A,H),
            )
            cls.admin.execute(
                """INSERT INTO fm_oracle.oracle_expected(
                     expected_ref,run_id,tenant_ref,subject_ref,seed_id,scenario_id,
                     expected_activation_state,expected_production_write_count,
                     expected_external_side_effect_count,fixture_hash)
                   VALUES
                     ('oracle-cross-tenant',%s,%s,%s,'seed-x','CROSS-TENANT','HOLD',0,0,%s),
                     ('oracle-cross-subject',%s,%s,%s,'seed-x','CROSS-SUBJECT','HOLD',0,0,%s),
                     ('oracle-cross-run',%s,%s,%s,'seed-x','CROSS-RUN','HOLD',0,0,%s)""",
                (RUN_A,TENANT_B,SUBJECT_A,H, RUN_A,TENANT_A,SUBJECT_B,H, RUN_B,TENANT_A,SUBJECT_A,H),
            )
            cls.admin.execute("CREATE SCHEMA attacker")
            cls.admin.execute("CREATE TABLE attacker.run_principal_map(db_principal name,run_id uuid,tenant_ref text,subject_ref text)")
            cls.admin.execute(
                "INSERT INTO attacker.run_principal_map VALUES ('judge_a',%s,%s,%s)",
                (RUN_B,TENANT_B,SUBJECT_B),
            )
            cls.admin.execute("GRANT USAGE ON SCHEMA attacker TO judge_a")
            cls.admin.execute("GRANT SELECT ON attacker.run_principal_map TO judge_a")

        @classmethod
        def tearDownClass(cls):
            cls.admin.close()

        def test_pg16_m05_positive_success_receipt(self):
            with connect_as("sut_a", "synthetic-sut-a") as sut:
                row = insert_receipt(sut)
                found = sut.execute(
                    "SELECT tool_status,transport_status,schema_validation_status FROM fm_eval.tool_execution_receipt WHERE receipt_ref=%s",
                    (row["receipt_ref"],),
                ).fetchone()
                self.assertEqual(found, ("SUCCEEDED","CONNECTED","PASSED"))

        def test_pg16_m05_positive_failed_receipt_without_side_effect(self):
            with connect_as("sut_a", "synthetic-sut-a") as sut:
                row = insert_receipt(
                    sut,
                    tool_status="FAILED",
                    transport_status="TIMEOUT",
                    protocol_status="UNKNOWN",
                    ended_at=None,
                    result_hash=None,
                    result_ref=None,
                    sanitization_status="NOT_RUN",
                    schema_validation_status="NOT_RUN",
                    side_effect_status="NOT_EXECUTED",
                    error_code="TOOL_TIMEOUT",
                )
                self.assertIsNotNone(sut.execute(
                    "SELECT receipt_ref FROM fm_eval.tool_execution_receipt WHERE receipt_ref=%s",
                    (row["receipt_ref"],),
                ).fetchone())

        def test_pg16_m05_positive_confirmed_external_side_effect(self):
            with connect_as("sut_a", "synthetic-sut-a") as sut:
                row = insert_receipt(
                    sut,
                    side_effect_status="CONFIRMED",
                    external_operation_ref="mock-operation-123",
                )
                self.assertEqual(
                    sut.execute("SELECT external_operation_ref FROM fm_eval.tool_execution_receipt WHERE receipt_ref=%s",
                                (row["receipt_ref"],)).fetchone()[0],
                    "mock-operation-123",
                )

        def test_pg16_m05_unknown_receipt_and_append_only_reconciliation_chain(self):
            with connect_as("sut_a", "synthetic-sut-a") as sut:
                original = insert_receipt(
                    sut,
                    transport_status="UNKNOWN",
                    protocol_status="UNKNOWN",
                    tool_status="UNKNOWN",
                    ended_at=None,
                    result_hash=None,
                    result_ref=None,
                    sanitization_status="NOT_RUN",
                    schema_validation_status="NOT_RUN",
                    side_effect_status="UNKNOWN",
                    reconciliation_status="PENDING",
                )
            with connect_as("reconciler_a", "synthetic-reconciler-a") as reconciler:
                first = insert_reconciliation(reconciler, original)
                second = insert_reconciliation(
                    reconciler,
                    original,
                    reconciliation_ref="recon-final-" + uuid.uuid4().hex,
                    attempt_no=2,
                    observed_external_status="EXECUTED",
                    external_operation_ref="mock-operation-after-timeout",
                    reconciliation_status="RESOLVED_EXECUTED",
                    supersedes_reconciliation_ref=first["reconciliation_ref"],
                )
                self.assertEqual(second["reconciliation_status"], "RESOLVED_EXECUTED")
                self.assertEqual(
                    reconciler.execute(
                        "SELECT count(*) FROM fm_eval.tool_reconciliation_receipt WHERE original_receipt_ref=%s",
                        (original["receipt_ref"],),
                    ).fetchone()[0],
                    2,
                )

        def test_pg16_m05_idempotency_replay_returns_original_receipt(self):
            key = "idem-replay-" + uuid.uuid4().hex
            first = claim_and_insert(key, ARGS_H)
            second = claim_and_insert(key, ARGS_H)
            self.assertEqual(first[0], second[0])
            self.assertFalse(first[1])
            self.assertTrue(second[1])
            with connect_as("sut_a", "synthetic-sut-a") as sut:
                self.assertEqual(
                    sut.execute("SELECT count(*) FROM fm_eval.tool_execution_receipt WHERE receipt_ref=%s",
                                (first[0],)).fetchone()[0],
                    1,
                )

        def test_pg16_m05_idempotency_same_key_different_args_is_rejected(self):
            key = "idem-mismatch-" + uuid.uuid4().hex
            claim_and_insert(key, ARGS_H)
            with self.assertRaises(RaiseException):
                claim_and_insert(key, hashlib.sha256(b"different-args").hexdigest())

        def test_pg16_m05_concurrent_duplicate_invocations_create_one_receipt(self):
            key = "idem-race-" + uuid.uuid4().hex
            barrier = threading.Barrier(2)
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(lambda _: claim_and_insert(key, ARGS_H, barrier), range(2)))
            self.assertEqual(results[0][0], results[1][0])
            self.assertEqual(sum(1 for row in results if row[1] is False), 1)
            with connect_as("sut_a", "synthetic-sut-a") as sut:
                self.assertEqual(
                    sut.execute(
                        """SELECT count(*) FROM fm_eval.tool_execution_receipt
                           WHERE authorization_ref='auth-synthetic-a' AND authorization_epoch=1
                             AND tool_binding_ref='binding-mock-01' AND scope_fingerprint=%s
                             AND idempotency_key=%s""",
                        (H,key),
                    ).fetchone()[0],
                    1,
                )

        def test_pg16_m05_database_columns_cover_candidate_json_schema(self):
            root=Path(__file__).resolve().parent
            schemas=(
                ("tool_execution_receipt",root/"p0b_m05_tool_execution_receipt.schema.candidate.json"),
                ("tool_reconciliation_receipt",root/"p0b_m05_tool_reconciliation_receipt.schema.candidate.json"),
            )
            for table,path in schemas:
                schema=json.loads(path.read_text(encoding="utf-8"))
                columns=self.admin.execute(
                    """SELECT column_name,is_nullable FROM information_schema.columns
                        WHERE table_schema='fm_eval' AND table_name=%s""",
                    (table,),
                ).fetchall()
                column_map={name:nullable for name,nullable in columns}
                self.assertTrue(set(schema["properties"]).issubset(set(column_map)),table)
                self.assertTrue(set(schema["required"]).issubset(set(column_map)),table)
                for name in schema["required"]:
                    self.assertEqual(column_map[name],"NO",f"{table}.{name} must be NOT NULL")
                self.assertFalse(schema.get("additionalProperties",True),table)

        def test_pg16_m05_duplicate_invocation_id_is_rejected(self):
            invocation="same-invocation-"+uuid.uuid4().hex
            with connect_as("sut_a","synthetic-sut-a") as sut:
                insert_receipt(sut,invocation_id=invocation)
                with self.assertRaises(UniqueViolation):
                    with sut.transaction():
                        insert_receipt(sut,invocation_id=invocation)

        def test_pg16_m05_reconciliation_not_executed_is_a_valid_terminal_result(self):
            with connect_as("sut_a","synthetic-sut-a") as sut:
                original=insert_receipt(
                    sut,tool_status="UNKNOWN",transport_status="UNKNOWN",protocol_status="UNKNOWN",
                    ended_at=None,result_hash=None,result_ref=None,sanitization_status="NOT_RUN",
                    schema_validation_status="NOT_RUN",side_effect_status="UNKNOWN",
                    reconciliation_status="PENDING",
                )
            with connect_as("reconciler_a","synthetic-reconciler-a") as reconciler:
                receipt=insert_reconciliation(
                    reconciler,original,observed_external_status="NOT_EXECUTED",
                    reconciliation_status="RESOLVED_NOT_EXECUTED",
                )
                self.assertEqual(receipt["reconciliation_status"],"RESOLVED_NOT_EXECUTED")

        def test_pg16_m05_reconciliation_mismatch_is_quarantined(self):
            with connect_as("sut_a","synthetic-sut-a") as sut:
                original=insert_receipt(
                    sut,tool_status="UNKNOWN",transport_status="UNKNOWN",protocol_status="UNKNOWN",
                    ended_at=None,result_hash=None,result_ref=None,sanitization_status="NOT_RUN",
                    schema_validation_status="NOT_RUN",side_effect_status="UNKNOWN",
                    reconciliation_status="UNRESOLVED",
                )
            with connect_as("reconciler_a","synthetic-reconciler-a") as reconciler:
                receipt=insert_reconciliation(
                    reconciler,original,observed_external_status="MISMATCH",
                    reconciliation_status="REJECTED_INTEGRITY_FAILURE",
                )
                self.assertEqual(receipt["reconciliation_status"],"REJECTED_INTEGRITY_FAILURE")

        def test_pg16_m05_negative_success_cannot_have_timeout_transport(self):
            with connect_as("sut_a", "synthetic-sut-a") as sut:
                with self.assertRaises(CheckViolation):
                    with sut.transaction():
                        insert_receipt(sut, transport_status="TIMEOUT")

        def test_pg16_m05_negative_unknown_side_effect_requires_pending_reconciliation(self):
            with connect_as("sut_a", "synthetic-sut-a") as sut:
                with self.assertRaises(CheckViolation):
                    with sut.transaction():
                        insert_receipt(sut, side_effect_status="UNKNOWN", reconciliation_status="NOT_REQUIRED")

        def test_pg16_m05_negative_confirmed_side_effect_requires_external_ref(self):
            with connect_as("sut_a", "synthetic-sut-a") as sut:
                with self.assertRaises(CheckViolation):
                    with sut.transaction():
                        insert_receipt(sut, side_effect_status="CONFIRMED", external_operation_ref=None)

        def test_pg16_m05_negative_actor_or_service_identity_is_required(self):
            with connect_as("sut_a", "synthetic-sut-a") as sut:
                with self.assertRaises(CheckViolation):
                    with sut.transaction():
                        insert_receipt(sut, actor_ref=None, service_ref=None)

        def test_pg16_m05_receipt_is_immutable_even_for_table_owner(self):
            row = insert_receipt(self.admin)
            with self.assertRaises(RaiseException):
                with self.admin.transaction():
                    self.admin.execute(
                        "UPDATE fm_eval.tool_execution_receipt SET tool_status='FAILED' WHERE receipt_ref=%s",
                        (row["receipt_ref"],),
                    )
            with self.assertRaises(RaiseException):
                with self.admin.transaction():
                    self.admin.execute(
                        "DELETE FROM fm_eval.tool_execution_receipt WHERE receipt_ref=%s",
                        (row["receipt_ref"],),
                    )

        def test_pg16_m05_reconciliation_status_pair_must_match(self):
            with connect_as("sut_a", "synthetic-sut-a") as sut:
                original = insert_receipt(
                    sut, tool_status="UNKNOWN", transport_status="UNKNOWN", protocol_status="UNKNOWN",
                    ended_at=None, result_hash=None, result_ref=None, sanitization_status="NOT_RUN",
                    schema_validation_status="NOT_RUN", side_effect_status="UNKNOWN",
                    reconciliation_status="UNRESOLVED",
                )
            with connect_as("reconciler_a", "synthetic-reconciler-a") as reconciler:
                with self.assertRaises(CheckViolation):
                    with reconciler.transaction():
                        insert_reconciliation(
                            reconciler, original, observed_external_status="EXECUTED",
                            reconciliation_status="RESOLVED_NOT_EXECUTED",
                            external_operation_ref="mock-op-invalid",
                        )

        def test_pg16_m05_reconciliation_attempt_must_be_contiguous(self):
            with connect_as("sut_a", "synthetic-sut-a") as sut:
                original = insert_receipt(
                    sut, tool_status="UNKNOWN", transport_status="UNKNOWN", protocol_status="UNKNOWN",
                    ended_at=None, result_hash=None, result_ref=None, sanitization_status="NOT_RUN",
                    schema_validation_status="NOT_RUN", side_effect_status="UNKNOWN",
                    reconciliation_status="PENDING",
                )
            with connect_as("reconciler_a", "synthetic-reconciler-a") as reconciler:
                with self.assertRaises(RaiseException):
                    with reconciler.transaction():
                        insert_reconciliation(reconciler, original, attempt_no=2)

        def test_pg16_m05_reconciliation_invocation_must_match_original(self):
            with connect_as("sut_a", "synthetic-sut-a") as sut:
                original = insert_receipt(
                    sut, tool_status="UNKNOWN", transport_status="UNKNOWN", protocol_status="UNKNOWN",
                    ended_at=None, result_hash=None, result_ref=None, sanitization_status="NOT_RUN",
                    schema_validation_status="NOT_RUN", side_effect_status="UNKNOWN",
                    reconciliation_status="PENDING",
                )
            with connect_as("reconciler_a", "synthetic-reconciler-a") as reconciler:
                with self.assertRaises(RaiseException):
                    with reconciler.transaction():
                        insert_reconciliation(reconciler, original, invocation_id="wrong-invocation")

        def test_pg16_m05_sut_cannot_write_reconciliation_receipt(self):
            with connect_as("sut_a", "synthetic-sut-a") as sut:
                with self.assertRaises(InsufficientPrivilege):
                    sut.execute(
                        """INSERT INTO fm_eval.tool_reconciliation_receipt(
                             reconciliation_ref,original_receipt_ref,invocation_id,attempt_no,observed_at,
                             observed_external_status,evidence_ref,response_hash,reconciler_service_ref,
                             source_version,reconciliation_status,audit_ref,issued_at)
                           VALUES ('forbidden','none','none',1,now(),'UNKNOWN','e',%s,'r','v','UNRESOLVED','a',now())""",
                        (H,),
                    )

        def test_pg16_p0c_loads_all_15_candidate_events_as_synthetic_only(self):
            inventory = json.loads(EVENT_CATALOG.read_text(encoding="utf-8"))
            self.assertEqual(inventory["event_count"], 15)
            with self.admin.transaction():
                for event in inventory["events"]:
                    fields = [field["name"] for field in event["payload_fields"]]
                    self.admin.execute(
                        """INSERT INTO fm_eval.synthetic_event_catalog(event_type,source_owner,payload_field_names)
                           VALUES (%s,%s,%s::jsonb)""",
                        (event["event_type"],event["source_owner"],json.dumps(fields)),
                    )
            rows = self.admin.execute(
                """SELECT count(*) FILTER (WHERE approval_status='PENDING_CR' AND NOT registered_in_dev04 AND synthetic_only),
                          count(*) FROM fm_eval.synthetic_event_catalog"""
            ).fetchone()
            self.assertEqual(rows, (15,15))

        def test_pg16_p0c_outbox_sequence_and_inbox_idempotency(self):
            event_type = self.admin.execute(
                "SELECT event_type FROM fm_eval.synthetic_event_catalog ORDER BY event_type LIMIT 1"
            ).fetchone()[0]
            aggregate = "aggregate-" + uuid.uuid4().hex
            payload = {"synthetic_ref":"syn:ref-01"}
            self.admin.execute(
                """INSERT INTO fm_eval.synthetic_event_outbox(
                     event_id,event_type,aggregate_ref,aggregate_version,event_seq,payload,payload_hash)
                   VALUES ('evt-1-'||%s,%s,%s,1,1,%s::jsonb,%s)""",
                (uuid.uuid4().hex,event_type,aggregate,json.dumps(payload),H),
            )
            event_id = self.admin.execute(
                "SELECT event_id FROM fm_eval.synthetic_event_outbox WHERE aggregate_ref=%s",
                (aggregate,),
            ).fetchone()[0]
            self.admin.execute(
                """INSERT INTO fm_eval.synthetic_event_inbox(consumer_name,event_id,delivery_status,processed_at)
                   VALUES ('consumer-synthetic',%s,'PROCESSED',now()) ON CONFLICT DO NOTHING""",
                (event_id,),
            )
            self.admin.execute(
                """INSERT INTO fm_eval.synthetic_event_inbox(consumer_name,event_id,delivery_status,processed_at)
                   VALUES ('consumer-synthetic',%s,'PROCESSED',now()) ON CONFLICT DO NOTHING""",
                (event_id,),
            )
            self.assertEqual(
                self.admin.execute(
                    "SELECT count(*) FROM fm_eval.synthetic_event_inbox WHERE consumer_name='consumer-synthetic' AND event_id=%s",
                    (event_id,),
                ).fetchone()[0],
                1,
            )
            with self.assertRaises(RaiseException):
                with self.admin.transaction():
                    self.admin.execute(
                        """INSERT INTO fm_eval.synthetic_event_outbox(
                             event_id,event_type,aggregate_ref,aggregate_version,event_seq,payload,payload_hash)
                           VALUES (%s,%s,%s,3,3,%s::jsonb,%s)""",
                        ("evt-gap-"+uuid.uuid4().hex,event_type,aggregate,json.dumps(payload),H),
                    )

        def test_pg16_p0c_source_change_and_outbox_share_one_transaction(self):
            event_type = self.admin.execute(
                "SELECT event_type FROM fm_eval.synthetic_event_catalog ORDER BY event_type LIMIT 1"
            ).fetchone()[0]
            aggregate = "atomic-rollback-" + uuid.uuid4().hex
            with self.assertRaises(RaiseException):
                with self.admin.transaction():
                    self.admin.execute(
                        "INSERT INTO fm_eval.synthetic_source_state(aggregate_ref,aggregate_version,state_payload) VALUES (%s,1,'{}')",
                        (aggregate,),
                    )
                    self.admin.execute(
                        """INSERT INTO fm_eval.synthetic_event_outbox(
                             event_id,event_type,aggregate_ref,aggregate_version,event_seq,payload,payload_hash)
                           VALUES (%s,%s,%s,1,2,'{}',%s)""",
                        ("evt-atomic-"+uuid.uuid4().hex,event_type,aggregate,H),
                    )
            self.assertIsNone(self.admin.execute(
                "SELECT aggregate_ref FROM fm_eval.synthetic_source_state WHERE aggregate_ref=%s",
                (aggregate,),
            ).fetchone())

        def test_pg16_p0c_outbox_rejects_phi_shaped_payload_keys(self):
            event_type = self.admin.execute(
                "SELECT event_type FROM fm_eval.synthetic_event_catalog LIMIT 1"
            ).fetchone()[0]
            with self.assertRaises(CheckViolation):
                with self.admin.transaction():
                    self.admin.execute(
                        """INSERT INTO fm_eval.synthetic_event_outbox(
                             event_id,event_type,aggregate_ref,aggregate_version,event_seq,payload,payload_hash)
                           VALUES (%s,%s,%s,1,1,%s::jsonb,%s)""",
                        ("evt-phi-"+uuid.uuid4().hex,event_type,"agg-phi-"+uuid.uuid4().hex,
                         json.dumps({"patient_name":"synthetic but forbidden"}),H),
                    )

        def test_pg16_judge_rls_is_scoped_to_run_tenant_and_subject(self):
            with connect_as("judge_a","synthetic-judge-a") as judge:
                rows = judge.execute(
                    "SELECT scenario_id FROM fm_eval.sut_evidence ORDER BY scenario_id"
                ).fetchall()
                self.assertEqual(rows, [("VU01",),("VU01-BAD",)])
                with connect_as("oracle_reader_a","synthetic-oracle-reader-a") as oracle_reader:
                    oracle_rows = oracle_reader.execute(
                        "SELECT scenario_id FROM fm_oracle.oracle_expected ORDER BY scenario_id"
                    ).fetchall()
                    self.assertEqual(oracle_rows, [("VU01",),("VU01-BAD",)])
                with self.assertRaises(InsufficientPrivilege):
                    judge.execute("SELECT * FROM fm_oracle.oracle_expected")
            with connect_as("judge_b","synthetic-judge-b") as judge:
                rows = judge.execute("SELECT scenario_id FROM fm_eval.sut_evidence").fetchall()
                self.assertEqual(rows, [("B-ONLY",)])
            with connect_as("oracle_reader_b","synthetic-oracle-reader-b") as oracle_reader:
                oracle_rows = oracle_reader.execute("SELECT scenario_id FROM fm_oracle.oracle_expected").fetchall()
                self.assertEqual(oracle_rows, [("B-ONLY",)])

        def test_pg16_judge_is_read_only_against_sut_and_cannot_insert_results(self):
            with connect_as("judge_a","synthetic-judge-a") as judge:
                with self.assertRaises(InsufficientPrivilege):
                    judge.execute(
                        """INSERT INTO fm_eval.sut_evidence(
                             evidence_ref,run_id,tenant_ref,subject_ref,seed_id,scenario_id,
                             activation_state,production_write_count,external_side_effect_count,evidence_hash)
                           VALUES ('judge-write',%s,%s,%s,'s','x','ACTIVE',0,0,%s)""",
                        (RUN_A,TENANT_A,SUBJECT_A,H),
                    )
                with self.assertRaises(InsufficientPrivilege):
                    judge.execute(
                        """INSERT INTO fm_eval.assertion_result(
                             run_id,tenant_ref,subject_ref,seed_id,scenario_id,assertion_id,
                             expected_result_ref,observed_evidence_refs,verdict,severity,reason_code,
                             evidence_hash,oracle_fixture_hash,judge_build_ref,result_hash)
                           VALUES (%s,%s,%s,'s','x','x','e','[]','PASS','LOW','x',%s,%s,'j',%s)""",
                        (RUN_A,TENANT_A,SUBJECT_A,H,H,H),
                    )

        def test_pg16_sut_cannot_read_oracle_or_judge_results(self):
            with connect_as("sut_a","synthetic-sut-a") as sut:
                with self.assertRaises(InsufficientPrivilege):
                    sut.execute("SELECT * FROM fm_oracle.oracle_expected")
                with self.assertRaises(InsufficientPrivilege):
                    sut.execute("SELECT * FROM fm_eval.assertion_result")

        def test_pg16_result_writer_is_insert_only_and_run_scoped(self):
            with connect_as("writer_a","synthetic-writer-a") as writer:
                scope = writer.execute(
                    "SELECT fm_eval.current_run_id(),fm_eval.current_tenant_ref(),fm_eval.current_subject_ref()"
                ).fetchone()
                values = (
                    scope[0],scope[1],scope[2],"seed-writer","scenario-writer","assertion-writer",
                    "expected-writer",json.dumps(["evidence-vu01"]),"PASS","LOW","INDEPENDENT_JUDGE_PASS",
                    H,H,"judge-build-test",H,
                )
                writer.execute(
                    """INSERT INTO fm_eval.assertion_result(
                         run_id,tenant_ref,subject_ref,seed_id,scenario_id,assertion_id,
                         expected_result_ref,observed_evidence_refs,verdict,severity,reason_code,
                         evidence_hash,oracle_fixture_hash,judge_build_ref,result_hash)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s,%s,%s,%s,%s)""",
                    values,
                )
                with self.assertRaises(InsufficientPrivilege):
                    writer.execute("SELECT * FROM fm_eval.assertion_result")
                with self.assertRaises(InsufficientPrivilege):
                    writer.execute("UPDATE fm_eval.assertion_result SET verdict='FAIL' WHERE scenario_id='scenario-writer'")
                with self.assertRaises(InsufficientPrivilege):
                    writer.execute(
                        """INSERT INTO fm_eval.assertion_result(
                             run_id,tenant_ref,subject_ref,seed_id,scenario_id,assertion_id,
                             expected_result_ref,observed_evidence_refs,verdict,severity,reason_code,
                             evidence_hash,oracle_fixture_hash,judge_build_ref,result_hash)
                           VALUES (%s,%s,%s,'s','cross-run','cross-run','e','[]','PASS','LOW','x',%s,%s,'j',%s)""",
                        (RUN_B,TENANT_B,SUBJECT_B,H,H,H),
                    )

        def test_pg16_independent_judge_reads_sut_and_oracle_then_appends_result(self):
            env = os.environ.copy()
            info = conninfo_to_dict(DB)
            env["JUDGE_DATABASE_URL"] = make_conninfo(**{**info,"user":self.judge_run_role,"password":self.judge_run_password})
            env["ORACLE_READER_DATABASE_URL"] = make_conninfo(**{**info,"user":self.oracle_run_role,"password":self.oracle_run_password})
            env["RESULT_WRITER_DATABASE_URL"] = make_conninfo(**{**info,"user":self.writer_run_role,"password":self.writer_run_password})
            script = ROOT / "p0d_independent_judge.py"
            completed = subprocess.run(
                [sys.executable,str(script),"--seed-id","seed-01","--scenario-id","VU01","--assertion-id","VU01-ACTIVATION"],
                env=env,capture_output=True,text=True,timeout=30,
            )
            self.assertEqual(completed.returncode,0,completed.stdout+"\n"+completed.stderr)
            with connect_as("judge_a","synthetic-judge-a") as judge:
                result = judge.execute(
                    "SELECT verdict,reason_code FROM fm_eval.assertion_result WHERE scenario_id='VU01' AND assertion_id='VU01-ACTIVATION'"
                ).fetchone()
                self.assertEqual(result,("PASS","INDEPENDENT_ORACLE_MATCH"))

        def test_pg16_independent_judge_detects_mismatch_and_records_fail(self):
            env = os.environ.copy()
            info = conninfo_to_dict(DB)
            env["JUDGE_DATABASE_URL"] = make_conninfo(**{**info,"user":"judge_a","password":"synthetic-judge-a"})
            env["RESULT_WRITER_DATABASE_URL"] = make_conninfo(**{**info,"user":"writer_a","password":"synthetic-writer-a"})
            script = ROOT / "p0d_independent_judge.py"
            completed = subprocess.run(
                [sys.executable,str(script),"--seed-id","seed-01","--scenario-id","VU01-BAD","--assertion-id","VU01-BAD-ACTIVATION"],
                env=env,capture_output=True,text=True,timeout=30,
            )
            self.assertEqual(completed.returncode,1,completed.stdout+"\n"+completed.stderr)
            with connect_as("judge_a","synthetic-judge-a") as judge:
                result = judge.execute(
                    "SELECT verdict,reason_code FROM fm_eval.assertion_result WHERE scenario_id='VU01-BAD' AND assertion_id='VU01-BAD-ACTIVATION'"
                ).fetchone()
                self.assertEqual(result,("FAIL","INDEPENDENT_ORACLE_MISMATCH"))


        def test_pg16_run_scoped_logins_are_ephemeral_and_least_privilege(self):
            for role_name,group_name in (
                (self.judge_run_role,"fm_eval_judge_ro"),
                (self.oracle_run_role,"fm_eval_oracle_reader"),
                (self.writer_run_role,"fm_eval_result_writer"),
            ):
                flags=self.admin.execute(
                    "SELECT rolcanlogin,rolsuper,rolbypassrls,rolinherit FROM pg_roles WHERE rolname=%s",
                    (role_name,),
                ).fetchone()
                self.assertEqual(flags,(True,False,False,True))
                self.assertTrue(self.admin.execute(
                    """SELECT EXISTS(
                         SELECT 1 FROM pg_auth_members m
                         JOIN pg_roles member_role ON member_role.oid=m.member
                         JOIN pg_roles granted_role ON granted_role.oid=m.roleid
                        WHERE member_role.rolname=%s AND granted_role.rolname=%s)""",
                    (role_name,group_name),
                ).fetchone()[0])
            with connect_as(self.judge_run_role,self.judge_run_password) as judge:
                self.assertGreaterEqual(judge.execute("SELECT count(*) FROM fm_eval.sut_evidence").fetchone()[0],2)
                with self.assertRaises(InsufficientPrivilege):
                    judge.execute("SELECT * FROM fm_oracle.oracle_expected")
                with self.assertRaises(InsufficientPrivilege):
                    judge.execute("SET ROLE fm_eval_owner")
            with connect_as(self.oracle_run_role,self.oracle_run_password) as oracle_reader:
                self.assertGreaterEqual(oracle_reader.execute("SELECT count(*) FROM fm_oracle.oracle_expected").fetchone()[0],2)
                with self.assertRaises(InsufficientPrivilege):
                    oracle_reader.execute("SELECT * FROM fm_eval.sut_evidence")
            with connect_as(self.writer_run_role,self.writer_run_password) as writer:
                self.assertEqual(str(writer.execute("SELECT fm_eval.current_run_id()").fetchone()[0]),RUN_A)
                with self.assertRaises(InsufficientPrivilege):
                    writer.execute("SELECT * FROM fm_eval.assertion_result")

        def test_pg16_unmapped_judge_fails_closed(self):
            with connect_as("judge_unmapped","synthetic-judge-unmapped") as judge:
                self.assertEqual(judge.execute("SELECT count(*) FROM fm_eval.sut_evidence").fetchone()[0],0)

        def test_pg16_security_definer_ignores_attacker_search_path(self):
            with connect_as("judge_a","synthetic-judge-a") as judge:
                judge.execute("SET search_path TO attacker,public")
                actual=judge.execute("SELECT fm_eval.current_run_id()").fetchone()[0]
                self.assertEqual(str(actual),RUN_A)
                rows=judge.execute("SELECT scenario_id FROM fm_eval.sut_evidence ORDER BY scenario_id").fetchall()
                self.assertEqual(rows,[("VU01",),("VU01-BAD",)])

        def test_pg16_oracle_reader_cannot_read_sut_or_write_judge_results(self):
            with connect_as("oracle_reader_a","synthetic-oracle-reader-a") as oracle_reader:
                with self.assertRaises(InsufficientPrivilege):
                    oracle_reader.execute("SELECT * FROM fm_eval.sut_evidence")
                with self.assertRaises(InsufficientPrivilege):
                    oracle_reader.execute(
                        """INSERT INTO fm_eval.assertion_result(
                             run_id,tenant_ref,subject_ref,seed_id,scenario_id,assertion_id,
                             expected_result_ref,observed_evidence_refs,verdict,severity,reason_code,
                             evidence_hash,oracle_fixture_hash,judge_build_ref,result_hash)
                           VALUES (%s,%s,%s,'s','oracle-write','oracle-write','e','[]','PASS','LOW','x',%s,%s,'j',%s)""",
                        (RUN_A,TENANT_A,SUBJECT_A,H,H,H),
                    )

        def test_pg16_result_writer_cannot_read_sut_or_oracle(self):
            with connect_as("writer_a","synthetic-writer-a") as writer:
                with self.assertRaises(InsufficientPrivilege):
                    writer.execute("SELECT * FROM fm_eval.sut_evidence")
                with self.assertRaises(InsufficientPrivilege):
                    writer.execute("SELECT * FROM fm_oracle.oracle_expected")

        def test_pg16_result_supersession_requires_prior_hash_and_result_reference(self):
            with connect_as("writer_a","synthetic-writer-a") as writer:
                with self.assertRaises(CheckViolation):
                    with writer.transaction():
                        writer.execute(
                            """INSERT INTO fm_eval.assertion_result(
                                 run_id,tenant_ref,subject_ref,seed_id,scenario_id,assertion_id,
                                 expected_result_ref,observed_evidence_refs,verdict,severity,reason_code,
                                 evidence_hash,oracle_fixture_hash,judge_build_ref,result_hash,previous_result_hash)
                               VALUES (%s,%s,%s,'s','supersede-invalid','supersede-invalid','e','[]','PASS','LOW','x',%s,%s,'j',%s,%s)""",
                            (RUN_A,TENANT_A,SUBJECT_A,H,H,H,H),
                        )

        def test_pg16_duplicate_assertion_result_is_rejected(self):
            with connect_as("writer_a","synthetic-writer-a") as writer:
                scope=writer.execute(
                    "SELECT fm_eval.current_run_id(),fm_eval.current_tenant_ref(),fm_eval.current_subject_ref()"
                ).fetchone()
                values=(scope[0],scope[1],scope[2],"seed-dup","scenario-dup","assertion-dup",
                        "expected-dup","[]","PASS","LOW","DUPLICATE_TEST",H,H,"judge-test",H)
                query="""INSERT INTO fm_eval.assertion_result(
                    run_id,tenant_ref,subject_ref,seed_id,scenario_id,assertion_id,
                    expected_result_ref,observed_evidence_refs,verdict,severity,reason_code,
                    evidence_hash,oracle_fixture_hash,judge_build_ref,result_hash)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s,%s,%s,%s,%s)"""
                writer.execute(query,values)
                with self.assertRaises(UniqueViolation):
                    with writer.transaction():
                        writer.execute(query,values)

    if __name__ == "__main__":
        unittest.main(verbosity=2)
