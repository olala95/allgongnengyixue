"""Typed, fail-closed M03 ReadPort and M07 CalculationPort adapters."""
from __future__ import annotations

from dataclasses import dataclass
import json
from datetime import datetime, timezone
from typing import Any, Mapping, Protocol

from core_schemas import (
    M03PersonProfileProjection,
    M03TrendRequest,
    M03TrendSummary,
    M07CalculationReceipt,
    M07CalculationRequest,
)


class OwnerPortError(RuntimeError):
    pass


class PortNotRegistered(OwnerPortError):
    pass


class AuthorizationDenied(OwnerPortError):
    pass


class PortContractViolation(OwnerPortError):
    pass


@dataclass(frozen=True)
class PortBinding:
    owner: str
    port_ref: str
    request_contract_ref: str
    response_contract_ref: str
    release_ref: str
    approval_status: str = "NOT_REGISTERED"
    enabled: bool = False

    def require_enabled(self, expected_owner: str) -> None:
        if self.owner != expected_owner:
            raise PortNotRegistered("Port owner does not match the required module")
        if (
            not self.port_ref
            or not self.request_contract_ref
            or not self.response_contract_ref
            or not self.release_ref
            or self.approval_status != "APPROVED"
            or self.enabled is not True
        ):
            raise PortNotRegistered(
                f"{expected_owner} Owner Port binding is absent or not approved"
            )


@dataclass(frozen=True)
class AuthorizationContext:
    tenant_id: str
    subject_person_id: str
    subject_ref: str
    purpose: str
    authorization_epoch: int


@dataclass(frozen=True)
class AuthorizationGuardReceipt:
    allowed: bool
    authorization_epoch: int
    guard_receipt_ref: str


class AuthorizationGuardPort(Protocol):
    async def assert_current(
        self,
        context: AuthorizationContext,
        *,
        action: str,
        resource: str,
    ) -> AuthorizationGuardReceipt: ...


class OwnerPortTransport(Protocol):
    async def invoke(
        self,
        *,
        port_ref: str,
        request: Mapping[str, Any],
        authorization: AuthorizationContext,
    ) -> Mapping[str, Any]: ...


async def _authorize(
    guard: AuthorizationGuardPort,
    context: AuthorizationContext,
    *,
    action: str,
    resource: str,
) -> AuthorizationGuardReceipt:
    if guard is None:
        raise PortNotRegistered("current AUTH03/AUTH04 Guard Port is mandatory")
    receipt = await guard.assert_current(
        context, action=action, resource=resource
    )
    if (
        not receipt.allowed
        or receipt.authorization_epoch != context.authorization_epoch
        or not receipt.guard_receipt_ref
    ):
        raise AuthorizationDenied("current authorization is absent, stale or revoked")
    return receipt


def _as_datetime(value: Any) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    else:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise PortContractViolation("timestamps must include an explicit timezone")
    return parsed


class M03ReadPortAdapter:
    """Read-only M03 adapter; no M02/M03 writes and no PHI cache."""

    def __init__(
        self,
        *,
        transport: OwnerPortTransport,
        guard: AuthorizationGuardPort,
        profile_binding: PortBinding | None,
        trend_binding: PortBinding | None,
    ) -> None:
        self.transport = transport
        self.guard = guard
        self.profile_binding = profile_binding
        self.trend_binding = trend_binding

    async def read_profile(
        self,
        query: Mapping[str, Any],
        context: AuthorizationContext,
    ) -> M03PersonProfileProjection:
        if self.profile_binding is None:
            raise PortNotRegistered("M03 profile ReadPort has not been registered")
        self.profile_binding.require_enabled("M03")
        required = {
            "tenant_id", "subject_ref", "purpose", "as_of",
            "known_at", "requested_field_codes",
        }
        if set(query) != required:
            raise PortContractViolation("profile query must match the approved minimal request envelope")
        if (
            str(query["tenant_id"]) != context.tenant_id
            or str(query["subject_ref"]) != context.subject_ref
            or str(query["purpose"]) != context.purpose
        ):
            raise AuthorizationDenied("profile query identity or purpose mismatch")
        if not isinstance(query["requested_field_codes"], (list, tuple)):
            raise PortContractViolation("requested_field_codes must be a finite list")

        guard_receipt = await _authorize(
            self.guard, context, action="HEALTH_READ", resource="M03_PROFILE_PROJECTION"
        )
        payload = dict(query)
        payload["authorization_epoch"] = context.authorization_epoch
        payload["guard_receipt_ref"] = guard_receipt.guard_receipt_ref
        raw = await self.transport.invoke(
            port_ref=self.profile_binding.port_ref,
            request=payload,
            authorization=context,
        )
        try:
            projection = M03PersonProfileProjection.model_validate_json(json.dumps(raw, ensure_ascii=False))
        except Exception as exc:
            raise PortContractViolation("M03 profile response violates its canonical contract") from exc

        if (
            str(projection.tenant_id) != context.tenant_id
            or projection.subject_ref.value != context.subject_ref
            or str(projection.purpose) != context.purpose
            or projection.authorization_epoch != context.authorization_epoch
            or projection.guard_receipt_ref != guard_receipt.guard_receipt_ref
            or projection.mapping_release_ref != self.profile_binding.release_ref
            or projection.writable is not False
            or projection.rebuildable is not True
        ):
            raise PortContractViolation("M03 profile response identity, version or read-only boundary mismatch")
        requested_as_of = _as_datetime(query["as_of"])
        requested_known_at = _as_datetime(query["known_at"])
        if projection.as_of != requested_as_of or projection.known_at > requested_known_at:
            raise PortContractViolation("M03 projection violates requested bitemporal boundary")
        if projection.expires_at <= datetime.now(timezone.utc):
            raise PortContractViolation("M03 projection has expired")
        post_guard = await _authorize(
            self.guard, context, action="HEALTH_READ", resource="M03_PROFILE_PROJECTION"
        )
        if post_guard.authorization_epoch != guard_receipt.authorization_epoch:
            raise AuthorizationDenied("authorization changed while M03 profile read was in flight")
        return projection

    async def read_trend(
        self,
        request: M03TrendRequest,
        context: AuthorizationContext,
    ) -> M03TrendSummary:
        if self.trend_binding is None:
            raise PortNotRegistered("M03 trend ReadPort has not been registered")
        self.trend_binding.require_enabled("M03")
        if (
            request.subject_ref.value != context.subject_ref
            or str(request.purpose) != context.purpose
        ):
            raise AuthorizationDenied("trend request identity or purpose mismatch")

        guard_receipt = await _authorize(
            self.guard, context, action="HEALTH_READ", resource="M03_TREND_SUMMARY"
        )
        payload = request.model_dump(mode="json")
        payload["authorization_epoch"] = context.authorization_epoch
        payload["guard_receipt_ref"] = guard_receipt.guard_receipt_ref
        raw = await self.transport.invoke(
            port_ref=self.trend_binding.port_ref,
            request=payload,
            authorization=context,
        )
        try:
            summary = M03TrendSummary.model_validate_json(json.dumps(raw, ensure_ascii=False))
        except Exception as exc:
            raise PortContractViolation("M03 trend response violates its canonical contract") from exc
        if (
            summary.subject_ref.value != context.subject_ref
            or str(summary.purpose) != context.purpose
            or summary.authorization_epoch != context.authorization_epoch
            or str(summary.m02_read_receipt_ref) != str(request.m02_read_receipt_ref)
            or summary.as_of != request.as_of
            or summary.known_at > request.known_at
            or summary.causal_inference is not False
            or summary.action_authorization is not False
        ):
            raise PortContractViolation("M03 trend response is not bound to the authorized request")
        post_guard = await _authorize(
            self.guard, context, action="HEALTH_READ", resource="M03_TREND_SUMMARY"
        )
        if post_guard.authorization_epoch != guard_receipt.authorization_epoch:
            raise AuthorizationDenied("authorization changed while M03 trend read was in flight")
        return summary


class M07CalculationPortAdapter:
    """Calls M07's registered calculator and returns its receipt; never writes M02 facts."""

    def __init__(
        self,
        *,
        transport: OwnerPortTransport,
        guard: AuthorizationGuardPort,
        binding: PortBinding | None,
    ) -> None:
        self.transport = transport
        self.guard = guard
        self.binding = binding

    async def calculate(
        self,
        request: M07CalculationRequest,
        context: AuthorizationContext,
    ) -> M07CalculationReceipt:
        if self.binding is None:
            raise PortNotRegistered("M07 CalculationPort has not been registered")
        self.binding.require_enabled("M07")
        if (
            str(request.tenant_id) != context.tenant_id
            or str(request.subject_person_id) != context.subject_person_id
            or str(request.purpose) != context.purpose
        ):
            raise AuthorizationDenied("M07 request identity or purpose mismatch")

        guard_receipt = await _authorize(
            self.guard,
            context,
            action="CALCULATE",
            resource=f"M07_CALCULATION:{request.operator_code}",
        )
        payload = request.model_dump(mode="json")
        raw = await self.transport.invoke(
            port_ref=self.binding.port_ref,
            request=payload,
            authorization=context,
        )
        try:
            receipt = M07CalculationReceipt.model_validate_json(json.dumps(raw, ensure_ascii=False))
        except Exception as exc:
            raise PortContractViolation("M07 response violates M07CalculationReceipt") from exc

        if (
            str(receipt.tenant_id) != context.tenant_id
            or str(receipt.subject_person_id) != context.subject_person_id
            or str(receipt.operator_code) != str(request.operator_code)
            or str(receipt.operator_release_ref) != str(request.operator_release_ref)
            or receipt.input_sha256 != request.canonical_input_sha256
            or set(receipt.fact_version_refs) != set(request.fact_version_refs)
            or len(receipt.fact_version_refs) != len(request.fact_version_refs)
        ):
            raise PortContractViolation("M07 receipt is not bound to the exact request and fact versions")
        if receipt.status == "PASS" and receipt.result_decimal is None:
            raise PortContractViolation("M07 PASS receipt must contain an exact decimal result")
        if receipt.status != "PASS" and receipt.result_decimal is not None:
            raise PortContractViolation("blocked M07 calculation cannot return a numeric result")
        post_guard = await _authorize(
            self.guard,
            context,
            action="CALCULATE",
            resource=f"M07_CALCULATION:{request.operator_code}",
        )
        if post_guard.authorization_epoch != guard_receipt.authorization_epoch:
            raise AuthorizationDenied("authorization changed while M07 calculation was in flight")
        return receipt
