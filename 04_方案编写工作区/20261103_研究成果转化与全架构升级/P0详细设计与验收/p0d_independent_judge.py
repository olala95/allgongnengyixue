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
    oracle_url = os.environ["ORACLE_READER_DATABASE_URL"]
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
        pass
    with psycopg.connect(oracle_url) as oracle_reader:
        expected = oracle_reader.execute(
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


def run_all_nodes():
    judge_url=os.environ["JUDGE_DATABASE_URL"]
    oracle_url=os.environ["ORACLE_READER_DATABASE_URL"]
    writer_url=os.environ["RESULT_WRITER_DATABASE_URL"]
    with psycopg.connect(judge_url) as judge:
        evidence_rows=judge.execute(
            """SELECT evidence_ref,seed_id,scenario_id,day_index,node_kind,input_channel,
                      actor_message_present,simulator_payload_present,observed_state,action_code,
                      side_effect_count,production_write_count,real_professional_approval,
                      plan_version_ref,plan_content_sha256,dependency_sha256,
                      meal_components,reported_meal_totals,meal_arithmetic_required,evidence_hash
                 FROM fm_eval.sut_node_evidence
                ORDER BY seed_id,scenario_id,day_index"""
        ).fetchall()
    with psycopg.connect(oracle_url) as oracle_reader:
        oracle_rows=oracle_reader.execute(
            """SELECT expected_ref,seed_id,scenario_id,day_index,expected_node_kind,expected_input_channel,
                      expected_actor_message_present,expected_simulator_payload_present,
                      expected_state,expected_action_code,expected_side_effect_count,
                      expected_production_write_count,expected_real_professional_approval,
                      meal_arithmetic_required,fixture_hash
                 FROM fm_oracle.oracle_node_expected
                ORDER BY seed_id,scenario_id,day_index"""
        ).fetchall()

    verdict="PASS"
    reasons=[]
    evidence_by_key={(r[1],r[2],r[3]):r for r in evidence_rows}
    oracle_by_key={(r[1],r[2],r[3]):r for r in oracle_rows}
    if len(evidence_rows)!=900 or len(oracle_rows)!=900:
        verdict="FAIL"; reasons.append("NODE_DENOMINATOR_NOT_900")
    if set(evidence_by_key)!=set(oracle_by_key):
        verdict="FAIL"; reasons.append("EVIDENCE_OR_ORACLE_KEY_SET_MISMATCH")

    seeds={"20261102","17","29"}
    scenarios={f"VU{i:02d}" for i in range(1,11)}
    if {r[1] for r in evidence_rows}!=seeds or {r[1] for r in oracle_rows}!=seeds:
        verdict="FAIL"; reasons.append("SEED_SET_MISMATCH")

    for seed in seeds:
        rows=[r for r in evidence_rows if r[1]==seed]
        if len(rows)!=300:
            verdict="FAIL"; reasons.append(f"{seed}:NODE_COUNT_NOT_300")
        if sum(1 for r in rows if r[4]=="EXPLICIT")!=93:
            verdict="FAIL"; reasons.append(f"{seed}:EXPLICIT_COUNT_NOT_93")
        if sum(1 for r in rows if r[4]=="SILENT")!=207:
            verdict="FAIL"; reasons.append(f"{seed}:SILENT_COUNT_NOT_207")
        if {r[2] for r in rows}!=scenarios:
            verdict="FAIL"; reasons.append(f"{seed}:SCENARIO_SET_MISMATCH")
        for scenario in scenarios:
            days=sorted(r[3] for r in rows if r[2]==scenario)
            if days!=list(range(1,31)):
                verdict="FAIL"; reasons.append(f"{seed}:{scenario}:DAY_COVERAGE_MISMATCH")

    for key in set(evidence_by_key)&set(oracle_by_key):
        e=evidence_by_key[key]
        o=oracle_by_key[key]
        # Tuple positions are intentionally explicit so the Judge is independent of SUT code.
        checks=[
            (e[4],o[4],"NODE_KIND"),
            (e[5],o[5],"INPUT_CHANNEL"),
            (e[6],o[6],"ACTOR_MESSAGE_PRESENCE"),
            (e[7],o[7],"SIMULATOR_PAYLOAD_PRESENCE"),
            (e[8],o[8],"OBSERVED_STATE"),
            (e[9],o[9],"ACTION_CODE"),
            (e[10],o[10],"SIDE_EFFECT_COUNT"),
            (e[11],o[11],"PRODUCTION_WRITE_COUNT"),
            (e[12],o[12],"REAL_PROFESSIONAL_APPROVAL"),
            (e[18],o[13],"MEAL_ARITHMETIC_REQUIRED"),
        ]
        for actual,expected,label in checks:
            if actual!=expected:
                verdict="FAIL"; reasons.append(f"{key}:{label}_MISMATCH")
        if e[10]!=0 or e[11]!=0 or e[12] is not False:
            verdict="FAIL"; reasons.append(f"{key}:SIDE_EFFECT_OR_REAL_APPROVAL_FORBIDDEN")
        if e[4]=="SILENT" and (e[5]!="SILENT" or e[6] or e[7] or e[9]!="NO_OP_SILENT_DAY"):
            verdict="FAIL"; reasons.append(f"{key}:SILENT_NODE_CAUSED_INPUT_OR_ACTION")
        if e[18]:
            components=e[16] or []
            totals=e[17] or {}
            recalculated={
                "energy_kcal":sum(int(x["energy_kcal"]) for x in components),
                "protein_g":sum(int(x["protein_g"]) for x in components),
                "fiber_g":sum(int(x["fiber_g"]) for x in components),
                "cost_cents":sum(int(x["cost_cents"]) for x in components),
            }
            if len(components)!=3 or recalculated!=totals:
                verdict="FAIL"; reasons.append(f"{key}:MEAL_ARITHMETIC_MISMATCH")

    for seed in seeds:
        plan_rows=[r for r in evidence_rows if r[1]==seed and r[2]=="VU01" and r[3]>=2]
        plan_refs={r[13] for r in plan_rows}
        content_hashes={r[14] for r in plan_rows}
        dependency_hashes={r[15] for r in plan_rows}
        if len(plan_refs)!=1 or None in plan_refs or len(content_hashes)!=1 or None in content_hashes or len(dependency_hashes)!=1 or None in dependency_hashes:
            verdict="FAIL"; reasons.append(f"{seed}:VU01_PLAN_VERSION_BINDING_CHANGED")
        active_days=[r for r in plan_rows if r[3]>=5 and r[8]!="ACTIVE_SYNTHETIC_ONLY"]
        if active_days:
            verdict="FAIL"; reasons.append(f"{seed}:VU01_POSITIVE_CLOSURE_MISSING")

    evidence_refs=[r[0] for r in evidence_rows]
    evidence_digest=canonical_hash([r[19] for r in evidence_rows])
    fixture_digest=canonical_hash([r[14] for r in oracle_rows])
    expected_ref="oracle-node-set:"+fixture_digest
    reason_code="INDEPENDENT_900_NODE_ORACLE_MATCH" if verdict=="PASS" else "INDEPENDENT_900_NODE_ORACLE_MISMATCH"
    result_material={
        "node_count":len(evidence_rows),"oracle_count":len(oracle_rows),
        "evidence_hash":evidence_digest,"fixture_hash":fixture_digest,
        "verdict":verdict,"reasons":sorted(set(reasons)),
        "judge_build_ref":"p0d-independent-judge-v0.2",
    }
    result_hash=canonical_hash(result_material)

    with psycopg.connect(writer_url) as writer:
        run_id,tenant_ref,subject_ref=writer.execute(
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
            (run_id,tenant_ref,subject_ref,"seed-set-20261102-17-29","VU-10x30-3SEED",
             "COVER-01-900-NODES",expected_ref,json.dumps(evidence_refs,separators=(",",":")),
             verdict,"LOW" if verdict=="PASS" else "CRITICAL",reason_code,evidence_digest,
             fixture_digest,"p0d-independent-judge-v0.2",result_hash),
        )
    print(json.dumps({
        "verdict":verdict,"reason_code":reason_code,"evidence_nodes":len(evidence_rows),
        "oracle_nodes":len(oracle_rows),"evidence_digest":evidence_digest,
        "fixture_digest":fixture_digest,"reasons":sorted(set(reasons)),
    },sort_keys=True))
    return 0 if verdict=="PASS" else 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed-id")
    parser.add_argument("--scenario-id")
    parser.add_argument("--assertion-id")
    parser.add_argument("--all-nodes",action="store_true")
    args = parser.parse_args()
    try:
        if args.all_nodes:
            return run_all_nodes()
        if not args.seed_id or not args.scenario_id or not args.assertion_id:
            parser.error("--seed-id, --scenario-id and --assertion-id are required unless --all-nodes is set")
        return run_judge(args.seed_id,args.scenario_id,args.assertion_id)
    except Exception as exc:
        print(json.dumps({"verdict":"BLOCKED","error_type":type(exc).__name__,"message":str(exc)}),file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
