"""PG16 synthetic-only acceptance for AUTH03 HOLD, M16 gates and M04/DEV05 CAS."""
import os
import uuid
import unittest
from datetime import datetime, timedelta, timezone

import psycopg
from psycopg.errors import CheckViolation, RaiseException, UniqueViolation
from test_pg16_synthetic_acceptance import H, ARGS_H, connect_as, insert_receipt, insert_reconciliation

DB=os.environ["DATABASE_URL"]


class AdditionalReleaseGatePg16Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conn=psycopg.connect(DB,autocommit=True)

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()

    def test_auth03_sensitive_access_is_denied_while_baseline_cr_and_owner_are_pending(self):
        row=self.conn.execute("SELECT fm_release_gate.sensitive_access_allowed('tenant-a','subject-a','HEALTH_READ',0)").fetchone()
        self.assertEqual(row[0],False)
        gate=self.conn.execute("SELECT baseline_status,owner_approved,cr_approved,allow_sensitive FROM fm_release_gate.authz_compat_gate").fetchone()
        self.assertEqual(gate,("BLOCKED_BASELINE",False,False,False))

    def test_auth03_harness_does_not_create_legacy_consent_or_grant_tables(self):
        rows=self.conn.execute("""
          SELECT to_regclass('fm_v14.m01_consents'),to_regclass('fm_v14.m01_subject_grants')
        """).fetchone()
        self.assertEqual(rows,(None,None))

    def test_m16_unapproved_or_missing_release_waits(self):
        self.assertEqual(self.conn.execute(
          "SELECT fm_release_gate.m16_retrieve_status('tenant-a','missing-release','one-carbon')"
        ).fetchone()[0],"WAIT_RELEASE")

    def test_m16_extension_not_ready_returns_wait_extension(self):
        ref="release-"+uuid.uuid4().hex
        self.conn.execute(
          "INSERT INTO fm_release_gate.m16_release VALUES ('tenant-a',%s,'ACTIVE',true,false)",(ref,)
        )
        self.assertEqual(self.conn.execute(
          "SELECT fm_release_gate.m16_retrieve_status('tenant-a',%s,'one-carbon')",(ref,)
        ).fetchone()[0],"WAIT_EXTENSION")

    def test_m16_revoked_release_never_returns_hit(self):
        ref="release-"+uuid.uuid4().hex
        self.conn.execute(
          "INSERT INTO fm_release_gate.m16_release VALUES ('tenant-a',%s,'REVOKED',true,true)",(ref,)
        )
        self.conn.execute(
          "INSERT INTO fm_release_gate.m16_chunk VALUES ('tenant-a',%s,'chunk-1','one-carbon',true,false,'A')",(ref,)
        )
        self.assertEqual(self.conn.execute(
          "SELECT fm_release_gate.m16_retrieve_status('tenant-a',%s,'one-carbon')",(ref,)
        ).fetchone()[0],"WAIT_RELEASE")

    def test_m16_active_approved_release_returns_only_canonical_nonquarantined_hit(self):
        ref="release-"+uuid.uuid4().hex
        self.conn.execute(
          "INSERT INTO fm_release_gate.m16_release VALUES ('tenant-a',%s,'ACTIVE',true,true)",(ref,)
        )
        self.conn.execute(
          "INSERT INTO fm_release_gate.m16_chunk VALUES ('tenant-a',%s,'chunk-hit','one-carbon',true,false,'B')",(ref,)
        )
        self.assertEqual(self.conn.execute(
          "SELECT fm_release_gate.m16_retrieve_status('tenant-a',%s,'one-carbon')",(ref,)
        ).fetchone()[0],"HIT")

    def test_m16_quarantined_or_noncanonical_chunks_do_not_match(self):
        ref="release-"+uuid.uuid4().hex
        self.conn.execute(
          "INSERT INTO fm_release_gate.m16_release VALUES ('tenant-a',%s,'ACTIVE',true,true)",(ref,)
        )
        self.conn.execute(
          "INSERT INTO fm_release_gate.m16_chunk VALUES ('tenant-a',%s,'chunk-q','one-carbon',true,true,'A')",(ref,)
        )
        self.conn.execute(
          "INSERT INTO fm_release_gate.m16_chunk VALUES ('tenant-a',%s,'chunk-n','one-carbon',false,false,'A')",(ref,)
        )
        self.assertEqual(self.conn.execute(
          "SELECT fm_release_gate.m16_retrieve_status('tenant-a',%s,'one-carbon')",(ref,)
        ).fetchone()[0],"OUT_OF_KB")

    def test_m16_tenant_mismatch_does_not_retrieve_another_tenants_release(self):
        ref="release-"+uuid.uuid4().hex
        self.conn.execute(
          "INSERT INTO fm_release_gate.m16_release VALUES ('tenant-a',%s,'ACTIVE',true,true)",(ref,)
        )
        self.conn.execute(
          "INSERT INTO fm_release_gate.m16_chunk VALUES ('tenant-a',%s,'chunk-a','one-carbon',true,false,'A')",(ref,)
        )
        self.assertEqual(self.conn.execute(
          "SELECT fm_release_gate.m16_retrieve_status('tenant-b',%s,'one-carbon')",(ref,)
        ).fetchone()[0],"WAIT_RELEASE")

    def _insert_queued(self,work_id=None):
        work_id=work_id or "work-"+uuid.uuid4().hex
        self.conn.execute(
          """INSERT INTO fm_release_gate.worker_lease
             (tenant_ref,work_id,task_ref,state,state_version,fencing_token,claim_attempt)
             VALUES ('tenant-a',%s,%s,'QUEUED',1,0,0)""",
          (work_id,"task-"+uuid.uuid4().hex)
        )
        return work_id

    def test_worker_claim_uses_cas_and_increments_fencing_token(self):
        work=self._insert_queued()
        token=uuid.uuid4()
        row=self.conn.execute(
          "SELECT * FROM fm_release_gate.claim_worker_lease('tenant-a',%s,1,'worker-a',%s,60)",
          (work,token)
        ).fetchone()
        self.assertEqual(row,(2,1,1))
        state=self.conn.execute(
          "SELECT state,worker_ref,lease_token,fencing_token FROM fm_release_gate.worker_lease WHERE tenant_ref='tenant-a' AND work_id=%s",
          (work,)
        ).fetchone()
        self.assertEqual(state,("LEASED","worker-a",token,1))

    def test_expired_lease_reclaim_increments_fence_and_rejects_old_worker(self):
        work="work-expired-"+uuid.uuid4().hex
        old_token=uuid.uuid4()
        self.conn.execute(
          """INSERT INTO fm_release_gate.worker_lease
             (tenant_ref,work_id,task_ref,state,state_version,fencing_token,claim_attempt,
              worker_ref,lease_token,lease_until,heartbeat_at)
             VALUES ('tenant-a',%s,'task-expired','LEASED',4,3,3,'worker-old',%s,
                     clock_timestamp()-interval '1 second',clock_timestamp()-interval '2 seconds')""",
          (work,old_token)
        )
        new_token=uuid.uuid4()
        row=self.conn.execute(
          "SELECT * FROM fm_release_gate.claim_worker_lease('tenant-a',%s,4,'worker-new',%s,60)",
          (work,new_token)
        ).fetchone()
        self.assertEqual(row,(5,4,4))
        with self.assertRaises(RaiseException):
            self.conn.execute(
              "SELECT fm_release_gate.complete_worker_lease('tenant-a',%s,5,3,%s)",
              (work,old_token)
            )
        self.assertEqual(self.conn.execute(
          "SELECT fm_release_gate.complete_worker_lease('tenant-a',%s,5,4,%s)",
          (work,new_token)
        ).fetchone()[0],True)

    def test_worker_stale_state_version_is_rejected(self):
        work=self._insert_queued()
        with self.assertRaises(RaiseException):
            self.conn.execute(
              "SELECT * FROM fm_release_gate.claim_worker_lease('tenant-a',%s,9,'worker-a',%s,60)",
              (work,uuid.uuid4())
            )

    def test_worker_claim_is_tenant_scoped(self):
        work=self._insert_queued()
        with self.assertRaises(RaiseException):
            self.conn.execute(
              "SELECT * FROM fm_release_gate.claim_worker_lease('tenant-b',%s,1,'worker-b',%s,60)",
              (work,uuid.uuid4())
            )

    def test_checkpoint_worker_and_fencing_references_must_be_paired(self):
        ref="checkpoint-"+uuid.uuid4().hex
        with self.assertRaises(CheckViolation):
            self.conn.execute(
              """INSERT INTO fm_release_gate.task_checkpoint
                 (tenant_ref,checkpoint_ref,task_ref,snapshot_ref,snapshot_version,worker_work_id,lease_fencing_token)
                 VALUES ('tenant-a',%s,'task-a','snapshot-a','v1','work-a',NULL)""",(ref,)
            )
        self.conn.execute(
          """INSERT INTO fm_release_gate.task_checkpoint
             (tenant_ref,checkpoint_ref,task_ref,snapshot_ref,snapshot_version)
             VALUES ('tenant-a',%s,'task-a','snapshot-a','v1')""",(ref,)
        )

    def test_checkpoint_and_worker_dlq_store_references_not_raw_payload(self):
        cols={r[0] for r in self.conn.execute("""
          SELECT column_name FROM information_schema.columns
          WHERE table_schema='fm_release_gate' AND table_name IN ('task_checkpoint','worker_dead_letter')
        """).fetchall()}
        forbidden={"raw_payload","health_payload","report_text","prompt_text","chain_of_thought"}
        self.assertFalse(cols & forbidden)
        self.assertIn("snapshot_ref",cols)
        self.assertIn("payload_sha256",cols)

    def test_execution_attempt_event_is_append_only(self):
        attempt="attempt-"+uuid.uuid4().hex
        self.conn.execute(
          "INSERT INTO fm_release_gate.execution_attempt_event(tenant_ref,attempt_ref,event_seq,event_kind) VALUES ('tenant-a',%s,1,'STARTED')",
          (attempt,)
        )
        self.conn.execute(
          "INSERT INTO fm_release_gate.execution_attempt_event(tenant_ref,attempt_ref,event_seq,event_kind) VALUES ('tenant-a',%s,2,'WAITING')",
          (attempt,)
        )
        with self.assertRaises(RaiseException):
            self.conn.execute(
              "UPDATE fm_release_gate.execution_attempt_event SET event_kind='FAILED' WHERE tenant_ref='tenant-a' AND attempt_ref=%s AND event_seq=2",
              (attempt,)
            )
        with self.assertRaises(RaiseException):
            self.conn.execute(
              "DELETE FROM fm_release_gate.execution_attempt_event WHERE tenant_ref='tenant-a' AND attempt_ref=%s AND event_seq=2",
              (attempt,)
            )

    def test_execution_attempt_first_event_must_be_started_and_sequence_unique(self):
        attempt="attempt-"+uuid.uuid4().hex
        with self.assertRaises(CheckViolation):
            self.conn.execute(
              "INSERT INTO fm_release_gate.execution_attempt_event(tenant_ref,attempt_ref,event_seq,event_kind) VALUES ('tenant-a',%s,1,'WAITING')",
              (attempt,)
            )
        self.conn.execute(
          "INSERT INTO fm_release_gate.execution_attempt_event(tenant_ref,attempt_ref,event_seq,event_kind) VALUES ('tenant-a',%s,1,'STARTED')",
          (attempt,)
        )
        with self.assertRaises(UniqueViolation):
            self.conn.execute(
              "INSERT INTO fm_release_gate.execution_attempt_event(tenant_ref,attempt_ref,event_seq,event_kind) VALUES ('tenant-a',%s,1,'STARTED')",
              (attempt,)
            )


    def test_m05_provider_commit_survives_receipt_archive_failure_and_reconciles_without_reexecution(self):
        key="provider-idem-"+uuid.uuid4().hex
        invocation="inv-recovery-"+uuid.uuid4().hex
        op1=self.conn.execute(
          "SELECT fm_release_gate.mock_provider_execute(%s,%s)",(key,ARGS_H)
        ).fetchone()[0]

        # Simulate the Receipt archive rejecting an invalid success/timeout pair
        # after the independent mock provider has committed its side effect.
        with self.assertRaises(CheckViolation):
            with connect_as("sut_a","synthetic-sut-a",autocommit=False) as sut:
                with sut.transaction():
                    insert_receipt(
                      sut,invocation_id=invocation,tool_status="SUCCEEDED",
                      transport_status="TIMEOUT",protocol_status="UNKNOWN",
                      side_effect_status="CONFIRMED",external_operation_ref=op1,
                    )

        # A retry with the same provider idempotency key returns the same
        # operation reference; it does not execute a second external effect.
        op2=self.conn.execute(
          "SELECT fm_release_gate.mock_provider_execute(%s,%s)",(key,ARGS_H)
        ).fetchone()[0]
        self.assertEqual(op1,op2)
        self.assertEqual(self.conn.execute(
          "SELECT count(*) FROM fm_release_gate.external_provider_ledger WHERE idempotency_key=%s",(key,)
        ).fetchone()[0],1)

        # Recovery creates an immutable UNKNOWN Receipt for the M04-preallocated
        # invocation, then appends a separate reconciliation receipt.
        with connect_as("sut_a","synthetic-sut-a") as sut:
            original=insert_receipt(
              sut,invocation_id=invocation,transport_status="UNKNOWN",
              protocol_status="UNKNOWN",tool_status="UNKNOWN",ended_at=None,
              result_hash=None,result_ref=None,sanitization_status="NOT_RUN",
              schema_validation_status="NOT_RUN",side_effect_status="UNKNOWN",
              external_operation_ref=None,reconciliation_status="PENDING",
            )
        with connect_as("reconciler_a","synthetic-reconciler-a") as reconciler:
            insert_reconciliation(
              reconciler,original,observed_external_status="EXECUTED",
              external_operation_ref=op1,reconciliation_status="RESOLVED_EXECUTED",
            )
        self.assertEqual(self.conn.execute(
          "SELECT tool_status,side_effect_status,reconciliation_status FROM fm_eval.tool_execution_receipt WHERE receipt_ref=%s",
          (original["receipt_ref"],)
        ).fetchone(),("UNKNOWN","UNKNOWN","PENDING"))
        self.assertEqual(self.conn.execute(
          "SELECT count(*) FROM fm_release_gate.external_provider_ledger WHERE idempotency_key=%s",(key,)
        ).fetchone()[0],1)

    def test_m05_provider_idempotency_rejects_same_key_with_different_arguments(self):
        key="provider-conflict-"+uuid.uuid4().hex
        self.conn.execute(
          "SELECT fm_release_gate.mock_provider_execute(%s,%s)",(key,ARGS_H)
        )
        with self.assertRaises(RaiseException):
            self.conn.execute(
              "SELECT fm_release_gate.mock_provider_execute(%s,%s)",(key,"f"*64)
            )


if __name__=="__main__":
    unittest.main(verbosity=2)
