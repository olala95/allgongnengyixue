from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from core_schemas import (
    SubjectRef,
    M03PersonProfileProjection, M03TrendRequest, M03TrendSummary,
    M07CalculationReceipt, M07CalculationRequest, M07FactOperand,
)
from runtime_candidate.m04_dependency_manager import (
    ChangeEvent, DependencyChange, DependencyKind, DependencyRef,
    InMemoryM04PlanVersionStore, M04DependencyManager, M04DependencyService,
    M04GuardReceipt, M04PlanVersion, M04TaskIdentity, PlanEdge,
    PlanGraphSnapshot, PlanNode, RuntimeContractError,
)
from runtime_candidate.owner_ports import (
    AuthorizationContext, AuthorizationDenied, AuthorizationGuardReceipt,
    M03ReadPortAdapter, M07CalculationPortAdapter, PortBinding,
    PortContractViolation, PortNotRegistered,
)
from runtime_candidate.postgres_m04 import (
    M04RuntimeWriteGate, PostgresM04PlanVersionStore, RuntimeGateClosed,
)


TENANT = str(uuid4())
SUBJECT_ID = str(uuid4())
TASK_ID = str(uuid4())


def sample_graph() -> PlanGraphSnapshot:
    return PlanGraphSnapshot(
        nodes=(
            PlanNode("read-glucose", (
                DependencyRef(DependencyKind.FACT_VERSION, "fact-glucose", "fact-v1"),
            ), "COMPLETED"),
            PlanNode("calculate", (), "COMPLETED", {"node_type": "CALCULATION", "action_ref": "action-bmi"}),
            PlanNode("compose", (), "READY"),
            PlanNode("read-weight", (
                DependencyRef(DependencyKind.FACT_VERSION, "fact-weight", "weight-v1"),
            ), "READY"),
        ),
        edges=(
            PlanEdge("read-glucose", "calculate", {"edge_kind": "DATA_DEPENDENCY"}),
            PlanEdge("calculate", "compose"),
        ),
        attributes={"graph_label": "synthetic-graph-v1"},
    )


def sample_plan() -> M04PlanVersion:
    graph = sample_graph().to_payload()
    return M04PlanVersion(
        tenant_id=TENANT,
        subject_person_id=SUBJECT_ID,
        task_id=TASK_ID,
        task_plan_version_ref=str(uuid4()),
        version_no=1,
        parent_task_plan_version_ref=None,
        goal_contract_snapshot={"goal_code": "SYNTHETIC_GOAL"},
        plan_graph_snapshot=graph,
        content_sha256="a" * 64,
        dependency_sha256=sample_graph().dependency_sha256(),
        rule_release_ref="rule-v1",
        knowledge_release_refs=("kb-v1",),
        created_by_actor_ref="synthetic-runtime",
    )


class DependencyManagerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manager = M04DependencyManager()
        self.graph = sample_graph()

    def test_unrelated_fact_does_not_invalidate_global_plan(self) -> None:
        result = self.manager.apply_change(
            self.graph,
            DependencyChange(
                DependencyKind.FACT_VERSION, "fact-unrelated",
                ChangeEvent.VERSION_REPLACED, "fact-x-v1", "fact-x-v2",
            ),
        )
        self.assertFalse(result.changed)
        self.assertEqual(result.reason_code, "NO_MATCHING_DEPENDENCY_NO_GLOBAL_INVALIDATION")
        self.assertEqual(result.graph, self.graph)

    def test_fact_replacement_invalidates_only_direct_node_and_descendants(self) -> None:
        result = self.manager.apply_change(
            self.graph,
            DependencyChange(
                DependencyKind.FACT_VERSION, "fact-glucose",
                ChangeEvent.VERSION_REPLACED, "fact-v1", "fact-v2",
            ),
        )
        states = {n.node_ref: n.state for n in result.graph.nodes}
        self.assertEqual(result.direct_affected, ("read-glucose",))
        self.assertEqual(result.downstream_affected, ("calculate", "compose"))
        self.assertEqual(states["read-glucose"], "INVALIDATED")
        self.assertEqual(states["calculate"], "INVALIDATED")
        self.assertEqual(states["compose"], "BLOCKED_DEPENDENCY")
        self.assertEqual(states["read-weight"], "READY")

    def test_conflict_opened_holds_dependent_node(self) -> None:
        result = self.manager.apply_change(
            self.graph,
            DependencyChange(
                DependencyKind.FACT_VERSION, "fact-glucose",
                ChangeEvent.CONFLICT_OPENED, "fact-v1",
            ),
        )
        states = {n.node_ref: n.state for n in result.graph.nodes}
        self.assertEqual(states["read-glucose"], "WAIT_FACT_CONFLICT")
        self.assertEqual(states["calculate"], "INVALIDATED")

    def test_conflict_resolved_requires_reassessment_not_automatic_resume(self) -> None:
        result = self.manager.apply_change(
            self.graph,
            DependencyChange(
                DependencyKind.FACT_VERSION, "fact-glucose",
                ChangeEvent.CONFLICT_RESOLVED, "fact-v1",
            ),
        )
        states = {n.node_ref: n.state for n in result.graph.nodes}
        self.assertEqual(states["read-glucose"], "REASSESS_REQUIRED")
        self.assertEqual(states["calculate"], "INVALIDATED")

    def test_revoked_knowledge_release_requires_new_retrieval(self) -> None:
        graph = PlanGraphSnapshot(
            nodes=(PlanNode("retrieve", (
                DependencyRef(DependencyKind.KNOWLEDGE_RELEASE, "m16-pathway", "kb-v1"),
            ), "COMPLETED"),),
            edges=(),
        )
        result = self.manager.apply_change(
            graph,
            DependencyChange(
                DependencyKind.KNOWLEDGE_RELEASE, "m16-pathway",
                ChangeEvent.REVOKED, "kb-v1",
            ),
        )
        self.assertEqual(result.graph.nodes[0].state, "RETRIEVAL_REQUIRED")

    def test_revoked_rule_release_waits_for_rule(self) -> None:
        graph = PlanGraphSnapshot(
            nodes=(PlanNode("safety-check", (
                DependencyRef(DependencyKind.RULE_RELEASE, "M08_RULESET", "m08-v1"),
            ), "READY"),),
            edges=(),
        )
        result = self.manager.apply_change(
            graph,
            DependencyChange(
                DependencyKind.RULE_RELEASE, "M08_RULESET",
                ChangeEvent.REVOKED, "m08-v1",
            ),
        )
        self.assertEqual(result.graph.nodes[0].state, "WAIT_RULE")

    def test_operator_version_change_requires_recalculation(self) -> None:
        graph = PlanGraphSnapshot(
            nodes=(PlanNode("calc", (
                DependencyRef(DependencyKind.OPERATOR_RELEASE, "BMI", "operator-v1"),
            ), "COMPLETED"),),
            edges=(),
        )
        result = self.manager.apply_change(
            graph,
            DependencyChange(
                DependencyKind.OPERATOR_RELEASE, "BMI",
                ChangeEvent.VERSION_REPLACED, "operator-v1", "operator-v2",
            ),
        )
        self.assertEqual(result.graph.nodes[0].state, "RECALCULATION_REQUIRED")

    def test_authorization_revoke_is_global_hold_and_never_persistable(self) -> None:
        result = self.manager.apply_change(
            self.graph,
            DependencyChange(
                DependencyKind.AUTHORIZATION_EPOCH, "subject-ref",
                ChangeEvent.AUTHORIZATION_REVOKED, "7", "8",
            ),
        )
        self.assertFalse(result.persistence_allowed)
        self.assertEqual({n.state for n in result.graph.nodes}, {"AUTHORIZATION_HOLD"})

    def test_dependency_index_is_derived_from_snapshot(self) -> None:
        index = self.graph.dependency_index()
        key = (DependencyKind.FACT_VERSION, "fact-glucose", "fact-v1")
        self.assertIn(key, index)
        self.assertEqual(index[key], ("read-glucose",))

    def test_cycle_is_rejected(self) -> None:
        with self.assertRaises(RuntimeContractError):
            PlanGraphSnapshot(
                nodes=(PlanNode("a"), PlanNode("b")),
                edges=(PlanEdge("a", "b"), PlanEdge("b", "a")),
            )

    def test_snapshot_round_trip_preserves_dependency_refs(self) -> None:
        self.assertEqual(
            PlanGraphSnapshot.from_payload(self.graph.to_payload()).to_payload(),
            self.graph.to_payload(),
        )

    def test_sensitive_payload_fields_are_rejected(self) -> None:
        with self.assertRaises(RuntimeContractError):
            PlanNode("unsafe", attributes={"raw_value": "synthetic-health-value"})


class FakeM04Guard:
    def __init__(self, allowed: bool = True, epochs: list[int] | None = None) -> None:
        self.allowed = allowed
        self.epochs = epochs or [7, 7]
        self.calls = 0

    async def assert_current(self, identity: M04TaskIdentity, action: str) -> M04GuardReceipt:
        self.calls += 1
        epoch = self.epochs[min(self.calls - 1, len(self.epochs) - 1)]
        return M04GuardReceipt(self.allowed, epoch, f"guard-{self.calls}")


class DependencyServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_change_appends_new_immutable_plan_version(self) -> None:
        store = InMemoryM04PlanVersionStore()
        original = sample_plan()
        store.seed(original)
        guard = FakeM04Guard()
        service = M04DependencyService(store, guard)
        outcome = await service.apply_change(
            M04TaskIdentity(TENANT, SUBJECT_ID, TASK_ID, 7),
            DependencyChange(
                DependencyKind.FACT_VERSION, "fact-glucose",
                ChangeEvent.VERSION_REPLACED, "fact-v1", "fact-v2",
            ),
            created_by_actor_ref="synthetic-runtime",
        )
        self.assertTrue(outcome.persisted)
        self.assertEqual(outcome.plan_version.version_no, 2)
        self.assertEqual(outcome.plan_version.parent_task_plan_version_ref, original.task_plan_version_ref)
        self.assertEqual(store.append_count, 1)
        self.assertEqual(guard.calls, 2)

    async def test_unrelated_change_does_not_append_new_version(self) -> None:
        store = InMemoryM04PlanVersionStore()
        store.seed(sample_plan())
        service = M04DependencyService(store, FakeM04Guard())
        outcome = await service.apply_change(
            M04TaskIdentity(TENANT, SUBJECT_ID, TASK_ID, 7),
            DependencyChange(
                DependencyKind.FACT_VERSION, "unrelated",
                ChangeEvent.VERSION_REPLACED, "v1", "v2",
            ),
            created_by_actor_ref="synthetic-runtime",
        )
        self.assertFalse(outcome.persisted)
        self.assertEqual(outcome.status, "NO_AFFECTED_NODES")
        self.assertEqual(store.append_count, 0)

    async def test_auth_revocation_does_not_read_or_write_plan(self) -> None:
        store = InMemoryM04PlanVersionStore()
        store.seed(sample_plan())
        service = M04DependencyService(store, FakeM04Guard())
        outcome = await service.apply_change(
            M04TaskIdentity(TENANT, SUBJECT_ID, TASK_ID, 7),
            DependencyChange(
                DependencyKind.AUTHORIZATION_EPOCH, "subject-ref",
                ChangeEvent.AUTHORIZATION_REVOKED, "7", "8",
            ),
            created_by_actor_ref="synthetic-runtime",
        )
        self.assertEqual(outcome.status, "DENY_NEW_READ_AND_EGRESS_NO_PERSIST")
        self.assertEqual(store.read_count, 0)
        self.assertEqual(store.append_count, 0)

    async def test_stale_guard_denies_before_plan_read(self) -> None:
        store = InMemoryM04PlanVersionStore()
        store.seed(sample_plan())
        service = M04DependencyService(store, FakeM04Guard(allowed=False))
        outcome = await service.apply_change(
            M04TaskIdentity(TENANT, SUBJECT_ID, TASK_ID, 7),
            DependencyChange(
                DependencyKind.FACT_VERSION, "fact-glucose",
                ChangeEvent.VERSION_REPLACED, "fact-v1", "fact-v2",
            ),
            created_by_actor_ref="synthetic-runtime",
        )
        self.assertEqual(outcome.status, "DENIED_CURRENT_AUTHORIZATION")
        self.assertEqual(store.read_count, 0)

    async def test_authorization_epoch_change_before_append_prevents_new_version(self) -> None:
        store = InMemoryM04PlanVersionStore()
        store.seed(sample_plan())
        guard = FakeM04Guard(epochs=[7, 8])
        service = M04DependencyService(store, guard)
        outcome = await service.apply_change(
            M04TaskIdentity(TENANT, SUBJECT_ID, TASK_ID, 7),
            DependencyChange(
                DependencyKind.FACT_VERSION, "fact-glucose",
                ChangeEvent.VERSION_REPLACED, "fact-v1", "fact-v2",
            ),
            created_by_actor_ref="synthetic-runtime",
        )
        self.assertEqual(outcome.status, "AUTHORIZATION_CHANGED_BEFORE_APPEND")
        self.assertFalse(outcome.persisted)
        self.assertEqual(store.append_count, 0)
        self.assertEqual(guard.calls, 2)


class FakeAuthorizationGuard:
    def __init__(
        self,
        allowed: bool = True,
        epoch: int = 7,
        sequence: list[tuple[bool, int]] | None = None,
    ) -> None:
        self.allowed = allowed
        self.epoch = epoch
        self.sequence = sequence or [(allowed, epoch)]
        self.calls = 0

    async def assert_current(self, context, *, action: str, resource: str):
        self.calls += 1
        allowed, epoch = self.sequence[min(self.calls - 1, len(self.sequence) - 1)]
        return AuthorizationGuardReceipt(allowed, epoch, f"guard-{self.calls}")


class FakeTransport:
    def __init__(self, response):
        self.response = response
        self.calls = []

    async def invoke(self, *, port_ref, request, authorization):
        self.calls.append((port_ref, dict(request), authorization))
        return self.response


def approved_binding(owner: str, response_ref: str, release_ref: str) -> PortBinding:
    return PortBinding(
        owner=owner,
        port_ref=f"{owner}.OWNER_APPROVED.SYNTHETIC_TEST",
        request_contract_ref=f"{owner}.REQUEST.CANDIDATE",
        response_contract_ref=response_ref,
        release_ref=release_ref,
        approval_status="APPROVED",
        enabled=True,
    )


def auth_context() -> AuthorizationContext:
    return AuthorizationContext(
        tenant_id=TENANT,
        subject_person_id=SUBJECT_ID,
        subject_ref="subject-synthetic-001",
        purpose="health-analysis",
        authorization_epoch=7,
    )


class OwnerPortAdapterTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_m03_binding_fails_closed(self) -> None:
        adapter = M03ReadPortAdapter(
            transport=FakeTransport({}),
            guard=FakeAuthorizationGuard(),
            profile_binding=None,
            trend_binding=None,
        )
        with self.assertRaises(PortNotRegistered):
            await adapter.read_profile({}, auth_context())

    async def test_m03_profile_read_validates_guard_and_projection_contract(self) -> None:
        context = auth_context()
        as_of = datetime.now(timezone.utc)
        projection = M03PersonProfileProjection(
            projection_ref="projection-001",
            tenant_id=UUID(TENANT),
            subject_ref=SubjectRef(value=context.subject_ref),
            purpose=context.purpose,
            authorization_epoch=7,
            guard_receipt_ref="guard-1",
            as_of=as_of,
            known_at=as_of,
            expires_at=as_of + timedelta(minutes=5),
            source_version_vector=("m02-facts-v1",),
            fields=(),
        )
        transport = FakeTransport(projection.model_dump(mode="json"))
        adapter = M03ReadPortAdapter(
            transport=transport,
            guard=FakeAuthorizationGuard(),
            profile_binding=approved_binding(
                "M03", "M03PersonProfileProjection", "M03-FIELD-MAP-1.0-CANDIDATE"
            ),
            trend_binding=None,
        )
        result = await adapter.read_profile(
            {
                "tenant_id": TENANT,
                "subject_ref": context.subject_ref,
                "purpose": context.purpose,
                "as_of": as_of.isoformat(),
                "known_at": as_of.isoformat(),
                "requested_field_codes": ["latest_weight"],
            },
            context,
        )
        self.assertEqual(result.projection_ref, "projection-001")
        self.assertEqual(len(transport.calls), 1)
        self.assertEqual(transport.calls[0][1]["authorization_epoch"], 7)

    async def test_m03_profile_denies_cross_subject_response(self) -> None:
        context = auth_context()
        as_of = datetime.now(timezone.utc)
        projection = M03PersonProfileProjection(
            projection_ref="projection-002",
            tenant_id=UUID(TENANT),
            subject_ref=SubjectRef(value="another-subject"),
            purpose=context.purpose,
            authorization_epoch=7,
            guard_receipt_ref="guard-1",
            as_of=as_of,
            known_at=as_of,
            expires_at=as_of + timedelta(minutes=5),
            source_version_vector=("m02-facts-v1",),
            fields=(),
        )
        adapter = M03ReadPortAdapter(
            transport=FakeTransport(projection.model_dump(mode="json")),
            guard=FakeAuthorizationGuard(),
            profile_binding=approved_binding(
                "M03", "M03PersonProfileProjection", "M03-FIELD-MAP-1.0-CANDIDATE"
            ),
            trend_binding=None,
        )
        with self.assertRaises(PortContractViolation):
            await adapter.read_profile(
                {
                    "tenant_id": TENANT,
                    "subject_ref": context.subject_ref,
                    "purpose": context.purpose,
                    "as_of": as_of.isoformat(),
                    "known_at": as_of.isoformat(),
                    "requested_field_codes": ["latest_weight"],
                },
                context,
            )

    async def test_m03_rejects_response_if_authorization_is_revoked_in_flight(self) -> None:
        context = auth_context()
        as_of = datetime.now(timezone.utc)
        projection = M03PersonProfileProjection(
            projection_ref="projection-midflight",
            tenant_id=UUID(TENANT),
            subject_ref=SubjectRef(value=context.subject_ref),
            purpose=context.purpose,
            authorization_epoch=7,
            guard_receipt_ref="guard-1",
            as_of=as_of,
            known_at=as_of,
            expires_at=as_of + timedelta(minutes=5),
            source_version_vector=("m02-facts-v1",),
            fields=(),
        )
        transport = FakeTransport(projection.model_dump(mode="json"))
        guard = FakeAuthorizationGuard(sequence=[(True, 7), (False, 8)])
        adapter = M03ReadPortAdapter(
            transport=transport,
            guard=guard,
            profile_binding=approved_binding(
                "M03", "M03PersonProfileProjection", "M03-FIELD-MAP-1.0-CANDIDATE"
            ),
            trend_binding=None,
        )
        with self.assertRaises(AuthorizationDenied):
            await adapter.read_profile(
                {
                    "tenant_id": TENANT,
                    "subject_ref": context.subject_ref,
                    "purpose": context.purpose,
                    "as_of": as_of.isoformat(),
                    "known_at": as_of.isoformat(),
                    "requested_field_codes": ["latest_weight"],
                },
                context,
            )
        self.assertEqual(len(transport.calls), 1)
        self.assertEqual(guard.calls, 2)

    async def test_m03_trend_requires_exact_request_and_read_receipt(self) -> None:
        context = auth_context()
        as_of = datetime.now(timezone.utc)
        request = M03TrendRequest(
            subject_ref=SubjectRef(value=context.subject_ref),
            purpose=context.purpose,
            metric_code="WEIGHT",
            effective_from=as_of - timedelta(days=30),
            effective_until=as_of,
            known_at=as_of,
            as_of=as_of,
            mode="CURRENT_DECISION",
            m02_read_receipt_ref="m02-read-001",
        )
        summary = M03TrendSummary(
            summary_ref="trend-001",
            subject_ref=SubjectRef(value=context.subject_ref),
            purpose=context.purpose,
            m02_read_receipt_ref="m02-read-001",
            authorization_epoch=7,
            known_at=as_of,
            as_of=as_of,
            source_fact_version_refs=(),
            points=(),
            status="INSUFFICIENT",
            direction_code="UNDETERMINED",
            change_rate_decimal=None,
        )
        adapter = M03ReadPortAdapter(
            transport=FakeTransport(summary.model_dump(mode="json")),
            guard=FakeAuthorizationGuard(),
            profile_binding=None,
            trend_binding=approved_binding(
                "M03", "M03TrendSummary", "M03-FIELD-MAP-1.0-CANDIDATE"
            ),
        )
        result = await adapter.read_trend(request, context)
        self.assertEqual(result.status, "INSUFFICIENT")

    async def test_m03_rechecks_authorization_before_transport(self) -> None:
        context = auth_context()
        as_of = datetime.now(timezone.utc)
        projection = M03PersonProfileProjection(
            projection_ref="projection-003",
            tenant_id=UUID(TENANT),
            subject_ref=SubjectRef(value=context.subject_ref),
            purpose=context.purpose,
            authorization_epoch=7,
            guard_receipt_ref="guard-1",
            as_of=as_of,
            known_at=as_of,
            expires_at=as_of + timedelta(minutes=5),
            source_version_vector=("m02-facts-v1",),
            fields=(),
        )
        transport = FakeTransport(projection.model_dump(mode="json"))
        adapter = M03ReadPortAdapter(
            transport=transport,
            guard=FakeAuthorizationGuard(allowed=False),
            profile_binding=approved_binding(
                "M03", "M03PersonProfileProjection", "M03-FIELD-MAP-1.0-CANDIDATE"
            ),
            trend_binding=None,
        )
        with self.assertRaises(AuthorizationDenied):
            await adapter.read_profile(
                {
                    "tenant_id": TENANT,
                    "subject_ref": context.subject_ref,
                    "purpose": context.purpose,
                    "as_of": as_of.isoformat(),
                    "known_at": as_of.isoformat(),
                    "requested_field_codes": ["latest_weight"],
                },
                context,
            )
        self.assertEqual(transport.calls, [])

    async def test_missing_m07_binding_fails_closed(self) -> None:
        adapter = M07CalculationPortAdapter(
            transport=FakeTransport({}),
            guard=FakeAuthorizationGuard(),
            binding=None,
        )
        with self.assertRaises(PortNotRegistered):
            await adapter.calculate(None, auth_context())

    async def test_m07_receipt_must_match_exact_calculation_request(self) -> None:
        context = auth_context()
        fact_ref = uuid4()
        request = M07CalculationRequest(
            tenant_id=UUID(TENANT),
            subject_person_id=UUID(SUBJECT_ID),
            operator_code="BMI",
            operator_release_ref="BMI-2026.1",
            fact_version_refs=(fact_ref,),
            operand_bindings=(
                M07FactOperand(operand_code="height", fact_version_id=fact_ref, normalized_unit="m"),
            ),
            m02_eligibility_receipt_refs=("eligibility-001",),
            m08_applicability_receipt_ref="m08-clear-001",
            unit_dictionary_release_ref="units-1",
            purpose=context.purpose,
            as_of=datetime.now(timezone.utc),
            canonical_input_sha256="b" * 64,
            rounding_policy_ref="round-half-even-v1",
        )
        receipt = M07CalculationReceipt(
            receipt_ref=uuid4(),
            tenant_id=UUID(TENANT),
            subject_person_id=UUID(SUBJECT_ID),
            operator_code="BMI",
            operator_release_ref="BMI-2026.1",
            input_sha256="b" * 64,
            output_sha256="c" * 64,
            fact_version_refs=(fact_ref,),
            status="PASS",
            result_decimal="23.4",
            result_unit="kg/m2",
        )
        transport = FakeTransport(receipt.model_dump(mode="json"))
        adapter = M07CalculationPortAdapter(
            transport=transport,
            guard=FakeAuthorizationGuard(),
            binding=approved_binding("M07", "M07CalculationReceipt", "M07-CALCULATION-CANDIDATE"),
        )
        result = await adapter.calculate(request, context)
        self.assertEqual(result.result_decimal, "23.4")
        self.assertEqual(transport.calls[0][0], "M07.OWNER_APPROVED.SYNTHETIC_TEST")

    async def test_m07_rejects_receipt_with_different_operator_version(self) -> None:
        context = auth_context()
        fact_ref = uuid4()
        request = M07CalculationRequest(
            tenant_id=UUID(TENANT),
            subject_person_id=UUID(SUBJECT_ID),
            operator_code="BMI",
            operator_release_ref="BMI-2026.1",
            fact_version_refs=(fact_ref,),
            operand_bindings=(
                M07FactOperand(operand_code="height", fact_version_id=fact_ref, normalized_unit="m"),
            ),
            m02_eligibility_receipt_refs=("eligibility-001",),
            m08_applicability_receipt_ref="m08-clear-001",
            unit_dictionary_release_ref="units-1",
            purpose=context.purpose,
            as_of=datetime.now(timezone.utc),
            canonical_input_sha256="d" * 64,
            rounding_policy_ref="round-half-even-v1",
        )
        receipt = M07CalculationReceipt(
            receipt_ref=uuid4(),
            tenant_id=UUID(TENANT),
            subject_person_id=UUID(SUBJECT_ID),
            operator_code="BMI",
            operator_release_ref="BMI-2025.1",
            input_sha256="d" * 64,
            output_sha256="e" * 64,
            fact_version_refs=(fact_ref,),
            status="PASS",
            result_decimal="23.4",
            result_unit="kg/m2",
        )
        adapter = M07CalculationPortAdapter(
            transport=FakeTransport(receipt.model_dump(mode="json")),
            guard=FakeAuthorizationGuard(),
            binding=approved_binding("M07", "M07CalculationReceipt", "M07-CALCULATION-CANDIDATE"),
        )
        with self.assertRaises(PortContractViolation):
            await adapter.calculate(request, context)

    async def test_m07_wait_rule_has_no_numeric_result(self) -> None:
        context = auth_context()
        fact_ref = uuid4()
        request = M07CalculationRequest(
            tenant_id=UUID(TENANT),
            subject_person_id=UUID(SUBJECT_ID),
            operator_code="BMI",
            operator_release_ref="BMI-2026.1",
            fact_version_refs=(fact_ref,),
            operand_bindings=(
                M07FactOperand(operand_code="height", fact_version_id=fact_ref, normalized_unit="m"),
            ),
            m02_eligibility_receipt_refs=("eligibility-001",),
            m08_applicability_receipt_ref="m08-wait-001",
            unit_dictionary_release_ref="units-1",
            purpose=context.purpose,
            as_of=datetime.now(timezone.utc),
            canonical_input_sha256="f" * 64,
            rounding_policy_ref="round-half-even-v1",
        )
        receipt = M07CalculationReceipt(
            receipt_ref=uuid4(),
            tenant_id=UUID(TENANT),
            subject_person_id=UUID(SUBJECT_ID),
            operator_code="BMI",
            operator_release_ref="BMI-2026.1",
            input_sha256="f" * 64,
            output_sha256="a" * 64,
            fact_version_refs=(fact_ref,),
            status="WAIT_RULE",
            result_decimal=None,
            result_unit="kg/m2",
            reason_code="RULE_UNAVAILABLE",
        )
        adapter = M07CalculationPortAdapter(
            transport=FakeTransport(receipt.model_dump(mode="json")),
            guard=FakeAuthorizationGuard(),
            binding=approved_binding("M07", "M07CalculationReceipt", "M07-CALCULATION-CANDIDATE"),
        )
        result = await adapter.calculate(request, context)
        self.assertEqual(result.status, "WAIT_RULE")
        self.assertIsNone(result.result_decimal)


class PostgresGateTests(unittest.IsolatedAsyncioTestCase):
    async def test_postgres_adapter_is_disabled_without_m04_cr_and_auth03(self) -> None:
        store = PostgresM04PlanVersionStore(connection=object())
        identity = M04TaskIdentity(TENANT, SUBJECT_ID, TASK_ID, 7)
        with self.assertRaises(RuntimeGateClosed):
            await store.load_latest(identity)

    async def test_synthetic_gate_requires_exact_database_and_explicit_ddl(self) -> None:
        gate = M04RuntimeWriteGate(
            environment="SYNTHETIC_DEV_SANDBOX_ONLY",
            synthetic_db_name="production",
            synthetic_ddl_enabled=True,
            m04_cr06_approved=True,
            auth03_approved=True,
        )
        with self.assertRaises(RuntimeGateClosed):
            gate.assert_enabled()


if __name__ == "__main__":
    unittest.main()
