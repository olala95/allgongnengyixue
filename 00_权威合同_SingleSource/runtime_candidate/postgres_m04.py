"""Gated PostgreSQL persistence adapter for M04 TaskPlanVersion."""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any
from uuid import UUID

from .m04_dependency_manager import M04PlanVersion, M04TaskIdentity, PlanGraphSnapshot, VersionConflict


class RuntimeGateClosed(RuntimeError):
    pass


class M04RuntimeWriteGate:
    def __init__(
        self,
        *,
        environment: str = "DISABLED",
        synthetic_db_name: str | None = None,
        synthetic_ddl_enabled: bool = False,
        m04_cr06_approved: bool = False,
        auth03_approved: bool = False,
        production_release_approved: bool = False,
    ) -> None:
        self.environment = environment
        self.synthetic_db_name = synthetic_db_name
        self.synthetic_ddl_enabled = synthetic_ddl_enabled
        self.m04_cr06_approved = m04_cr06_approved
        self.auth03_approved = auth03_approved
        self.production_release_approved = production_release_approved

    def assert_enabled(self) -> None:
        if not self.m04_cr06_approved:
            raise RuntimeGateClosed("M04-CR-06 is not approved")
        if not self.auth03_approved:
            raise RuntimeGateClosed("AUTH03 compatibility and current authorization are not approved")
        if self.environment == "SYNTHETIC_DEV_SANDBOX_ONLY":
            if (
                not self.synthetic_db_name
                or not re.fullmatch(r"fm_v14_synthetic_[a-z0-9_]+", self.synthetic_db_name)
                or not self.synthetic_ddl_enabled
            ):
                raise RuntimeGateClosed("synthetic PG16 database and explicit DDL gate are required")
            return
        if self.environment == "PRODUCTION":
            if not self.production_release_approved:
                raise RuntimeGateClosed("production release gate is not approved")
            return
        raise RuntimeGateClosed("runtime database access is disabled")


def _json_object(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        value = json.loads(value)
    if not isinstance(value, dict):
        raise RuntimeGateClosed("database JSONB value is not an object")
    return value


def _canonical_sha256(value: Any) -> str:
    raw = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _verify_plan_integrity(plan: M04PlanVersion, expected_parent_ref: str) -> None:
    if plan.parent_task_plan_version_ref != expected_parent_ref:
        raise VersionConflict("TaskPlanVersion parent reference mismatch")
    graph = PlanGraphSnapshot.from_payload(plan.plan_graph_snapshot)
    if graph.dependency_sha256() != plan.dependency_sha256:
        raise RuntimeGateClosed("dependency_sha256 does not match the immutable graph snapshot")
    content_manifest = {
        "task_id": plan.task_id,
        "version_no": plan.version_no,
        "parent_task_plan_version_ref": plan.parent_task_plan_version_ref,
        "goal_contract_snapshot": plan.goal_contract_snapshot,
        "plan_graph_snapshot": plan.plan_graph_snapshot,
        "rule_release_ref": plan.rule_release_ref,
        "knowledge_release_refs": list(plan.knowledge_release_refs),
    }
    if _canonical_sha256(content_manifest) != plan.content_sha256:
        raise RuntimeGateClosed("content_sha256 does not match the immutable plan content")


class PostgresM04PlanVersionStore:
    """Asyncpg-compatible adapter; caller must supply a connection from M04's role."""

    def __init__(self, connection: Any, gate: M04RuntimeWriteGate | None = None) -> None:
        self.connection = connection
        self.gate = gate or M04RuntimeWriteGate()

    async def load_latest(self, identity: M04TaskIdentity) -> M04PlanVersion | None:
        self.gate.assert_enabled()
        allowed = await self.connection.fetchval(
            "SELECT fm_v14.has_scope($1::uuid,$2::uuid,'HEALTH_READ')",
            UUID(identity.tenant_id), UUID(identity.subject_person_id),
        )
        if not allowed:
            raise RuntimeGateClosed("M04 HEALTH_READ scope is not current")
        row = await self.connection.fetchrow(
            """
            SELECT tenant_id, subject_person_id, task_id, task_plan_version_ref,
                   version_no, parent_task_plan_version_ref, goal_contract_snapshot,
                   plan_graph_snapshot, content_sha256, dependency_sha256,
                   rule_release_ref, knowledge_release_refs, created_by_actor_ref
              FROM fm_v14.m04_task_plan_versions
             WHERE tenant_id=$1::uuid AND subject_person_id=$2::uuid AND task_id=$3::uuid
             ORDER BY version_no DESC
             LIMIT 1
            """,
            UUID(identity.tenant_id), UUID(identity.subject_person_id), UUID(identity.task_id),
        )
        if row is None:
            return None
        return M04PlanVersion(
            tenant_id=str(row["tenant_id"]),
            subject_person_id=str(row["subject_person_id"]),
            task_id=str(row["task_id"]),
            task_plan_version_ref=str(row["task_plan_version_ref"]),
            version_no=int(row["version_no"]),
            parent_task_plan_version_ref=(
                str(row["parent_task_plan_version_ref"])
                if row["parent_task_plan_version_ref"] is not None else None
            ),
            goal_contract_snapshot=_json_object(row["goal_contract_snapshot"]),
            plan_graph_snapshot=_json_object(row["plan_graph_snapshot"]),
            content_sha256=str(row["content_sha256"]),
            dependency_sha256=str(row["dependency_sha256"]),
            rule_release_ref=str(row["rule_release_ref"]),
            knowledge_release_refs=tuple(row["knowledge_release_refs"]),
            created_by_actor_ref=str(row["created_by_actor_ref"]),
        )

    async def append_version(
        self,
        plan: M04PlanVersion,
        expected_parent_ref: str,
    ) -> None:
        _verify_plan_integrity(plan, expected_parent_ref)
        self.gate.assert_enabled()
        async with self.connection.transaction():
            allowed = await self.connection.fetchval(
                "SELECT fm_v14.has_scope($1::uuid,$2::uuid,'TASK_RUN')",
                UUID(plan.tenant_id), UUID(plan.subject_person_id),
            )
            if not allowed:
                raise RuntimeGateClosed("M04 TASK_RUN scope is not current")

            task = await self.connection.fetchrow(
                """
                SELECT task_id
                  FROM fm_v14.m04_tasks
                 WHERE tenant_id=$1::uuid AND subject_person_id=$2::uuid AND task_id=$3::uuid
                 FOR UPDATE
                """,
                UUID(plan.tenant_id), UUID(plan.subject_person_id), UUID(plan.task_id),
            )
            if task is None:
                raise VersionConflict("M04 task does not exist for this tenant and subject")

            latest = await self.connection.fetchrow(
                """
                SELECT task_plan_version_ref, version_no
                  FROM fm_v14.m04_task_plan_versions
                 WHERE tenant_id=$1::uuid AND subject_person_id=$2::uuid AND task_id=$3::uuid
                 ORDER BY version_no DESC
                 LIMIT 1
                """,
                UUID(plan.tenant_id), UUID(plan.subject_person_id), UUID(plan.task_id),
            )
            actual_parent = str(latest["task_plan_version_ref"]) if latest else None
            actual_version = int(latest["version_no"]) if latest else 0
            if actual_parent != expected_parent_ref:
                raise VersionConflict("TaskPlanVersion parent changed before append")
            if plan.version_no != actual_version + 1:
                raise VersionConflict("TaskPlanVersion version_no is not monotonic")
            if plan.parent_task_plan_version_ref != expected_parent_ref:
                raise VersionConflict("TaskPlanVersion parent reference mismatch")

            await self.connection.execute(
                """
                INSERT INTO fm_v14.m04_task_plan_versions (
                    tenant_id, subject_person_id, task_id, task_plan_version_ref,
                    version_no, parent_task_plan_version_ref, goal_contract_snapshot,
                    plan_graph_snapshot, content_sha256, dependency_sha256,
                    rule_release_ref, knowledge_release_refs, created_by_actor_ref
                ) VALUES (
                    $1::uuid, $2::uuid, $3::uuid, $4::uuid, $5, $6::uuid,
                    $7::jsonb, $8::jsonb, $9, $10, $11, $12::text[], $13
                )
                """,
                UUID(plan.tenant_id), UUID(plan.subject_person_id), UUID(plan.task_id),
                UUID(plan.task_plan_version_ref), plan.version_no,
                UUID(expected_parent_ref), json.dumps(plan.goal_contract_snapshot, ensure_ascii=False),
                json.dumps(plan.plan_graph_snapshot, ensure_ascii=False), plan.content_sha256,
                plan.dependency_sha256, plan.rule_release_ref,
                list(plan.knowledge_release_refs), plan.created_by_actor_ref,
            )
