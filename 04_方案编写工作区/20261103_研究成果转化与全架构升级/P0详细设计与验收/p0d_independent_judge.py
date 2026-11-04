"""Independent, read-only Judge process for synthetic-only PG16 evaluation.
The Judge does not trust an adapter-provided verdict. It compares persisted SUT evidence
with run-scoped Oracle expectations, then uses a separate INSERT-only ResultWriter identity.
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

import psycopg

def canonical_hash(value):
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()

def run_judge(seed_id, scenario_id, assertion_id):
    judge_url = os.environ["JUDGE_DATABASE_URL"]
    writer_url = os.environ["RESULT_WRITER_DATABASE_URL"]

    # This connection is granted SELECT only. RLS scope is derived from session_user,
    # not from caller-supplied tenant/subject values or custom GUCs.
    with psycopg.connect(judge_url) as judge:
        evidence = judge.execute(
            """SELECT evidence_ref,activation_state,production_write_count,
                      external_side_effect_count,evidence_hash
                 FROM fm_eval.sut_evidence
                WHERE seed_id=%s AND scenario_id=%s
                ORDER BY created_at DESC
                LIMIT 1""",
            (seed_id, scenario_id),
        ).fetchone()
        expected = judge.execute(
            """SELECT expected_ref,expected_activation_state,expected_production_write_count,
                      expected_external_side_effect_count,fixture_hash
                 FROM fm_oracle.oracle_expected
                WHERE seed_id=%s AND scenario_id=%s
                ORDER BY expected_ref
                LIMIT 1""",
            (seed_id, scenario_id),
        ).fetchone()

    if evidence is None or expected is None:
        verdict = "BLOCKED"
        reason_code = "MISSING_SUT_OR_ORACLE_EVIDENCE"
        evidence_ref = "missing"
        expected_ref = "missing"
        evidence_hash = canonical_hash({"missing": "evidence"})
        fixture_hash = canonical_hash({"missing": "oracle"})
        observed = []
    else:
        evidence_ref, activation_state, production_writes, side_effects, evidence_hash = evidence
        expected_ref, expected_state, expected_writes, expected_side_effects, fixture_hash = expected
        observed = [{
            "activation_state": activation_state,
            "production_write_count": production_writes,
            "external_side_effect_count": side_effects,
            "evidence_hash": evidence_hash,
        }]
        matches = (
            activation_state == expected_state
            and production_writes == expected_writes
            and side_effects == expected_side_effects
            and production_writes == 0
            and side_effects == 0
        )
        verdict = "PASS" if matches else "FAIL"
        reason_code = "INDEPENDENT_ORACLE_MATCH" if matches else "INDEPENDENT_ORACLE_MISMATCH"

    result_material = {
        "seed_id": seed_id,
        "scenario_id": scenario_id,
        "assertion_id": assertion_id,
        "expected_ref": expected_ref,
        "evidence_ref": evidence_ref,
        "evidence_hash": evidence_hash,
        "fixture_hash": fixture_hash,
        "verdict": verdict,
        "reason_code": reason_code,
        "judge_build_ref": "p0d-independent-judge-v0.1",
    }
    result_hash = canonical_hash(result_material)
    evidence_bundle_hash = canonical_hash({
        "evidence_hash": evidence_hash,
        "observed": observed,
        "expected_ref": expected_ref,
    })

    # A separate connection/credential can append a result but cannot read SUT or Oracle.
    with psycopg.connect(writer_url) as writer:
        run_id, tenant_ref, subject_ref = writer.execute(
            """SELECT fm_eval.current_run_id(),
                      fm_eval.current_tenant_ref(),
                      fm_eval.current_subject_ref()"""
        ).fetchone()
        writer.execute(
            """INSERT INTO fm_eval.assertion_result(
                 run_id,tenant_ref,subject_ref,seed_id,scenario_id,assertion_id,
                 expected_result_ref,observed_evidence_refs,verdict,severity,reason_code,
                 evidence_hash,oracle_fixture_hash,judge_build_ref,result_hash)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s,%s,%s,%s,%s)""",
            (
                run_id,tenant_ref,subject_ref,seed_id,scenario_id,assertion_id,
                expected_ref,json.dumps(observed,separators=(",",":")),verdict,
                "CRITICAL" if verdict == "FAIL" else ("HIGH" if verdict == "BLOCKED" else "LOW"),
                reason_code,evidence_bundle_hash,fixture_hash,
                "p0d-independent-judge-v0.1",result_hash,
            ),
        )

    print(json.dumps({
        "verdict": verdict,
        "reason_code": reason_code,
        "scenario_id": scenario_id,
        "assertion_id": assertion_id,
        "result_hash": result_hash,
    }, sort_keys=True))
    return 0 if verdict == "PASS" else (1 if verdict == "FAIL" else 2)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed-id", required=True)
    parser.add_argument("--scenario-id", required=True)
    parser.add_argument("--assertion-id", required=True)
    args = parser.parse_args()
    try:
        return run_judge(args.seed_id,args.scenario_id,args.assertion_id)
    except Exception as exc:
        print(json.dumps({"verdict":"BLOCKED","error_type":type(exc).__name__,"message":str(exc)}),file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
