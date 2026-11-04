"""M04 dependency invalidation service candidate.

The dependency index is derived from the immutable PlanGraphSnapshot JSONB.
No second dependency table or second task/plan authority is introduced.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Any, Protocol
from uuid import uuid4


class DependencyKind(str, Enum):
    FACT_VERSION = "FACT_VERSION"
    KNOWLEDGE_RELEASE = "KNOWLEDGE_RELEASE"
    RULE_RELEASE = "RULE_RELEASE"
    OPERATOR_RELEASE = "OPERATOR_RELEASE"
    AUTHORIZATION_EPOCH = "AUTHORIZATION_EPOCH"
    M08_RECEIPT = "M08_RECEIPT"
    M02_READ_RECEIPT = "M02_READ_RECEIPT"
    M03_PROJECTION = "M03_PROJECTION"
    M07_RECEIPT = "M07_RECEIPT"
    CAPABILITY_RELEASE = "CAPABILITY_RELEASE"


class ChangeEvent(str, Enum):
    VERSION_REPLACED = "VERSION_REPLACED"
    REVOKED = "REVOKED"
    CONFLICT_OPENED = "CONFLICT_OPENED"
    CONFLICT_RESOLVED = "CONFLICT_RESOLVED"
    RELEASE_PUBLISHED = "RELEASE_PUBLISHED"
    AUTHORIZATION_REVOKED = "AUTHORIZATION_REVOKED"
    RECEIPT_INVALIDATED = "RECEIPT_INVALIDATED"


_ALLOWED_NODE_STATES = {
    "PENDING", "READY", "RUNNING", "COMPLETED", "SUCCEEDED", "FAILED",
    "WAIT_USER", "WAIT_RULE", "WAIT_EXTERNAL", "WAIT_PROFESSIONAL",
    "WAIT_FACT_CONFLICT", "REASSESS_REQUIRED", "RETRIEVAL_REQUIRED",
    "RECALCULATION_REQUIRED", "INVALIDATED", "BLOCKED_DEPENDENCY",
    "AUTHORIZATION_HOLD", "CANCELLED",
}


class RuntimeContractError(ValueError):
    pass


class VersionConflict(RuntimeError):
    pass


_FORBIDDEN_METADATA_KEYS = {
    "raw_value", "patient_value", "raw_report", "report_text", "prompt",
    "prompt_text", "chain_of_thought", "api_key", "access_token",
    "refresh_token", "authorization_token", "password", "secret",
}


def _assert_safe_metadata(value: Any) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if str(key).lower() in _FORBIDDEN_METADATA_KEYS:
                raise RuntimeContractError(f"PlanGraphSnapshot cannot contain sensitive field: {key}")
            _assert_safe_metadata(child)
    elif isinstance(value, (list, tuple)):
        for child in value:
            _assert_safe_metadata(child)


@dataclass(frozen=True)
class DependencyRef:
    kind: DependencyKind
    key: str
    version_ref: str
    required: bool = True

    def __post_init__(self) -> None:
        if not self.key.strip() or not self.version_ref.strip():
            raise RuntimeContractError("dependency key and exact version_ref are required")

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "DependencyRef":
        return cls(
            kind=DependencyKind(value["kind"]),
            key=str(value["key"]),
            version_ref=str(value["version_ref"]),
            required=bool(value.get("required", True)),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind.value,
            "key": self.key,
            "version_ref": self.version_ref,
            "required": self.required,
        }


@dataclass(frozen=True)
class PlanNode:
    node_ref: str
    dependency_refs: tuple[DependencyRef, ...] = ()
    state: str = "PENDING"
    attributes: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _assert_safe_metadata(self.attributes)
        if not self.node_ref.strip():
            raise RuntimeContractError("node_ref is required")
        if self.state not in _ALLOWED_NODE_STATES:
            raise RuntimeContractError("unregistered node state")
        identities = [(x.kind, x.key, x.version_ref) for x in self.dependency_refs]
        if len(identities) != len(set(identities)):
            raise RuntimeContractError("duplicate dependency reference in node")

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "PlanNode":
        return cls(
            node_ref=str(value["node_ref"]),
            dependency_refs=tuple(
                DependencyRef.from_dict(x) for x in value.get("dependency_refs", [])
            ),
            state=str(value.get("state", "PENDING")),
            attributes={
                k: v for k, v in value.items()
                if k not in {"node_ref", "dependency_refs", "state"}
            },
        )

    def to_dict(self) -> dict[str, Any]:
        result = {
            "node_ref": self.node_ref,
            "state": self.state,
            "dependency_refs": [x.to_dict() for x in self.dependency_refs],
        }
        result.update(self.attributes)
        return result


@dataclass(frozen=True)
class PlanEdge:
    from_node_ref: str
    to_node_ref: str
    attributes: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _assert_safe_metadata(self.attributes)
        if not self.from_node_ref or not self.to_node_ref:
            raise RuntimeContractError("edge endpoints are required")
        if self.from_node_ref == self.to_node_ref:
            raise RuntimeContractError("self dependency is not allowed")

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "PlanEdge":
        return cls(
            from_node_ref=str(value["from_node_ref"]),
            to_node_ref=str(value["to_node_ref"]),
            attributes={
                k: v for k, v in value.items()
                if k not in {"from_node_ref", "to_node_ref"}
            },
        )

    def to_dict(self) -> dict[str, Any]:
        result = {
            "from_node_ref": self.from_node_ref,
            "to_node_ref": self.to_node_ref,
        }
        result.update(self.attributes)
        return result


@dataclass(frozen=True)
class PlanGraphSnapshot:
    nodes: tuple[PlanNode, ...]
    edges: tuple[PlanEdge, ...]
    schema_version: str = "M04-PLAN-GRAPH-DEPENDENCY-1.0-CANDIDATE"
    attributes: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _assert_safe_metadata(self.attributes)
        refs = [x.node_ref for x in self.nodes]
        if len(refs) != len(set(refs)):
            raise RuntimeContractError("duplicate node_ref")
        known = set(refs)
        edge_pairs = [(x.from_node_ref, x.to_node_ref) for x in self.edges]
        if len(edge_pairs) != len(set(edge_pairs)):
            raise RuntimeContractError("duplicate dependency edge")
        if any(a not in known or b not in known for a, b in edge_pairs):
            raise RuntimeContractError("edge references an unknown node")
        self.topological_order()

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> "PlanGraphSnapshot":
        if payload.get("schema_version") != "M04-PLAN-GRAPH-DEPENDENCY-1.0-CANDIDATE":
            raise RuntimeContractError("unsupported or missing PlanGraphSnapshot schema_version")
        return cls(
            nodes=tuple(PlanNode.from_dict(x) for x in payload.get("nodes", [])),
            edges=tuple(PlanEdge.from_dict(x) for x in payload.get("edges", [])),
            schema_version=str(payload["schema_version"]),
            attributes={
                k: v for k, v in payload.items()
                if k not in {"schema_version", "nodes", "edges"}
            },
        )

    def to_payload(self) -> dict[str, Any]:
        result = {
            "schema_version": self.schema_version,
            "nodes": [x.to_dict() for x in sorted(self.nodes, key=lambda n: n.node_ref)],
            "edges": [
                x.to_dict()
                for x in sorted(self.edges, key=lambda e: (e.from_node_ref, e.to_node_ref))
            ],
        }
        result.update(self.attributes)
        return result

    def topological_order(self) -> tuple[str, ...]:
        refs = {x.node_ref for x in self.nodes}
        indegree = {x: 0 for x in refs}
        outgoing: dict[str, list[str]] = {x: [] for x in refs}
        for edge in self.edges:
            if edge.from_node_ref not in refs or edge.to_node_ref not in refs:
                raise RuntimeContractError("edge references an unknown node")
            outgoing[edge.from_node_ref].append(edge.to_node_ref)
            indegree[edge.to_node_ref] += 1
        ready = sorted(x for x, degree in indegree.items() if degree == 0)
        ordered: list[str] = []
        while ready:
            current = ready.pop(0)
            ordered.append(current)
            for child in sorted(outgoing[current]):
                indegree[child] -= 1
                if indegree[child] == 0:
                    ready.append(child)
                    ready.sort()
        if len(ordered) != len(refs):
            raise RuntimeContractError("PlanGraphSnapshot contains a dependency cycle")
        return tuple(ordered)

    def dependency_index(self) -> dict[tuple[DependencyKind, str, str], tuple[str, ...]]:
        index: dict[tuple[DependencyKind, str, str], list[str]] = {}
        for node in self.nodes:
            for dependency in node.dependency_refs:
                key = (dependency.kind, dependency.key, dependency.version_ref)
                index.setdefault(key, []).append(node.node_ref)
        return {key: tuple(sorted(value)) for key, value in index.items()}

    def dependency_sha256(self) -> str:
        manifest = []
        for node in sorted(self.nodes, key=lambda n: n.node_ref):
            for dependency in sorted(
                node.dependency_refs,
                key=lambda d: (d.kind.value, d.key, d.version_ref),
            ):
                manifest.append({"node_ref": node.node_ref, **dependency.to_dict()})
        raw = json.dumps(
            manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class DependencyChange:
    kind: DependencyKind
    key: str
    event: ChangeEvent
    old_version_ref: str | None = None
    new_version_ref: str | None = None
    event_ref: str = ""

    def __post_init__(self) -> None:
        if not self.key.strip():
            raise RuntimeContractError("dependency change key is required")
        if self.old_version_ref == self.new_version_ref and self.old_version_ref is not None:
            raise RuntimeContractError("a replacement must change the version reference")


@dataclass(frozen=True)
class NodeStateChange:
    node_ref: str
    old_state: str
    new_state: str


@dataclass(frozen=True)
class DependencyImpact:
    graph: PlanGraphSnapshot
    direct_affected: tuple[str, ...]
    downstream_affected: tuple[str, ...]
    state_changes: tuple[NodeStateChange, ...]
    reason_code: str
    persistence_allowed: bool
    reassessment_required: bool

    @property
    def changed(self) -> bool:
        return bool(self.state_changes)


class M04DependencyManager:
    """Deterministic selective invalidation over the M04 immutable DAG snapshot."""

    @staticmethod
    def _direct_state(change: DependencyChange) -> str:
        if change.event == ChangeEvent.CONFLICT_OPENED:
            return "WAIT_FACT_CONFLICT"
        if change.event == ChangeEvent.CONFLICT_RESOLVED:
            return "REASSESS_REQUIRED"
        if change.kind in {DependencyKind.RULE_RELEASE, DependencyKind.M08_RECEIPT}:
            return "WAIT_RULE"
        if change.kind == DependencyKind.KNOWLEDGE_RELEASE:
            return "RETRIEVAL_REQUIRED"
        if change.kind in {DependencyKind.OPERATOR_RELEASE, DependencyKind.M07_RECEIPT}:
            return "RECALCULATION_REQUIRED"
        if change.kind == DependencyKind.CAPABILITY_RELEASE:
            return "WAIT_RULE"
        return "INVALIDATED"

    @staticmethod
    def _descendants(graph: PlanGraphSnapshot, roots: set[str]) -> set[str]:
        outgoing: dict[str, list[str]] = {}
        for edge in graph.edges:
            outgoing.setdefault(edge.from_node_ref, []).append(edge.to_node_ref)
        found: set[str] = set()
        pending = list(sorted(roots))
        while pending:
            current = pending.pop(0)
            for child in outgoing.get(current, []):
                if child not in roots and child not in found:
                    found.add(child)
                    pending.append(child)
        return found

    def apply_change(
        self, graph: PlanGraphSnapshot, change: DependencyChange
    ) -> DependencyImpact:
        if change.event == ChangeEvent.AUTHORIZATION_REVOKED:
            changes = tuple(
                NodeStateChange(n.node_ref, n.state, "AUTHORIZATION_HOLD")
                for n in sorted(graph.nodes, key=lambda x: x.node_ref)
                if n.state != "AUTHORIZATION_HOLD"
            )
            updated = PlanGraphSnapshot(
                nodes=tuple(replace(n, state="AUTHORIZATION_HOLD") for n in graph.nodes),
                edges=graph.edges,
                schema_version=graph.schema_version,
                attributes=graph.attributes,
            )
            return DependencyImpact(
                graph=updated,
                direct_affected=tuple(sorted(n.node_ref for n in graph.nodes)),
                downstream_affected=(),
                state_changes=changes,
                reason_code="AUTHORIZATION_REVOKED_DENY_NEW_READ_AND_EGRESS",
                persistence_allowed=False,
                reassessment_required=False,
            )

        direct: set[str] = set()
        for node in graph.nodes:
            for dependency in node.dependency_refs:
                if dependency.kind != change.kind or dependency.key != change.key:
                    continue
                if (
                    change.old_version_ref is not None
                    and dependency.version_ref != change.old_version_ref
                ):
                    continue
                direct.add(node.node_ref)
                break

        if not direct:
            return DependencyImpact(
                graph=graph,
                direct_affected=(),
                downstream_affected=(),
                state_changes=(),
                reason_code="NO_MATCHING_DEPENDENCY_NO_GLOBAL_INVALIDATION",
                persistence_allowed=True,
                reassessment_required=False,
            )

        downstream = self._descendants(graph, direct)
        direct_state = self._direct_state(change)
        updated_nodes: list[PlanNode] = []
        state_changes: list[NodeStateChange] = []
        for node in graph.nodes:
            new_state = node.state
            if node.node_ref in direct:
                new_state = direct_state
            elif node.node_ref in downstream:
                new_state = (
                    "INVALIDATED"
                    if node.state in {"COMPLETED", "SUCCEEDED"}
                    else "BLOCKED_DEPENDENCY"
                )
            if new_state != node.state:
                state_changes.append(NodeStateChange(node.node_ref, node.state, new_state))
            updated_nodes.append(replace(node, state=new_state))

        updated = PlanGraphSnapshot(
            nodes=tuple(updated_nodes),
            edges=graph.edges,
            schema_version=graph.schema_version,
            attributes=graph.attributes,
        )
        reason = {
            ChangeEvent.CONFLICT_OPENED: "FACT_CONFLICT_HOLD",
            ChangeEvent.CONFLICT_RESOLVED: "FACT_CONFLICT_RESOLUTION_REASSESS_REQUIRED",
            ChangeEvent.REVOKED: "DEPENDENCY_REVOKED",
            ChangeEvent.RELEASE_PUBLISHED: "NEW_RELEASE_RETRIEVAL_OR_REASSESSMENT_REQUIRED",
            ChangeEvent.VERSION_REPLACED: "EXACT_VERSION_REPLACED",
            ChangeEvent.RECEIPT_INVALIDATED: "OWNER_RECEIPT_INVALIDATED",
        }.get(change.event, "DEPENDENCY_CHANGED")
        return DependencyImpact(
            graph=updated,
            direct_affected=tuple(sorted(direct)),
            downstream_affected=tuple(sorted(downstream)),
            state_changes=tuple(sorted(state_changes, key=lambda x: x.node_ref)),
            reason_code=reason,
            persistence_allowed=True,
            reassessment_required=True,
        )


@dataclass(frozen=True)
class M04TaskIdentity:
    tenant_id: str
    subject_person_id: str
    task_id: str
    authorization_epoch: int


@dataclass(frozen=True)
class M04GuardReceipt:
    allowed: bool
    authorization_epoch: int
    receipt_ref: str


class M04ExecutionGuardPort(Protocol):
    async def assert_current(
        self, identity: M04TaskIdentity, action: str
    ) -> M04GuardReceipt: ...


@dataclass(frozen=True)
class M04PlanVersion:
    tenant_id: str
    subject_person_id: str
    task_id: str
    task_plan_version_ref: str
    version_no: int
    parent_task_plan_version_ref: str | None
    goal_contract_snapshot: dict[str, Any]
    plan_graph_snapshot: dict[str, Any]
    content_sha256: str
    dependency_sha256: str
    rule_release_ref: str
    knowledge_release_refs: tuple[str, ...]
    created_by_actor_ref: str


class M04PlanVersionStore(Protocol):
    async def load_latest(self, identity: M04TaskIdentity) -> M04PlanVersion | None: ...

    async def append_version(
        self, plan: M04PlanVersion, expected_parent_ref: str
    ) -> None: ...


@dataclass(frozen=True)
class DependencyServiceOutcome:
    status: str
    persisted: bool
    plan_version: M04PlanVersion | None = None
    impact: DependencyImpact | None = None


def _canonical_hash(value: Any) -> str:
    raw = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class M04DependencyService:
    """Loads, invalidates and appends a new immutable TaskPlanVersion."""

    def __init__(
        self,
        store: M04PlanVersionStore,
        guard: M04ExecutionGuardPort,
        manager: M04DependencyManager | None = None,
    ) -> None:
        if store is None or guard is None:
            raise RuntimeContractError("M04 store and current authorization guard are mandatory")
        self.store = store
        self.guard = guard
        self.manager = manager or M04DependencyManager()

    async def apply_change(
        self,
        identity: M04TaskIdentity,
        change: DependencyChange,
        *,
        created_by_actor_ref: str,
    ) -> DependencyServiceOutcome:
        if change.event == ChangeEvent.AUTHORIZATION_REVOKED:
            return DependencyServiceOutcome(
                status="DENY_NEW_READ_AND_EGRESS_NO_PERSIST", persisted=False
            )

        before = await self.guard.assert_current(identity, "TASK_RUN")
        if not before.allowed or before.authorization_epoch != identity.authorization_epoch:
            return DependencyServiceOutcome(
                status="DENIED_CURRENT_AUTHORIZATION", persisted=False
            )

        current = await self.store.load_latest(identity)
        if current is None:
            return DependencyServiceOutcome(status="NO_CURRENT_PLAN", persisted=False)

        graph = PlanGraphSnapshot.from_payload(current.plan_graph_snapshot)
        impact = self.manager.apply_change(graph, change)
        if not impact.changed:
            return DependencyServiceOutcome(
                status="NO_AFFECTED_NODES", persisted=False, impact=impact
            )
        if not impact.persistence_allowed:
            return DependencyServiceOutcome(
                status="HOLD_NO_PERSISTENCE", persisted=False, impact=impact
            )

        after = await self.guard.assert_current(identity, "TASK_RUN")
        if not after.allowed or after.authorization_epoch != identity.authorization_epoch:
            return DependencyServiceOutcome(
                status="AUTHORIZATION_CHANGED_BEFORE_APPEND",
                persisted=False,
                impact=impact,
            )

        graph_payload = impact.graph.to_payload()
        dependency_sha = impact.graph.dependency_sha256()
        version_no = current.version_no + 1
        content_manifest = {
            "task_id": identity.task_id,
            "version_no": version_no,
            "parent_task_plan_version_ref": current.task_plan_version_ref,
            "goal_contract_snapshot": current.goal_contract_snapshot,
            "plan_graph_snapshot": graph_payload,
            "rule_release_ref": current.rule_release_ref,
            "knowledge_release_refs": list(current.knowledge_release_refs),
        }
        new_plan = M04PlanVersion(
            tenant_id=identity.tenant_id,
            subject_person_id=identity.subject_person_id,
            task_id=identity.task_id,
            task_plan_version_ref=str(uuid4()),
            version_no=version_no,
            parent_task_plan_version_ref=current.task_plan_version_ref,
            goal_contract_snapshot=current.goal_contract_snapshot,
            plan_graph_snapshot=graph_payload,
            content_sha256=_canonical_hash(content_manifest),
            dependency_sha256=dependency_sha,
            rule_release_ref=current.rule_release_ref,
            knowledge_release_refs=current.knowledge_release_refs,
            created_by_actor_ref=created_by_actor_ref,
        )
        await self.store.append_version(
            new_plan, expected_parent_ref=current.task_plan_version_ref
        )
        return DependencyServiceOutcome(
            status="PERSISTED_NEW_IMMUTABLE_TASK_PLAN_VERSION",
            persisted=True,
            plan_version=new_plan,
            impact=impact,
        )


class InMemoryM04PlanVersionStore:
    """Test-only store. It is not a substitute for the PostgreSQL Owner repository."""

    def __init__(self) -> None:
        self._plans: dict[tuple[str, str, str], list[M04PlanVersion]] = {}
        self._lock = asyncio.Lock()
        self.read_count = 0
        self.append_count = 0

    def seed(self, plan: M04PlanVersion) -> None:
        key = (plan.tenant_id, plan.subject_person_id, plan.task_id)
        self._plans.setdefault(key, []).append(plan)

    async def load_latest(self, identity: M04TaskIdentity) -> M04PlanVersion | None:
        self.read_count += 1
        key = (identity.tenant_id, identity.subject_person_id, identity.task_id)
        rows = self._plans.get(key, [])
        return rows[-1] if rows else None

    async def append_version(
        self, plan: M04PlanVersion, expected_parent_ref: str
    ) -> None:
        key = (plan.tenant_id, plan.subject_person_id, plan.task_id)
        async with self._lock:
            rows = self._plans.get(key, [])
            latest = rows[-1] if rows else None
            actual_parent = latest.task_plan_version_ref if latest else None
            actual_version = latest.version_no if latest else 0
            if actual_parent != expected_parent_ref:
                raise VersionConflict("TaskPlanVersion parent changed before append")
            if plan.version_no != actual_version + 1:
                raise VersionConflict("TaskPlanVersion version_no is not monotonic")
            if plan.parent_task_plan_version_ref != expected_parent_ref:
                raise VersionConflict("parent reference mismatch")
            rows.append(plan)
            self._plans[key] = rows
            self.append_count += 1
