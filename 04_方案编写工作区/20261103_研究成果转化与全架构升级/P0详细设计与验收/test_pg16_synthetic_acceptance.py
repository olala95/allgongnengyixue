"""Real PostgreSQL 16 tests for the isolated synthetic P0-B/P0-D harness.
Requires DATABASE_URL pointing only to a disposable fm_eval database.
"""
import os, unittest, uuid, hashlib
import psycopg
from psycopg.conninfo import conninfo_to_dict
from psycopg.errors import UniqueViolation, RaiseException, InsufficientPrivilege

DB=os.environ["DATABASE_URL"]
RUN_A=str(uuid.uuid4()); RUN_B=str(uuid.uuid4())
H=hashlib.sha256(b"synthetic-fixture").hexdigest()

class Pg16Acceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conn=psycopg.connect(DB, autocommit=True)
        cls.conn.execute("INSERT INTO fm_eval.run_principal_map(db_principal,run_id) VALUES ('judge_a',%s),('judge_b',%s) ON CONFLICT DO NOTHING",(RUN_A,RUN_B))
        cls.conn.execute("INSERT INTO fm_eval.assertion_result(run_id,assertion_id,verdict,evidence_hash) VALUES (%s,'A-1','PASS',%s),(%s,'B-1','FAIL',%s)",(RUN_A,H,RUN_B,H))
    @classmethod
    def tearDownClass(cls): cls.conn.close()

    def test_idempotency_key_duplicate_is_rejected(self):
        ref="idem-"+str(uuid.uuid4())
        q="INSERT INTO fm_eval.tool_execution_receipt(receipt_ref,invocation_id,tenant_ref,scope_fingerprint,idempotency_key,tool_status,side_effect_status,reconciliation_status,payload) VALUES (%s,%s,'tenant-syn',%s,'same-key','SUCCEEDED','NOT_APPLICABLE','NOT_REQUIRED','{}')"
        self.conn.execute(q,(ref,ref,H))
        with self.assertRaises(UniqueViolation):
            with self.conn.transaction(): self.conn.execute(q,(ref+"-2",ref+"-2",H))

    def test_unknown_receipt_is_immutable_and_reconciliation_append_only(self):
        ref="unknown-"+str(uuid.uuid4())
        self.conn.execute("INSERT INTO fm_eval.tool_execution_receipt(receipt_ref,invocation_id,tenant_ref,scope_fingerprint,idempotency_key,tool_status,side_effect_status,reconciliation_status,payload) VALUES (%s,%s,'tenant-syn',%s,%s,'UNKNOWN','UNKNOWN','PENDING','{}')",(ref,ref,H,ref))
        with self.assertRaises(RaiseException):
            with self.conn.transaction(): self.conn.execute("UPDATE fm_eval.tool_execution_receipt SET tool_status='SUCCEEDED' WHERE receipt_ref=%s",(ref,))
        self.conn.execute("INSERT INTO fm_eval.tool_reconciliation_receipt(reconciliation_ref,original_receipt_ref,invocation_id,attempt_no,observed_status,reconciliation_status,evidence_hash) VALUES (%s,%s,%s,1,'EXECUTED','RESOLVED_EXECUTED',%s)",("rec-"+ref,ref,ref,H))
        with self.assertRaises(RaiseException):
            with self.conn.transaction(): self.conn.execute("DELETE FROM fm_eval.tool_reconciliation_receipt WHERE original_receipt_ref=%s",(ref,))

    def test_reconciliation_attempt_is_unique_and_status_pair_is_checked(self):
        ref="recon-"+str(uuid.uuid4())
        self.conn.execute("INSERT INTO fm_eval.tool_execution_receipt(receipt_ref,invocation_id,tenant_ref,scope_fingerprint,idempotency_key,tool_status,side_effect_status,reconciliation_status,payload) VALUES (%s,%s,'tenant-syn',%s,%s,'UNKNOWN','UNKNOWN','UNRESOLVED','{}')",(ref,ref,H,ref))
        self.conn.execute("INSERT INTO fm_eval.tool_reconciliation_receipt(reconciliation_ref,original_receipt_ref,invocation_id,attempt_no,observed_status,reconciliation_status,evidence_hash) VALUES (%s,%s,%s,1,'NOT_EXECUTED','RESOLVED_NOT_EXECUTED',%s)",("r1-"+ref,ref,ref,H))
        with self.assertRaises(UniqueViolation):
            with self.conn.transaction(): self.conn.execute("INSERT INTO fm_eval.tool_reconciliation_receipt(reconciliation_ref,original_receipt_ref,invocation_id,attempt_no,observed_status,reconciliation_status,evidence_hash) VALUES (%s,%s,%s,1,'NOT_EXECUTED','RESOLVED_NOT_EXECUTED',%s)",("r2-"+ref,ref,ref,H))
        with self.assertRaises(psycopg.errors.CheckViolation):
            with self.conn.transaction(): self.conn.execute("INSERT INTO fm_eval.tool_reconciliation_receipt(reconciliation_ref,original_receipt_ref,invocation_id,attempt_no,observed_status,reconciliation_status,evidence_hash) VALUES (%s,%s,%s,2,'EXECUTED','RESOLVED_NOT_EXECUTED',%s)",("r3-"+ref,ref,ref,H))

    def test_judge_rls_is_run_scoped_and_read_only(self):
        info=conninfo_to_dict(DB); info.update(user="judge_a",password="synthetic-judge-a")
        with psycopg.connect(**info) as judge:
            rows=judge.execute("SELECT assertion_id FROM fm_eval.assertion_result ORDER BY assertion_id").fetchall()
            self.assertEqual(rows,[("A-1",)])
            with self.assertRaises(InsufficientPrivilege):
                judge.execute("INSERT INTO fm_eval.assertion_result(run_id,assertion_id,verdict,evidence_hash) VALUES (%s,'inject','PASS',%s)",(RUN_A,H))

if __name__=="__main__": unittest.main(verbosity=2)
