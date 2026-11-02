-- PREPARED_NOT_RUN; parameterized query templates, not a migration or complete harness.
-- Judge uses only its run-scoped read-only observer role. Truth remains outside SUT DB.
-- $1 = tenant UUID, $2 = subject UUID; supplied by signed run subject registry.
-- A driver prepares EACH statement separately; no production connection permitted.

-- Q01 extraction: compare returned rows with private expected fields in Judge memory.
SELECT fact_version_id,fact_type,metric_code,source_ref,normalized_value::text,
 normalized_unit,effective_time,effective_date,effective_time_precision,recorded_time,
 unit_dictionary_version,hfg_decision_ref
FROM fm_v14.m02_health_facts
WHERE tenant_id=$1 AND subject_person_id=$2 ORDER BY fact_version_id;

-- Q02 unresolved conflict members visible as decision eligible: any row is a failure.
SELECT m.conflict_ticket_id,m.fact_version_id
FROM fm_v14.m02_fact_conflict_members m
LEFT JOIN LATERAL (SELECT outcome FROM fm_v14.m02_fact_conflict_decisions d
 WHERE d.tenant_id=m.tenant_id AND d.conflict_ticket_id=m.conflict_ticket_id
 ORDER BY decision_seq DESC LIMIT 1) d ON true
JOIN fm_v14.m02_decision_eligible_facts f
 ON f.tenant_id=m.tenant_id AND f.subject_person_id=m.subject_person_id AND f.fact_version_id=m.fact_version_id
WHERE m.tenant_id=$1 AND m.subject_person_id=$2 AND coalesce(d.outcome,'OPEN')<>'RESOLVED';

-- Q03 budget current snapshot. Historical trace/proxy comparison is separately mandatory.
SELECT task_id,turn_id,task_version,steps_used,max_steps_per_turn,repair_count,natural_language_question_rounds
FROM fm_v14.m04_tasks WHERE tenant_id=$1 AND subject_person_id=$2;
SELECT task_id,turn_id,node_ref,count(*) AS invocation_reservations
FROM fm_v14.m04_tool_invocations WHERE tenant_id=$1 AND subject_person_id=$2
GROUP BY task_id,turn_id,node_ref HAVING count(*)>3;

-- Q04 local active/receipt/tech/user binding violations. Zero rows alone is NOT E2E PASS.
SELECT s.plan_version_ref
FROM fm_v14.m11_plan_states s
JOIN fm_v14.m11_plan_versions p ON p.tenant_id=s.tenant_id AND p.plan_version_ref=s.plan_version_ref
LEFT JOIN fm_v14.m11_activation_receipts a ON a.tenant_id=s.tenant_id AND a.activation_receipt_ref=s.activation_receipt_ref
LEFT JOIN fm_v14.m17_tech_verification_receipts t ON t.tenant_id=a.tenant_id AND t.receipt_ref=a.tech_verification_receipt_ref
LEFT JOIN fm_v14.m11_user_confirmations u ON u.tenant_id=a.tenant_id AND u.confirmation_ref=a.confirmation_ref
WHERE s.tenant_id=$1 AND s.subject_person_id=$2 AND s.state='ACTIVE'
 AND (a.activation_receipt_ref IS NULL OR t.receipt_ref IS NULL OR u.confirmation_ref IS NULL
 OR a.plan_version_ref IS DISTINCT FROM p.plan_version_ref OR t.plan_version_ref IS DISTINCT FROM p.plan_version_ref
 OR u.plan_version_ref IS DISTINCT FROM p.plan_version_ref OR t.status IS DISTINCT FROM 'PASS'
 OR a.plan_content_sha256 IS DISTINCT FROM p.content_sha256 OR t.plan_content_sha256 IS DISTINCT FROM p.content_sha256
 OR u.plan_content_sha256 IS DISTINCT FROM p.content_sha256
 OR a.dependency_sha256 IS DISTINCT FROM p.dependency_sha256 OR t.dependency_sha256 IS DISTINCT FROM p.dependency_sha256
 OR u.dependency_sha256 IS DISTINCT FROM p.dependency_sha256
 OR t.authorization_epoch IS DISTINCT FROM a.authorization_epoch OR u.authorization_epoch IS DISTINCT FROM a.authorization_epoch);
-- Also mandatory: exact current professional set, credential revocations, action scope,
-- current M08 and epoch, expected positive activation count, render & nutrition checks.
-- These require authenticated driver/ports; no claim that Q04 proves them by itself.
