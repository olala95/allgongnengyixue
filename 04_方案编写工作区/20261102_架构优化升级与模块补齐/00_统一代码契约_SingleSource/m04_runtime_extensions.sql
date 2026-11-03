-- M04 runtime persistence extension candidate, M04-CR-06.
-- Synthetic disposable database ONLY. This is not a migration and must not be run
-- until M04-CR-06 is approved and the synthetic PG16 gate is explicitly released.
BEGIN;
DO $$
BEGIN
 IF current_database() !~ '^fm_v14_synthetic_[a-z0-9_]+$'
    OR current_setting('fm_v14.synthetic_ddl',true) IS DISTINCT FROM 'on'
    OR current_setting('fm_v14.m04_cr06_approved',true) IS DISTINCT FROM 'true' THEN
   RAISE EXCEPTION 'M04 runtime extension blocked: require new synthetic DB, synthetic_ddl=on and approved M04-CR-06 acknowledgement';
 END IF;
 IF to_regclass('fm_v14.m04_tasks') IS NULL
    OR to_regclass('fm_v14.m04_tool_invocations') IS NULL
    OR to_regprocedure('fm_v14.append_only()') IS NULL
    OR to_regprocedure('fm_v14.has_scope(uuid,uuid,text)') IS NULL THEN
   RAISE EXCEPTION 'M04 base contracts are missing; run only after the approved base candidate';
 END IF;
END $$;

CREATE TABLE fm_v14.m04_task_plan_versions (
 tenant_id uuid NOT NULL,
 subject_person_id uuid NOT NULL,
 task_id uuid NOT NULL,
 task_plan_version_ref uuid NOT NULL,
 version_no bigint NOT NULL CHECK(version_no>0),
 parent_task_plan_version_ref uuid,
 goal_contract_snapshot jsonb NOT NULL CHECK(jsonb_typeof(goal_contract_snapshot)='object'),
 plan_graph_snapshot jsonb NOT NULL CHECK(jsonb_typeof(plan_graph_snapshot)='object'),
 content_sha256 text NOT NULL CHECK(content_sha256~'^[0-9a-f]{64}$'),
 dependency_sha256 text NOT NULL CHECK(dependency_sha256~'^[0-9a-f]{64}$'),
 rule_release_ref text NOT NULL,
 knowledge_release_refs text[] NOT NULL CHECK(cardinality(knowledge_release_refs)>0),
 created_by_actor_ref text NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,task_plan_version_ref),
 UNIQUE(tenant_id,task_id,version_no),
 UNIQUE(tenant_id,task_plan_version_ref,task_id,subject_person_id),
 FOREIGN KEY(tenant_id,task_id,subject_person_id)
   REFERENCES fm_v14.m04_tasks(tenant_id,task_id,subject_person_id),
 FOREIGN KEY(tenant_id,parent_task_plan_version_ref,task_id,subject_person_id)
   REFERENCES fm_v14.m04_task_plan_versions(tenant_id,task_plan_version_ref,task_id,subject_person_id),
 CHECK(parent_task_plan_version_ref IS NULL OR parent_task_plan_version_ref<>task_plan_version_ref),
 CHECK(jsonb_typeof(plan_graph_snapshot->'nodes')='array'),
 CHECK(jsonb_typeof(plan_graph_snapshot->'edges')='array')
);
CREATE TRIGGER m04_task_plan_versions_immutable
 BEFORE UPDATE OR DELETE ON fm_v14.m04_task_plan_versions
 FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();

CREATE TABLE fm_v14.m04_action_decisions (
 tenant_id uuid NOT NULL,
 subject_person_id uuid NOT NULL,
 task_id uuid NOT NULL,
 task_plan_version_ref uuid NOT NULL,
 decision_ref uuid NOT NULL,
 node_ref text NOT NULL,
 decision_seq bigint NOT NULL CHECK(decision_seq>0),
 decision_code text NOT NULL CHECK(decision_code IN ('EXECUTE','WAIT_USER','WAIT_RULE','WAIT_EXTERNAL','HANDOFF','DEGRADE','STOP')),
 decision_origin text NOT NULL CHECK(decision_origin IN ('DETERMINISTIC_GUARD','PLANNER_PROPOSAL','VERIFIER_REPAIR')),
 reason_code text NOT NULL,
 input_sha256 text NOT NULL CHECK(input_sha256~'^[0-9a-f]{64}$'),
 authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0),
 rule_release_ref text NOT NULL,
 knowledge_release_refs text[] NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,decision_ref),
 UNIQUE(tenant_id,task_id,task_plan_version_ref,node_ref,decision_seq),
 UNIQUE(tenant_id,decision_ref,task_plan_version_ref,task_id,subject_person_id),
 FOREIGN KEY(tenant_id,task_plan_version_ref,task_id,subject_person_id)
   REFERENCES fm_v14.m04_task_plan_versions(tenant_id,task_plan_version_ref,task_id,subject_person_id)
);
CREATE TRIGGER m04_action_decisions_immutable
 BEFORE UPDATE OR DELETE ON fm_v14.m04_action_decisions
 FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();

CREATE TABLE fm_v14.m04_execution_attempts (
 tenant_id uuid NOT NULL,
 subject_person_id uuid NOT NULL,
 task_id uuid NOT NULL,
 task_plan_version_ref uuid NOT NULL,
 decision_ref uuid NOT NULL,
 attempt_ref uuid NOT NULL,
 node_ref text NOT NULL,
 attempt_no integer NOT NULL CHECK(attempt_no BETWEEN 1 AND 3),
 attempt_state text NOT NULL CHECK(attempt_state IN ('STARTED','SUCCEEDED','FAILED','UNKNOWN','CANCELLED','WAITING')),
 idempotency_key text NOT NULL,
 tool_invocation_ref text,
 external_receipt_ref text,
 error_code text,
 started_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 completed_at timestamptz,
 PRIMARY KEY(tenant_id,attempt_ref),
 UNIQUE(tenant_id,task_id,task_plan_version_ref,node_ref,attempt_no),
 UNIQUE(tenant_id,attempt_ref,task_plan_version_ref,task_id,subject_person_id),
 FOREIGN KEY(tenant_id,decision_ref,task_plan_version_ref,task_id,subject_person_id)
   REFERENCES fm_v14.m04_action_decisions(tenant_id,decision_ref,task_plan_version_ref,task_id,subject_person_id),
 CHECK((attempt_state IN ('STARTED','WAITING') AND completed_at IS NULL)
    OR (attempt_state IN ('SUCCEEDED','FAILED','UNKNOWN','CANCELLED') AND completed_at IS NOT NULL))
);
CREATE TRIGGER m04_execution_attempts_immutable
 BEFORE UPDATE OR DELETE ON fm_v14.m04_execution_attempts
 FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();

CREATE TABLE fm_v14.m04_task_checkpoints (
 tenant_id uuid NOT NULL,
 subject_person_id uuid NOT NULL,
 task_id uuid NOT NULL,
 checkpoint_ref uuid NOT NULL,
 checkpoint_version bigint NOT NULL CHECK(checkpoint_version>0),
 expected_previous_checkpoint_version bigint NOT NULL DEFAULT 0 CHECK(expected_previous_checkpoint_version>=0),
 task_version bigint NOT NULL CHECK(task_version>0),
 task_plan_version_ref uuid NOT NULL,
 checkpoint_kind text NOT NULL CHECK(checkpoint_kind IN ('SAFE_BOUNDARY','WAIT','HANDOFF','SAFETY_PAUSE')),
 current_node_ref text,
 next_action_ref text,
 snapshot_refs jsonb NOT NULL DEFAULT '[]'::jsonb CHECK(jsonb_typeof(snapshot_refs)='array'),
 authorization_epoch bigint NOT NULL CHECK(authorization_epoch>0),
 consent_version bigint,
 policy_release_ref text,
 rule_release_ref text NOT NULL,
 knowledge_release_refs text[] NOT NULL,
 tool_registry_version text NOT NULL,
 budget_snapshot jsonb NOT NULL CHECK(jsonb_typeof(budget_snapshot)='object'),
 wait_ref text,
 handoff_ref text,
 last_action_ref text,
 last_receipt_ref text,
 worker_lease_ref uuid,
 lease_fencing_token bigint NOT NULL CHECK(lease_fencing_token>0),
 content_sha256 text NOT NULL CHECK(content_sha256~'^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,checkpoint_ref),
 UNIQUE(tenant_id,task_id,checkpoint_version),
 UNIQUE(tenant_id,checkpoint_ref,task_id,subject_person_id),
 FOREIGN KEY(tenant_id,task_id,subject_person_id)
   REFERENCES fm_v14.m04_tasks(tenant_id,task_id,subject_person_id),
 FOREIGN KEY(tenant_id,task_plan_version_ref,task_id,subject_person_id)
   REFERENCES fm_v14.m04_task_plan_versions(tenant_id,task_plan_version_ref,task_id,subject_person_id),
 CHECK(checkpoint_version=expected_previous_checkpoint_version+1),
 CHECK(checkpoint_kind<>'WAIT' OR wait_ref IS NOT NULL),
 CHECK(checkpoint_kind<>'HANDOFF' OR handoff_ref IS NOT NULL)
);
CREATE TRIGGER m04_task_checkpoints_immutable
 BEFORE UPDATE OR DELETE ON fm_v14.m04_task_checkpoints
 FOR EACH ROW EXECUTE FUNCTION fm_v14.append_only();

DO $$ DECLARE t text; BEGIN
 FOREACH t IN ARRAY ARRAY['m04_task_plan_versions','m04_action_decisions','m04_execution_attempts','m04_task_checkpoints'] LOOP
  EXECUTE format('ALTER TABLE fm_v14.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE fm_v14.%I FORCE ROW LEVEL SECURITY',t);
  EXECUTE format('CREATE POLICY runtime_read ON fm_v14.%I FOR SELECT USING(fm_v14.has_scope(tenant_id,subject_person_id,''HEALTH_READ''))',t);
  EXECUTE format('CREATE POLICY runtime_insert ON fm_v14.%I FOR INSERT TO fm_v14_m04 WITH CHECK(fm_v14.has_scope(tenant_id,subject_person_id,''TASK_RUN''))',t);
  EXECUTE format('REVOKE ALL ON fm_v14.%I FROM PUBLIC',t);
 END LOOP;
END $$;
GRANT SELECT,INSERT ON fm_v14.m04_task_plan_versions,fm_v14.m04_action_decisions,
 fm_v14.m04_execution_attempts,fm_v14.m04_task_checkpoints TO fm_v14_m04;
COMMENT ON TABLE fm_v14.m04_task_plan_versions IS 'M04 internal execution plan versions; distinct from M11 HealthPlanVersion; GoalContract and immutable DAG snapshots are versioned here.';
COMMENT ON TABLE fm_v14.m04_action_decisions IS 'M04 append-only PEV action decisions; not M05 external receipts.';
COMMENT ON TABLE fm_v14.m04_execution_attempts IS 'M04 append-only node execution attempts; distinct from tool invocation idempotency ledger.';
COMMENT ON TABLE fm_v14.m04_task_checkpoints IS 'M04-owned minimal reference/version checkpoint; no raw health values, reports, tokens, prompts or chain-of-thought.';
COMMIT;
