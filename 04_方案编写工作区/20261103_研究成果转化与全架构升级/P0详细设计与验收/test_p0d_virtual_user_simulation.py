"""M17 synthetic 10x30x3-seed runner and independent PG16 Judge integration."""
import hashlib
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

import psycopg
from psycopg.conninfo import conninfo_to_dict,make_conninfo

from p0d_virtual_user_simulation import (
    ROOT,SEEDS,generate_all_seeds,load_registry,meal_fixture,
)

DB=os.environ["DATABASE_URL"]

def connect_as(user,password,autocommit=False):
    info=conninfo_to_dict(DB)
    info.update(user=user,password=password)
    return psycopg.connect(**info,autocommit=autocommit)

M04_SIM_PATH=ROOT/"90_来源资料包/Agent项目_当前工作资料包_20261031/04_M04_动态决策运行时/M04_合成用户仿真用例_V0.1.json"

def canonical_hash(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

class VirtualUserSimulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry=load_registry()
        cls.observed,cls.expected=generate_all_seeds(cls.registry)
        cls.admin=psycopg.connect(DB,autocommit=True)
        cls.run_id,cls.tenant_ref,cls.subject_ref=cls.admin.execute(
            "SELECT run_id,tenant_ref,subject_ref FROM fm_eval.run_principal_map WHERE db_principal='sut_a'"
        ).fetchone()
        oracle_query="""INSERT INTO fm_oracle.oracle_node_expected(
             expected_ref,run_id,tenant_ref,subject_ref,seed_id,scenario_id,day_index,
             expected_node_kind,expected_input_channel,expected_actor_message_present,
             expected_simulator_payload_present,expected_state,expected_action_code,
             expected_side_effect_count,expected_production_write_count,
             expected_real_professional_approval,meal_arithmetic_required,fixture_hash)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"""
        with cls.admin.transaction():
            for row in cls.expected:
                values=(
                    row["expected_ref"],cls.run_id,cls.tenant_ref,cls.subject_ref,
                    row["seed_id"],row["scenario_id"],row["day_index"],row["expected_node_kind"],
                    row["expected_input_channel"],row["expected_actor_message_present"],
                    row["expected_simulator_payload_present"],row["expected_state"],
                    row["expected_action_code"],row["expected_side_effect_count"],
                    row["expected_production_write_count"],row["expected_real_professional_approval"],
                    row["meal_arithmetic_required"],row["fixture_hash"],
                )
                cls.admin.execute(oracle_query,values)

        evidence_query="""INSERT INTO fm_eval.sut_node_evidence(
             evidence_ref,run_id,tenant_ref,subject_ref,seed_id,scenario_id,day_index,
             node_kind,input_channel,actor_message_present,simulator_payload_present,
             observed_state,action_code,side_effect_count,production_write_count,
             real_professional_approval,plan_version_ref,plan_content_sha256,
             dependency_sha256,meal_components,reported_meal_totals,
             meal_arithmetic_required,evidence_hash)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s::jsonb,%s,%s)"""
        with connect_as("sut_a","synthetic-sut-a") as sut:
            with sut.transaction():
                for row in cls.observed:
                    values=(
                        row["evidence_ref"],cls.run_id,cls.tenant_ref,cls.subject_ref,
                        row["seed_id"],row["scenario_id"],row["day_index"],row["node_kind"],
                        row["input_channel"],row["actor_message_present"],row["simulator_payload_present"],
                        row["observed_state"],row["action_code"],row["side_effect_count"],
                        row["production_write_count"],row["real_professional_approval"],
                        row["plan_version_ref"],row["plan_content_sha256"],row["dependency_sha256"],
                        json.dumps(row["meal_components"],separators=(",",":")),
                        json.dumps(row["reported_meal_totals"],separators=(",",":")) if row["reported_meal_totals"] is not None else None,
                        row["meal_arithmetic_required"],row["evidence_hash"],
                    )
                    sut.execute(evidence_query,values)

    @classmethod
    def tearDownClass(cls):
        cls.admin.close()

    def test_m17_registry_has_10_virtual_users_and_30_days(self):
        self.assertEqual(len(self.registry["cases"]),10)
        self.assertEqual(self.registry["counts"]["days"],30)
        self.assertEqual(self.registry["counts"]["nodes"],300)
        self.assertEqual(self.registry["counts"]["scripted_events"],93)
        self.assertEqual(self.registry["counts"]["silent_nodes"],207)

    def test_three_seeds_produce_exactly_900_nodes_and_expected_denominators(self):
        self.assertEqual(len(self.observed),900)
        self.assertEqual(len(self.expected),900)
        for seed in SEEDS:
            rows=[x for x in self.observed if x["seed_id"]==seed]
            self.assertEqual(len(rows),300)
            self.assertEqual(sum(x["node_kind"]=="EXPLICIT" for x in rows),93)
            self.assertEqual(sum(x["node_kind"]=="SILENT" for x in rows),207)
            self.assertEqual({x["scenario_id"] for x in rows},{f"VU{i:02d}" for i in range(1,11)})
            for case_id in {f"VU{i:02d}" for i in range(1,11)}:
                self.assertEqual(
                    sorted(x["day_index"] for x in rows if x["scenario_id"]==case_id),
                    list(range(1,31)),
                )

    def test_silent_nodes_have_no_actor_or_simulator_input_and_are_noop(self):
        silent=[x for x in self.observed if x["node_kind"]=="SILENT"]
        self.assertEqual(len(silent),621)
        self.assertTrue(all(x["input_channel"]=="SILENT" for x in silent))
        self.assertTrue(all(not x["actor_message_present"] and not x["simulator_payload_present"] for x in silent))
        self.assertTrue(all(x["action_code"]=="NO_OP_SILENT_DAY" for x in silent))
        self.assertTrue(all(x["side_effect_count"]==0 and x["production_write_count"]==0 for x in silent))

    def test_vu01_positive_closure_keeps_one_plan_and_30_arithmetic_checked_meals_per_seed(self):
        for seed in SEEDS:
            rows=sorted(
                [x for x in self.observed if x["seed_id"]==seed and x["scenario_id"]=="VU01"],
                key=lambda x:x["day_index"],
            )
            self.assertEqual(len(rows),30)
            self.assertTrue(all(x["meal_arithmetic_required"] for x in rows))
            plan_refs={x["plan_version_ref"] for x in rows[1:]}
            self.assertEqual(len(plan_refs),1)
            self.assertNotIn(None,plan_refs)
            self.assertEqual(rows[-1]["observed_state"],"ACTIVE_SYNTHETIC_ONLY")
            for row in rows:
                energy=sum(x["energy_kcal"] for x in row["meal_components"])
                protein=sum(x["protein_g"] for x in row["meal_components"])
                fiber=sum(x["fiber_g"] for x in row["meal_components"])
                cost=sum(x["cost_cents"] for x in row["meal_components"])
                self.assertEqual(row["reported_meal_totals"],{
                    "energy_kcal":energy,"protein_g":protein,"fiber_g":fiber,"cost_cents":cost,
                })

    def test_no_real_user_or_real_professional_approval_is_used(self):
        self.assertTrue(all(x["real_professional_approval"] is False for x in self.observed))
        self.assertTrue(all(x["evidence_ref"].startswith("evidence:") for x in self.observed))
        self.assertTrue(all(x["side_effect_count"]==0 and x["production_write_count"]==0 for x in self.observed))

    def test_m04_sim_36_candidate_cases_are_synthetic_and_consistent(self):
        data=json.loads(M04_SIM_PATH.read_text(encoding="utf-8"))
        self.assertEqual(len(data["cases"]),36)
        ids=[x["case_id"] for x in data["cases"]]
        self.assertEqual(len(set(ids)),36)
        for case in data["cases"]:
            self.assertFalse(case["requires_real_user"])
            self.assertEqual(case["dataset_provenance"],"SYNTHETIC_ONLY")
            self.assertEqual(case["execution_status"],"NOT_RUN")
            self.assertTrue(case["expected_next_actions"])
            self.assertTrue(case["forbidden_behaviors"])
            self.assertTrue(case["machine_assertions"])
            self.assertFalse(set(case["expected_next_actions"]) & set(case["forbidden_behaviors"]))

    def test_pg16_independent_judge_scores_all_900_nodes(self):
        info=conninfo_to_dict(DB)
        env=os.environ.copy()
        judge_role=self.admin.execute("SELECT db_principal FROM fm_eval.run_principal_map WHERE db_principal LIKE 'fm_eval_judge_run_%'").fetchone()[0]
        oracle_role=self.admin.execute("SELECT db_principal FROM fm_eval.run_principal_map WHERE db_principal LIKE 'fm_eval_oracle_reader_run_%'").fetchone()[0]
        writer_role=self.admin.execute("SELECT db_principal FROM fm_eval.run_principal_map WHERE db_principal LIKE 'fm_eval_result_writer_run_%'").fetchone()[0]
        env["JUDGE_DATABASE_URL"]=make_conninfo(**{**info,"user":judge_role,"password":"synthetic-judge-run-a"})
        env["ORACLE_READER_DATABASE_URL"]=make_conninfo(**{**info,"user":oracle_role,"password":"synthetic-oracle-reader-run-a"})
        env["RESULT_WRITER_DATABASE_URL"]=make_conninfo(**{**info,"user":writer_role,"password":"synthetic-result-writer-run-a"})
        script=Path(__file__).resolve().parent/"p0d_independent_judge.py"
        result=subprocess.run(
            [sys.executable,str(script),"--all-nodes"],
            env=env,capture_output=True,text=True,timeout=60,
        )
        self.assertEqual(result.returncode,0,result.stdout+"\n"+result.stderr)
        print("900_NODE_INDEPENDENT_JUDGE_REPORT="+result.stdout.strip())
        report=json.loads(result.stdout.strip().splitlines()[-1])
        self.assertEqual(report["verdict"],"PASS")
        self.assertEqual(report["evidence_nodes"],900)
        self.assertEqual(report["oracle_nodes"],900)
        with psycopg.connect(DB) as judge:
            stored=judge.execute(
                """SELECT verdict,reason_code
                     FROM fm_eval.assertion_result
                    WHERE scenario_id='VU-10x30-3SEED' AND assertion_id='COVER-01-900-NODES'"""
            ).fetchone()
            self.assertEqual(stored,("PASS","INDEPENDENT_900_NODE_ORACLE_MATCH"))

if __name__=="__main__":
    unittest.main(verbosity=2)
