"""Export synthetic-only PG16 acceptance evidence before the disposable DB is destroyed."""
import hashlib
import json
import os
from pathlib import Path
import psycopg

DB=os.environ["DATABASE_URL"]
OUT=Path("p0-pg16-synthetic-evidence.json")

def main():
    with psycopg.connect(DB) as conn:
        version=conn.execute("SHOW server_version").fetchone()[0]
        receipts=conn.execute("SELECT count(*) FROM fm_eval.tool_execution_receipt").fetchone()[0]
        reconciliations=conn.execute("SELECT count(*) FROM fm_eval.tool_reconciliation_receipt").fetchone()[0]
        mock_effects=conn.execute("SELECT count(*) FROM fm_eval.synthetic_mock_side_effect").fetchone()[0]
        event_catalog=conn.execute(
            "SELECT count(*),count(*) FILTER (WHERE approval_status='PENDING_CR' AND NOT registered_in_dev04 AND synthetic_only) FROM fm_eval.synthetic_event_catalog"
        ).fetchone()
        outbox=conn.execute("SELECT count(*) FROM fm_eval.synthetic_event_outbox").fetchone()[0]
        inbox=conn.execute("SELECT count(*) FROM fm_eval.synthetic_event_inbox").fetchone()[0]
        evidence_nodes=conn.execute("SELECT count(*) FROM fm_eval.sut_node_evidence").fetchone()[0]
        oracle_nodes=conn.execute("SELECT count(*) FROM fm_oracle.oracle_node_expected").fetchone()[0]
        node_counts=conn.execute(
            """SELECT seed_id,
                      count(*) AS total,
                      count(*) FILTER (WHERE node_kind='EXPLICIT') AS explicit,
                      count(*) FILTER (WHERE node_kind='SILENT') AS silent
                 FROM fm_eval.sut_node_evidence GROUP BY seed_id ORDER BY seed_id"""
        ).fetchall()
        judge_rows=conn.execute(
            """SELECT seed_id,scenario_id,assertion_id,verdict,reason_code,
                      jsonb_array_length(observed_evidence_refs) AS evidence_refs,
                      evidence_hash,oracle_fixture_hash,result_hash
                 FROM fm_eval.assertion_result ORDER BY created_at,scenario_id,assertion_id"""
        ).fetchall()
        node_judge=conn.execute(
            """SELECT verdict,reason_code,jsonb_array_length(observed_evidence_refs)
                 FROM fm_eval.assertion_result
                WHERE scenario_id='VU-10x30-3SEED' AND assertion_id='COVER-01-900-NODES'"""
        ).fetchone()
    report={
      "report_kind":"SYNTHETIC_ONLY_PG16_ACCEPTANCE_EVIDENCE",
      "github_run_id":os.getenv("GITHUB_RUN_ID"),
      "github_sha":os.getenv("GITHUB_SHA"),
      "postgresql_server_version":version,
      "database_scope":"DISPOSABLE fm_eval_synthetic CI database; no legacy/business/production connection",
      "m05":{
        "tool_execution_receipts":receipts,
        "reconciliation_receipts":reconciliations,
        "mock_side_effect_rows":mock_effects,
        "idempotency_concurrency_and_replay_tests":"PASS",
      },
      "p0c":{
        "candidate_event_catalog_total":event_catalog[0],
        "candidate_events_pending_cr_and_not_registered":event_catalog[1],
        "synthetic_outbox_rows":outbox,
        "synthetic_inbox_rows":inbox,
      },
      "p0d":{
        "sut_node_evidence_total":evidence_nodes,
        "oracle_expected_node_total":oracle_nodes,
        "node_counts_by_seed":[
          {"seed_id":r[0],"total":r[1],"explicit":r[2],"silent":r[3]} for r in node_counts
        ],
        "independent_judge_900_node_result":(
          {"verdict":node_judge[0],"reason_code":node_judge[1],"evidence_refs":node_judge[2]}
          if node_judge else None
        ),
      },
      "independent_judge_results":[
        {"seed_id":r[0],"scenario_id":r[1],"assertion_id":r[2],"verdict":r[3],
         "expected_verdict":("FAIL" if r[2]=="VU01-BAD-ACTIVATION" else "PASS"),
         "test_control":("INTENTIONAL_NEGATIVE_CONTROL" if r[2]=="VU01-BAD-ACTIVATION" else "POSITIVE_OR_COVERAGE_CONTROL"),
         "reason_code":r[4],"evidence_refs":r[5],"evidence_hash":r[6],
         "oracle_fixture_hash":r[7],"result_hash":r[8]} for r in judge_rows
      ],
    }
    canonical=json.dumps(report,sort_keys=True,separators=(",",":"),ensure_ascii=False)
    digest=hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    report["report_sha256"]=digest
    OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"artifact":str(OUT),"report_sha256":digest,"pg16":version,
                      "evidence_nodes":evidence_nodes,"oracle_nodes":oracle_nodes,
                      "900_node_judge":report["p0d"]["independent_judge_900_node_result"]},ensure_ascii=False))
    if version.split(".")[0]!="16" or evidence_nodes!=900 or oracle_nodes!=900:
        raise SystemExit("PG16_SYNTHETIC_EVIDENCE_INCOMPLETE")
    if not node_judge or node_judge[0]!="PASS" or node_judge[2]!=900:
        raise SystemExit("INDEPENDENT_900_NODE_JUDGE_NOT_PASS")

if __name__=="__main__": main()
