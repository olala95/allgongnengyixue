# P1 Runtime Implementation Candidate

Status: **IMPLEMENTED_CANDIDATE / NOT_OWNER_APPROVED / NOT_PRODUCTION_ENABLED**

This package is the first executable implementation slice for P1-B and the M03/M07 interface boundary needed by P1-E. It is deliberately separate from the reference evaluators and from production deployment.

## What is implemented

### M04 dependency manager

- Builds a deterministic dependency index from the immutable PlanGraphSnapshot JSONB.
- Detects direct dependencies by exact kind, logical key and version_ref.
- Invalidates only directly dependent nodes and their downstream descendants.
- Keeps unrelated facts and plans untouched.
- Routes fact conflict-open to WAIT_FACT_CONFLICT; conflict resolution to REASSESS_REQUIRED.
- Routes revoked M08 rules to WAIT_RULE, revoked M16 releases to RETRIEVAL_REQUIRED, and changed M07 operator releases to RECALCULATION_REQUIRED.
- Treats authorization revocation as a subject-wide no-read/no-egress/no-persist event.
- Appends a new immutable TaskPlanVersion; it never updates an old version.

No second dependency table is created. This follows the M04-CR-06 candidate ownership decision: PlanNode and DependencyEdge live inside the immutable M04 PlanGraphSnapshot. The index is derived at runtime.

### M03 ReadPort adapter

- Validates M03PersonProfileProjection and M03TrendSummary against the existing SingleSource contracts.
- Requires current per-request authorization and binds responses to subject, purpose, epoch and M02 read receipt.
- Is read-only and does not write M02 facts or M03 projections.
- Does not cache PHI.

### M07 CalculationPort adapter

- Validates M07CalculationRequest and M07CalculationReceipt against SingleSource.
- Requires exact subject, purpose, operator release, input hash and fact-version binding.
- Preserves WAIT_INPUT / WAIT_RULE / NOT_APPLICABLE / FAIL without a numeric result.
- Does not write M02 facts or grant action authorization.

### PostgreSQL M04 repository adapter

- Uses the existing m04_tasks and m04_task_plan_versions contracts.
- Uses task-row locking, parent-version compare-and-swap and append-only inserts.
- Does not add tables, migrations or a parallel task/plan authority.
- Has a closed-by-default gate. M04-CR-06 and AUTH03 approvals are required before any database read/write; the candidate has_scope implementation remains DENY.

## What is deliberately not enabled

The current repository does not contain approved M03 Profile/Trend Port IDs, approved M07 CalculationPort ID, or the exact Owner-approved request/response binding registry. Therefore owner_port_bindings.candidate.json has null Port IDs and all bindings disabled. The adapters reject calls until the module Owners provide exact Port IDs, contract references, release refs and approval.

The M03 projection schema currently identifies M03-FIELD-MAP-1.0-CANDIDATE; this package cannot claim a production M03 release. The M07/M03 adapters are tested with synthetic transport fixtures only.

The PostgreSQL adapter is code-complete as a gated adapter, but no database test is claimed. The current M04-CR-06 and AUTH03 approvals are absent, and no candidate DDL is executed by this package. No production database is accessed.

## Execution

Run from the SingleSource directory:

    python -m pip install -r requirements-candidate.txt
    python -m compileall -q runtime_candidate
    python -m unittest discover -s runtime_candidate/tests -v

The GitHub Actions workflow runs the same candidate-only checks. Passing them means the deterministic service and contract adapters pass their synthetic tests. It does not mean M03/M07 Owner Port integration, PG16 persistence, P1-B official M17 acceptance, P1-E completion, or production authorization is complete.

## Remaining real integration gates

1. M04 Owner signs M04-CR-06 and confirms the dependency-change event envelope and graph snapshot contract.
2. M01 Owner resolves AUTH03/AUTH04 and supplies a live current-authorization Guard Port.
3. M03 Owner registers the exact profile/trend ReadPort IDs and request contracts.
4. M07 Owner registers the exact CalculationPort ID, supported operator releases and request/receipt contracts.
5. M00/M04 complete the approved PG16 schema/transaction/rollback tests before enabling the Postgres adapter.
6. M17 registers the official P1-B/P1-E scenarios and independent Judge assertions.

Until these gates close, all runtime database writes and Owner Port calls remain disabled.

## Latest execution evidence — 2026-11-04

- P1 runtime candidate workflow Run #16: SUCCESS; compile check passed; 29/29 synthetic runtime and Owner Port contract tests passed.
- SingleSource Contract Crosswalk Validator Run #583: SUCCESS on the same HEAD.
- The tests include selective invalidation, unrelated-fact isolation, conflict/rule/knowledge/operator version handling, authorization epoch race handling, immutable plan-version append, strict M03/M07 contract validation, mid-flight authorization revocation, graph metadata preservation, sensitive metadata rejection, and closed database gates.

Evidence links:
- https://github.com/olala95/allgongnengyixue/actions/runs/41838112467
- https://github.com/olala95/allgongnengyixue/actions/runs/41838112310

These results remain candidate-only. No live M03/M07 Owner Port was invoked, no M04 PostgreSQL transaction was executed, no production database was accessed, and no official P1-B/P1-E M17 scenario was registered or passed.

## P1-B scope gap discovered during specification-to-SQL review

The current M04 code covers TaskPlanVersion PlanGraphSnapshot invalidation only. It does **not** yet implement the complete P1-B hypothesis layer:

- Append-only ClinicalHypothesis version creation with status NEEDS_REVIEW.
- Copying exact same-subject m04_hypothesis_evidence references into the new hypothesis version.
- Assessment dependency matching for retrieval_receipt_ref, graph_path_edge_refs, m07_ratio_receipt_refs and m08_rule_eval_receipt_ref.
- A single M04 transaction that appends the plan version and all affected hypothesis versions atomically.
- M00 Inbox/DEV04 event consumption, event replay/idempotency and authoritative source-event mapping.

The existing m04_clinical_hypotheses and m04_hypothesis_evidence tables are append-only and have HYPOTHESIS_WRITE scope requirements. The pathway-assessment table also needs an Owner-approved read/write policy and exact event/receipt bindings before it can be used by the runtime. M04-CR-06 and AUTH03 remain unapproved; no DDL or database transaction is run.

Therefore P1-B remains PARTIAL / NOT_OFFICIALLY_ACCEPTED. The 29 passing tests cover the plan-graph candidate service and adapter contracts, not the full hypothesis/event/transaction path.
