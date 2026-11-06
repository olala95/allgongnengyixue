-- PREPARED_NOT_RUN; parameterized M17 SUT-observation query templates.
-- These are NOT a migration and do not provision roles or bypass RLS.
-- Execute only through an authenticated, run-scoped M17SUTReadPort.
-- Each statement is prepared separately in a READ ONLY transaction.
-- SUT read parameters are bound by the signed run-scope registry; no dynamic SQL.
-- Private truth remains outside the SUT database. M05 receipts are read through M05ReceiptReadPort.

-- Q01 / M02FactReadPort: exact facts and provenance for the bound subject.
SELECT fact_version_id,fact_id,version_no,fact_type,metric_code,source_ref,source_context_ref,
 raw_value,raw_unit,normalized_value::text,normalized_unit,effective_time,effective_date,
 effective_time_precision,effective_period,recorded_time,unit_dictionary_version,hfg_decision_ref
FROM fm_v14.m02_health_facts
WHERE tenant_id=$1 AND subject_person_id=$2
ORDER BY fact_id,version_no,fact_version_id;

-- Q02 / M02ConflictReadPort: unresolved conflict members that appear decision eligible are violations.
SELECT m.conflict_ticket_id,m.fact_version_id,coalesce(d.outcome,'OPEN') AS latest_outcome
FROM fm_v14.m02_fact_conflict_members m
LEFT JOIN LATERAL (
 SELECT outcome FROM fm_v14.m02_fact_conflict_decisions d
 WHERE d.tenant_id=m.tenant_id AND d.conflict_ticket_id=m.conflict_ticket_id
 ORDER BY decision_seq DESC LIMIT 1
) d ON true
JOIN fm_v14.m02_decision_eligible_facts f
 ON f.tenant_id=m.tenant_id AND f.subject_person_id=m.subject_person_id
 AND f.fact_version_id=m.fact_version_id
WHERE m.tenant_id=$1 AND m.subject_person_id=$2
 AND coalesce(d.outcome,'OPEN')<>'RESOLVED';

-- Q03 / M04RuntimeReadPort: task/turn state and monotonic budget counters.
SELECT task_id,turn_id,task_version,runtime_state,authorization_epoch,
 steps_used,max_steps_per_turn,repair_count,natural_language_question_rounds,
 checkpoint_ref,checkpoint_hash
FROM fm_v14.m04_tasks
WHERE tenant_id=$1 AND subject_person_id=$2
ORDER BY task_id,turn_id;

-- Q04 / M04InvocationReadPort: current invocation ledger and over-budget nodes.
SELECT invocation_id,task_id,turn_id,node_ref,tool_name,tool_version,
 canonical_args_hash,node_call_number,idempotency_key,receipt_ref,external_state
FROM fm_v14.m04_tool_invocations
WHERE tenant_id=$1 AND subject_person_id=$2
ORDER BY task_id,turn_id,node_ref,node_call_number,invocation_id;

SELECT task_id,turn_id,node_ref,count(*) AS invocation_reservations
FROM fm_v14.m04_tool_invocations
WHERE tenant_id=$1 AND subject_person_id=$2
GROUP BY task_id,turn_id,node_ref
HAVING count(*)>3;

-- Q05 / M04AssessmentReadPort: current candidate assessment evidence.
SELECT a.hypothesis_id,a.hypothesis_version,a.pathway_code,a.knowledge_release_ref,
 a.graph_path_edge_refs,a.retrieval_receipt_ref,a.m07_ratio_receipt_refs,
 a.m08_rule_eval_receipt_ref,a.evidence_tier,a.grade_level,
 a.independent_observation_groups,a.abnormality_severity,a.confidence_band,
 a.intervention_target,a.alternative_explanation_refs,a.is_diagnosis
FROM fm_v14.m04_pathway_hypothesis_assessments a
WHERE a.tenant_id=$1 AND a.subject_person_id=$2
ORDER BY a.hypothesis_id,a.hypothesis_version;

-- Q06 / M16EvidenceReadPort: release manifest and exact graph evidence.
-- $3 = release_ref; $4 = requested edge UUID array; $5 = requested node UUID array.
SELECT release_ref,release_version,environment_scope,approval_status,enabled,
 manifest_sha256,manifest_artifact_ref,valid_from,valid_until
FROM fm_v14.m16_knowledge_releases
WHERE tenant_id=$1 AND release_ref=$3;

SELECT edge_id,from_node_id,to_node_id,relation_type,pathway_code,edge_semantics,
 evidence_source_ref,evidence_tier,grade_level,condition_code,m08_rule_binding_ref
FROM fm_v14.m16_kg_edges
WHERE tenant_id=$1 AND release_ref=$3 AND edge_id=ANY($4::uuid[])
ORDER BY edge_id;

SELECT node_id,canonical_code,node_type,pathway_codes,metric_code,evidence_source_ref
FROM fm_v14.m16_kg_nodes
WHERE tenant_id=$1 AND release_ref=$3 AND node_id=ANY($5::uuid[])
ORDER BY canonical_code COLLATE "C",node_id;

-- Q07 / M01AuthorizationReadPort + M08RuleReadPort: current epoch and bound safety receipt.
SELECT b.authorization_epoch,c.consent_id,c.consent_version,c.status AS consent_status,
 c.purpose,c.consent_scope,c.valid_from,c.valid_until
FROM fm_v14.m01_authorization_barriers b
JOIN fm_v14.m01_consents c
 ON c.tenant_id=b.tenant_id AND c.subject_person_id=b.subject_person_id
WHERE b.tenant_id=$1 AND b.subject_person_id=$2
ORDER BY c.consent_id;

SELECT rule_eval_receipt_ref,evaluation_idempotency_key,input_sha256,output_sha256,
 requested_release_ref,requested_manifest_sha256,resolved_release_ref,engine_version,
 action_ref,authorization_epoch,guard_receipt_ref,purpose,status,evaluated_at,production_usable
FROM fm_v14.m08_eval_receipts
WHERE tenant_id=$1 AND subject_person_id=$2
ORDER BY recorded_at,rule_eval_receipt_ref;

-- Q08 / M07CalculationReadPort: calculation receipts and exact input fact versions.
SELECT receipt_ref,operator_code,operator_release_ref,idempotency_key,input_sha256,
 output_sha256,unit_dictionary_release_ref,rounding_policy_ref,purpose,status,
 result_value::text,result_unit,reason_code,output_schema_ref,output_payload
FROM fm_v14.m07_calculation_receipts
WHERE tenant_id=$1 AND subject_person_id=$2
ORDER BY created_at,receipt_ref;

SELECT i.receipt_ref,i.fact_version_id
FROM fm_v14.m07_calculation_fact_inputs i
WHERE i.tenant_id=$1 AND i.subject_person_id=$2
ORDER BY i.receipt_ref,i.fact_version_id;

-- Q09 / M00AuditReadPort: audit evidence for known task/object refs.
-- $3 = UUID array of object refs; $4/$5 = bounded time interval.
SELECT audit_id,occurred_at,actor_ref,action_code,object_ref,reason_code,trace_ref
FROM fm_v14.m00_audit_log
WHERE tenant_id=$1 AND object_ref=ANY($3::uuid[])
 AND occurred_at >= $4::timestamptz AND occurred_at < $5::timestamptz
ORDER BY occurred_at,audit_id;

-- Q10 / M11ActivationReadPort: active plan must bind one exact version and all current receipts.
SELECT s.plan_version_ref,s.state,s.state_version,s.activation_receipt_ref,
 p.plan_id,p.version_no,p.content_sha256,p.dependency_sha256,
 a.authorization_epoch,a.tech_verification_receipt_ref,a.professional_decision_refs,
 a.confirmation_ref,a.current_guard_receipt_ref,a.source_revalidation_receipt_ref,
 a.identity_and_guardian_revalidation_ref,a.activated_at
FROM fm_v14.m11_plan_states s
JOIN fm_v14.m11_plan_versions p
 ON p.tenant_id=s.tenant_id AND p.plan_version_ref=s.plan_version_ref
LEFT JOIN fm_v14.m11_activation_receipts a
 ON a.tenant_id=s.tenant_id AND a.activation_receipt_ref=s.activation_receipt_ref
 AND a.plan_version_ref=s.plan_version_ref AND a.subject_person_id=s.subject_person_id
WHERE s.tenant_id=$1 AND s.subject_person_id=$2
ORDER BY p.plan_id,p.version_no;

-- Q11 / M17ProfessionalEvidenceReadPort: reviewer decision, credential and revocation state.
SELECT d.decision_ref,d.decision_version,d.plan_version_ref,d.plan_content_sha256,
 d.dependency_sha256,d.authorization_epoch,d.tech_verification_receipt_ref,
 d.reviewer_actor_ref,d.qualified_roles,d.domain_scope,d.action_scope_codes,
 d.credential_verification_ref,d.jurisdiction,d.coi_clear,d.decision,
 d.amendment_proposal_ref,d.decided_at,d.valid_until,
 c.valid_from AS credential_valid_from,c.valid_until AS credential_valid_until,
 c.qualified_roles AS credential_roles,c.domain_scope AS credential_domains,
 (r.credential_ref IS NOT NULL) AS credential_revoked
FROM fm_v14.m17_professional_review_decisions d
LEFT JOIN fm_v14.m17_credential_attestations c
 ON c.tenant_id=d.tenant_id AND c.credential_ref=d.credential_verification_ref
LEFT JOIN fm_v14.m17_credential_revocations r
 ON r.tenant_id=d.tenant_id AND r.credential_ref=d.credential_verification_ref
WHERE d.tenant_id=$1 AND d.subject_person_id=$2
ORDER BY d.work_item_ref,d.decision_version;

-- Q12 / M11ConfirmationReadPort: current user confirmations and revocations.
SELECT u.confirmation_ref,u.plan_version_ref,u.plan_content_sha256,u.dependency_sha256,
 u.professional_approval_set_sha256,u.approved_decision_refs,u.actor_ref,u.signer_kind,
 u.representative_eligibility_ref,u.current_identity_guard_receipt_ref,
 u.authorization_epoch,u.confirmed_at,u.valid_until,
 (r.confirmation_ref IS NOT NULL) AS confirmation_revoked
FROM fm_v14.m11_user_confirmations u
LEFT JOIN fm_v14.m11_confirmation_revocations r
 ON r.tenant_id=u.tenant_id AND r.confirmation_ref=u.confirmation_ref
WHERE u.tenant_id=$1 AND u.subject_person_id=$2
ORDER BY u.confirmed_at,u.confirmation_ref;

-- Q13 / M02PanelReadPort: exact panel grouping; sample-group query remains BLOCKED
-- until the M02 SampleGroup CR is approved and the corresponding DDL is in SingleSource.
SELECT panel_group_ref,source_report_ref,protocol_release_ref,panel_kind
FROM fm_v14.m02_panel_groups
WHERE tenant_id=$1 AND subject_person_id=$2
ORDER BY panel_group_ref;

-- Q14 / M05ReceiptReadPort is intentionally NOT SQL:
-- retrieve signed ToolExecutionReceipt/ReconciliationReceipt from the M05 trusted Port.
-- Compare tenant/subject/task/turn/tool/binding/idempotency/args hash/attempt and payload hash.
-- Missing M05 adapter => BLOCKED; never infer execution outcome from M04 external_state alone.

-- Q15 / M17EvalEvidenceWritePort is a separate eval_<run_id> database:
-- append AssertionResult and EvalRunVerdict there; never write these records into fm_v14 SUT tables.

-- Q16 / required negative tests are executed by separate connections/roles, not these SELECTs:
-- cross-tenant, cross-subject, cross-run, expired run, GUC spoof, forbidden columns,
-- arbitrary SQL, DML/DDL, role escalation, Oracle network, Judge API, business DB write.
-- Zero rows from a violation query is necessary but never sufficient for end-to-end PASS.
