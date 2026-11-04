import json
import re
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
SS=ROOT/"04_方案编写工作区/20261102_架构优化升级与模块补齐/00_统一代码契约_SingleSource"
P0=ROOT/"04_方案编写工作区/20261103_研究成果转化与全架构升级/P0详细设计与验收"


def read(path):
    return path.read_text(encoding="utf-8")


def strip_sql_comments(source):
    return "\n".join(line.split("--",1)[0] for line in source.splitlines())


class ReleaseGateStaticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m04_sql=read(SS/"m04_runtime_extensions.sql")
        cls.worker_sql=read(SS/"m00_dev05_worker_extensions.sql")
        cls.m16_sql=read(SS/"m16_retrieval_extensions.sql")
        cls.m16_legacy=read(SS/"retrieval_extensions.sql")
        cls.consent_sql=read(P0/"p0a_legacy_consent_readonly_baseline.sql")
        cls.consent=json.loads(read(SS/"consent_compatibility_decision.json"))
        cls.m04=json.loads(read(SS/"m04_cr06_decision.json"))
        cls.worker=json.loads(read(SS/"m00_dev05_worker_decision.json"))
        cls.m16=json.loads(read(SS/"m16_retrieval_owner_decision.json"))
        cls.legacy=json.loads(read(SS/"m16_legacy_object_lifecycle_decision.json"))
        cls.events=json.loads(read(P0/"p0c_event_owner_consumer_signoff_register.json"))

    def test_m04_worker_plpgsql_dollar_quotes_are_balanced(self):
        for name,source in (("M04",self.m04_sql),("DEV05",self.worker_sql)):
            with self.subTest(sql=name):
                self.assertNotIn("AS $\n",source)
                self.assertNotRegex(source,r"END\s+\$;")
                self.assertEqual(len(re.findall(r"\$\$",source))%2,0)

    def test_m04_candidate_sql_remains_behind_explicit_approval_gate(self):
        for required in ("fm_v14.synthetic_ddl","fm_v14.m04_cr06_approved","fm_v14.m04_tasks","fm_v14.m04_tool_invocations"):
            self.assertIn(required,self.m04_sql)
        self.assertIn("PROPOSED_NOT_APPROVED",self.m04["status"])
        self.assertFalse(self.m04["production_enabled"])
        self.assertEqual(self.m04["owner_signatures"],[])

    def test_dev05_candidate_sql_requires_all_platform_and_owner_gates(self):
        for required in ("fm_v14.synthetic_ddl","fm_v14.dev03_pg16_verified","fm_v14.dev04_pg16_verified","fm_v14.m00_dec03_approved","fm_v14.m00_dec04_approved","fm_v14.m04_cr06_approved","fm_v14.m05_receipt_contract_approved"):
            self.assertIn(required,self.worker_sql)
        self.assertEqual(self.worker["status"],"PROPOSED_NOT_APPROVED")
        self.assertFalse(self.worker["production_enabled"])
        self.assertEqual(self.worker["owner_signatures"],[])

    def test_m04_and_dev05_do_not_create_duplicate_authoritative_task_objects(self):
        m04_code=strip_sql_comments(self.m04_sql).lower()
        worker_code=strip_sql_comments(self.worker_sql).lower()
        for forbidden in ("m00_task_checkpoints","m00_execution_attempts","m00_agent_tasks"):
            self.assertNotIn(forbidden,m04_code)
            self.assertNotIn(forbidden,worker_code)
        self.assertIn("fm_v14.m04_execution_attempts",self.m04_sql)
        self.assertIn("fm_v14.m00_worker_leases",self.worker_sql)
        self.assertIn("checkpoint_ref",self.worker_sql)

    def test_m16_canonical_sql_is_guarded_and_does_not_install_extensions(self):
        self.assertFalse(self.m16["execution_allowed"])
        self.assertEqual(self.m16["status"],"PROPOSED_NOT_APPROVED")
        self.assertIn("fm_v14.synthetic_ddl",self.m16_sql)
        self.assertIn("fm_v14.m16_vector_version",self.m16_sql)
        self.assertIn("fm_v14.m16_pg_search_version",self.m16_sql)
        self.assertIn("PDB_JIEBA_T2S_DEFAULT_SEARCH",self.m16_sql)
        self.assertNotRegex(self.m16_sql,r"(?im)^\s*CREATE\s+EXTENSION\b")

    def test_m16_legacy_entry_is_a_hard_stop(self):
        self.assertIn("LEGACY_DISABLED",self.m16_legacy)
        self.assertIn("RAISE EXCEPTION",self.m16_legacy)
        self.assertNotRegex(self.m16_legacy,r"(?im)^\s*CREATE\s+(TABLE|INDEX|EXTENSION)\b")
        self.assertEqual(self.m16["legacy_disposition"],"RETAIN_DISABLED_NO_EXECUTION")

    def test_m16_legacy_object_lifecycle_is_not_auto_decided(self):
        self.assertEqual(self.legacy["status"],"PROPOSED_NOT_APPROVED")
        self.assertEqual(self.legacy["owner_signatures"],[])
        for obj in self.legacy["legacy_objects"]:
            self.assertEqual(obj["relationship_status"],"OWNER_DECISION")
            self.assertEqual(obj["approval_status"],"PENDING_OWNER")

    def test_consent_baseline_script_is_read_only_and_metadata_only(self):
        sql=strip_sql_comments(self.consent_sql).upper()
        self.assertIn("SET DEFAULT_TRANSACTION_READ_ONLY = ON",sql)
        self.assertIn("BEGIN READ ONLY",sql)
        self.assertNotRegex(sql,r"\b(INSERT|UPDATE|DELETE|CREATE|ALTER|DROP|GRANT|REVOKE|TRUNCATE|DO|CALL)\b")
        self.assertIn("INFORMATION_SCHEMA.COLUMNS",sql)
        self.assertIn("PG_CONSTRAINT",sql)
        self.assertIn("PG_POLICIES",sql)

    def test_consent_remains_deny_all_until_legacy_baseline_and_approval(self):
        self.assertEqual(self.consent["status"],"BLOCKED_BASELINE")
        self.assertFalse(self.consent["executable_create_allowed"])
        self.assertEqual(self.consent["security_behavior_until_approval"],"DENY_ALL_SENSITIVE_HEALTH_ACCESS")
        self.assertIsNone(self.consent["compatibility_cr"]["cr_number"])
        self.assertEqual(self.consent["owner_signatures"],[])

    def test_consent_harness_does_not_create_legacy_consent_or_grant_tables(self):
        harness=read(P0/"p0_release_gate_synthetic_harness.sql")
        self.assertNotRegex(harness,r"(?im)^\s*CREATE\s+TABLE\s+fm_v14\.m01_(consents|subject_grants)\b")
        self.assertIn("BLOCKED_BASELINE",harness)
        self.assertIn("sensitive_access_allowed",harness)

    def test_p0c_has_15_event_signoff_rows_but_no_fabricated_approval(self):
        self.assertEqual(self.events["event_count"],15)
        self.assertEqual(len(self.events["events"]),15)
        self.assertEqual(self.events["global_approval"]["owner_signatures"],[])
        self.assertEqual(self.events["global_approval"]["cr_approvals"],[])
        self.assertFalse(self.events["global_approval"]["production_registration_allowed"])
        self.assertEqual(self.events["consumer_discovery"]["dev04_catalog_scan"]["domain_events_registered"],0)
        self.assertEqual(self.events["consumer_discovery"]["source_spec_scan"]["exact_p0c_event_name_mentions_found"],0)
        self.assertEqual(self.events["consumer_discovery"]["full_repository_port_handler_scan"]["status"],"NOT_RUN")
        for event in self.events["events"]:
            with self.subTest(event=event["event_type"]):
                self.assertEqual(event["source_owner_signoff"]["status"],"PENDING")
                self.assertEqual(event["m00_dev04_signoff"]["status"],"PENDING")
                self.assertEqual(event["registration_status"],"NOT_REGISTERED")
                self.assertTrue(all(x["discovery_status"]=="UNVERIFIED_CANDIDATE" for x in event["candidate_consumer_domains"]))

    def test_p0b_contract_decision_is_proposal_not_approval(self):
        doc=read(P0/"21_P0-B_M05Receipt正式合同决议提案与Owner签核表_V1.0.md")
        self.assertIn("TECHNICAL_DECISIONS_PROPOSED",doc)
        self.assertIn("OWNER_SIGNATURES_PENDING",doc)
        self.assertIn("CR_NOT_APPROVED",doc)
        self.assertIn("Receipt Archive",doc)
        self.assertIn("SHA-256当数字签名",doc)

    def test_p1f_mock_runtime_does_not_change_official_manifest_execution_states(self):
        manifest=json.loads(read(ROOT/"04_方案编写工作区/20261103_研究成果转化与全架构升级/P1F详细设计与验收/02_P1-F_合成场景注册候选_V0.1.json"))
        self.assertTrue(all(x["execution_status"]=="NOT_RUN" for x in manifest["scenarios"]))
        self.assertFalse(manifest["execution_summary"]["m17_official_registry_modified"])


    def test_release_readiness_gate_cannot_be_marked_ready_while_owner_and_legacy_gates_are_open(self):
        gate=json.loads(read(P0/"release_readiness_gate.json"))
        self.assertEqual(gate["overall_status"],"NOT_READY_TO_MERGE")
        self.assertFalse(gate["production_release_allowed"])
        self.assertFalse(gate["workstreams"][1].get("owner_signatures",[]))
        self.assertFalse(gate["workstreams"][2]["formal_cr_approved"])
        self.assertFalse(gate["workstreams"][3]["production_registered"])
        self.assertEqual(gate["safety_boundary"]["legacy_database_access"],"NOT_CONNECTED")
        self.assertEqual(gate["safety_boundary"]["m16_candidate_ddl"],"NOT_EXECUTED")
        self.assertEqual(gate["safety_boundary"]["m04_dev05_candidate_ddl"],"NOT_EXECUTED")

    def test_dev04_catalog_contains_only_test_event_and_no_p0c_domain_registration(self):
        catalog=read(ROOT/"03_模块方案/M00_工程底座/DEV04_可靠事件/M00-DEV04_可靠事件系统_Codex正式开发包_V1.0/03_CONTRACTS/event-catalog.candidate.yaml")
        subscriptions=read(ROOT/"03_模块方案/M00_工程底座/DEV04_可靠事件/M00-DEV04_可靠事件系统_Codex正式开发包_V1.0/03_CONTRACTS/subscription-registry.example.yaml")
        self.assertIn('event_type: "m00.test.echo"',catalog)
        self.assertNotRegex(catalog,r'(?m)^\s+- event_type: "(?!m00\.test\.echo)')
        self.assertIn("Domain events",catalog)
        self.assertIn('consumer_name: "m00.test.audit-consumer"',subscriptions)
        self.assertIn("Production subscriptions",subscriptions)

    def test_p0b_machine_signoff_register_has_12_pending_decisions_and_no_fake_approval(self):
        register=json.loads(read(P0/"p0b_m05_receipt_owner_signoff_register.json"))
        self.assertEqual(register["decision_count"],12)
        self.assertFalse(register["formal_cr_approved"])
        self.assertFalse(register["production_contract_enabled"])
        self.assertTrue(all(x["approval_status"]=="PENDING" and x["owner_account"] is None and x["cr_number"] is None for x in register["decisions"]))
        self.assertTrue(all(x["status"]=="PENDING" and x["account"] is None for x in register["global_signoffs"]))

    def test_p1f_pg16_reference_pass_does_not_change_official_m17_scenario_status(self):
        evidence=json.loads(read(P0/"p1f_pg16_reference_evidence.json"))
        self.assertEqual(evidence["status"],"REFERENCE_PASS_NOT_OFFICIAL_M17_ACCEPTANCE")
        self.assertEqual(evidence["tests_passed"],6)
        self.assertFalse(evidence["official_m17_registry_modified"])
        self.assertFalse(evidence["official_scenario_status_changed"])
        self.assertEqual(len(evidence["scenario_crosswalk"]),3)
        manifest=json.loads(read(ROOT/"04_方案编写工作区/20261103_研究成果转化与全架构升级/P1F详细设计与验收/02_P1-F_合成场景注册候选_V0.1.json"))
        for sid in ("P1F-PHR-013","P1F-PHR-014","P1F-PHR-015"):
            row=next(x for x in manifest["scenarios"] if x["scenario_id"]==sid)
            self.assertEqual(row["execution_status"],"NOT_RUN")

    def test_p0a_owner_cr_register_keeps_all_real_signatures_pending(self):
        register=json.loads(read(P0/"p0a_owner_cr_signoff_register.json"))
        self.assertEqual(register["status"],"BLOCKED_OWNER_CR")
        self.assertEqual(len(register["blockers"]),14)
        self.assertEqual(register["owner_signatures"],[])
        self.assertEqual(register["formal_cr_approvals"],[])
        self.assertTrue(all(x["status"]=="PENDING" and x["decision"] is None and x["cr_number"] is None for x in register["blockers"]))
        self.assertEqual(register["runtime_evidence"]["pg16"]["status"],"PASS_EXTERNAL_RUN")
        self.assertEqual(register["runtime_evidence"]["legacy_database"]["status"],"NOT_RUN")

    def test_p1f_combined_reference_coverage_covers_24_without_official_m17_pass(self):
        report=json.loads(read(P0/"p1f_combined_reference_coverage.json"))
        self.assertEqual(report["reference_coverage_count"],24)
        self.assertEqual(len(report["l1_mock_scenarios"]),21)
        self.assertEqual(len(report["l2_pg16_reference_scenarios"]),3)
        self.assertEqual(report["official_m17_registered_count"],0)
        self.assertEqual(report["official_scenario_pass_count"],0)
        self.assertFalse(report["real_owner_ports_integrated"])
        self.assertFalse(report["auth03_auth04_formal_cr_approved"])
        ids=[x["scenario_id"] for x in report["l1_mock_scenarios"]+report["l2_pg16_reference_scenarios"]]
        self.assertEqual(len(set(ids)),24)

    def test_m16_real_extension_matrix_has_20_cases_and_does_not_claim_execution(self):
        matrix=read(ROOT/"04_方案编写工作区/20261103_研究成果转化与全架构升级/14_M16真实检索扩展PG16验收矩阵_V1.0.md")
        ids=re.findall(r"(?m)^\| (M16-PG-\d{3}) \|",matrix)
        self.assertEqual(len(ids),20)
        self.assertEqual(len(set(ids)),20)
        for required in ("pgvector","ParadeDB","Tokenizer","Embedding","HNSW","Hybrid Fusion","Tenant RLS","Recall/Precision","P95","迁移/回滚","NOT_RUN"):
            self.assertIn(required,matrix)
        self.assertIn("EXTENSION_PROFILE_UNPINNED",matrix)
        self.assertIn("execution_allowed=false",matrix)

    def test_medical_safety_review_package_requires_qualified_human_signoff(self):
        review=read(ROOT/"04_方案编写工作区/20261103_研究成果转化与全架构升级/13_功能医学医学安全与循证专业审查包_V1.0.md")
        for required in ("临床医学负责人","临床营养负责人","临床药学/药师","循证医学/医学信息专家","红旗症状","高风险人群","药物-营养素","反证","NOT_APPROVED"):
            self.assertIn(required,review)
        self.assertIn("不能代替",review)
        self.assertIn("CRITICAL/HIGH",review)

    def test_release_gate_keeps_professional_review_and_real_m16_execution_blocked(self):
        gate=json.loads(read(P0/"release_readiness_gate.json"))
        medical=gate["medical_safety_review"]
        self.assertEqual(medical["status"],"NOT_APPROVED")
        self.assertTrue(medical["ai_pre_review_is_not_professional_signoff"])
        w9=next(x for x in gate["workstreams"] if x["id"]=="W9_MEDICAL_SAFETY_PROFESSIONAL_REVIEW")
        self.assertEqual(w9["tracking_issue"],5)
        self.assertEqual(w9["signed_reviews"],0)
        self.assertFalse(w9["medical_review_approved"])
        w6=next(x for x in gate["workstreams"] if x["id"]=="W6_M16_CONSENT_M04_DEV05")
        self.assertEqual(w6["m16_real_extension_acceptance"]["executed"],0)
        self.assertFalse(w6["m16_real_extension_acceptance"]["candidate_ddl_executed"])
        self.assertEqual(w6["m16_real_extension_acceptance"]["real_retrieval_acceptance"],"NOT_RUN")

    def test_p1f_m17_registration_proposal_has_24_scenarios_and_preserves_official_registry(self):
        proposal=json.loads(read(ROOT/"04_方案编写工作区/20261103_研究成果转化与全架构升级/P1F详细设计与验收/03_P1-F_M17正式评测注册提案与23条断言交叉映射_V1.0.json"))
        candidate=json.loads(read(ROOT/"04_方案编写工作区/20261103_研究成果转化与全架构升级/P1F详细设计与验收/02_P1-F_合成场景注册候选_V0.1.json"))
        official=json.loads(read(ROOT/"04_方案编写工作区/20261102_架构优化升级与模块补齐/m17_eval_交付支持/eval_design_registry.json"))
        self.assertEqual(proposal["status"],"CANDIDATE_NOT_REGISTERED_M17_OWNER_REVIEW_REQUIRED")
        self.assertEqual(len(proposal["scenario_registration_candidates"]),24)
        self.assertEqual(len(proposal["proposed_assertions"]),23)
        self.assertEqual(proposal["assertion_coverage_summary"]["direct"],5)
        self.assertEqual(proposal["assertion_coverage_summary"]["partial"],16)
        self.assertEqual(proposal["assertion_coverage_summary"]["gap"],2)
        self.assertEqual(proposal["non_negotiable"]["official_m17_registration_count"],0)
        self.assertFalse(proposal["non_negotiable"]["official_registry_modified"])
        self.assertTrue(all(x["registration_status"]=="CANDIDATE_NOT_REGISTERED" and x["execution_status"]=="NOT_RUN" for x in proposal["scenario_registration_candidates"]))
        self.assertTrue(all(x["real_user_required"] is False and x["dataset_provenance"]=="SYNTHETIC_ONLY" and x["oracle_visible_to_sut"] is False for x in proposal["scenario_registration_candidates"]))
        self.assertEqual(proposal["target_pack"],"Pack 9")
        self.assertEqual(proposal["design_decisions"]["existing_vu_policy"].split(";")[0],"沿用现有VU01-VU10作为长周期用户")
        self.assertEqual(official["status"],"S1_NOT_APPROVED")
        self.assertEqual(len(official["cases"]),10)
        self.assertFalse(any(x["assertion_id"].startswith("P1F-") for x in official["assertions"]))
        self.assertEqual(len(candidate["scenarios"]),24)

    def test_p1f_m17_registration_release_gate_remains_owner_blocked(self):
        gate=json.loads(read(P0/"release_readiness_gate.json"))
        w10=next(x for x in gate["workstreams"] if x["id"]=="W10_P1F_M17_OFFICIAL_REGISTRATION")
        self.assertEqual(w10["tracking_issue"],6)
        self.assertEqual(w10["candidate_scenarios"],24)
        self.assertEqual(w10["proposed_assertions"],23)
        self.assertEqual(w10["official_registered_scenarios"],0)
        self.assertEqual(w10["official_passed_scenarios"],0)
        self.assertFalse(w10["m17_owner_approved"])
        self.assertFalse(w10["formal_cr_approved"])
        self.assertFalse(w10["official_registry_modified"])
        self.assertEqual(gate["external_hard_gates"]["p1f_official_m17_registration"],"0_OF_24")
        self.assertEqual(gate["overall_status"],"NOT_READY_TO_MERGE")
        self.assertFalse(gate["production_release_allowed"])

if __name__=="__main__":
    unittest.main(verbosity=2)
