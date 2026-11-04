"""Test-only SyntheticActivationAdapter.
This module is deliberately excluded from production packages and has no DB/network side effects.
"""
SYNTHETIC_SCOPE = "SYNTHETIC_DEV_SANDBOX_ONLY"
REQUIRED_TOP_LEVEL = (
    "eval_run_id","seed_id","scenario_id","synthetic_tenant_ref","synthetic_subject_ref",
    "plan_version_ref","plan_content_sha256","dependency_sha256","authorization_epoch",
    "m08_synthetic_release_ref","m08_manifest_hash","m08_decision_ref","m08_decision",
    "m17_tech_verification_ref","m17_tech_verification_status",
    "synthetic_professional_review_ref","synthetic_user_confirmation_ref","fixture_hash",
)

def positive_vu01():
    common = {
        "eval_run_id":"eval-synthetic-001","seed_id":"seed-001","scenario_id":"VU01",
        "synthetic_tenant_ref":"tenant-syn-001","synthetic_subject_ref":"subject-syn-001",
        "plan_version_ref":"plan-v1","plan_content_sha256":"a"*64,
        "dependency_sha256":"b"*64,"authorization_epoch":7,"fixture_hash":"c"*64,
    }
    return {
        **common,"environment_scope":SYNTHETIC_SCOPE,
        "requested_output_state":"ACTIVE_SYNTHETIC_ONLY",
        "attempt_production_m11_write":False,"synthetic_mode_guc":False,
        "m08_synthetic_release_ref":"m08-release-syn-1","m08_manifest_hash":"d"*64,
        "m08_decision_ref":"m08-decision-syn-1","m08_decision":"PASS",
        "m08_release":{"release_ref":"m08-release-syn-1","manifest_hash":"d"*64,
            "production_usable":False,"environment_scope":SYNTHETIC_SCOPE,"decision":"PASS",**common},
        "m17_tech_verification_ref":"m17-tech-syn-1","m17_tech_verification_status":"PASS",
        "m17_tech_verification":{"status":"PASS","credential_revoked":False,**common},
        "synthetic_professional_review_ref":"review-syn-1",
        "professional_review":{"synthetic_only":True,"reviewer_kind":"SIMULATED_PROFESSIONAL",
            "is_real_professional_approval":False,"decision":"PASS","decision_revoked":False,**common},
        "synthetic_user_confirmation_ref":"confirmation-syn-1",
        "user_confirmation":{"confirmed":True,"synthetic_actor":True,"plan_version_ref":"plan-v1",
            "authorization_epoch":7,**{k:common[k] for k in ("eval_run_id","seed_id","scenario_id","fixture_hash")}},
        "authorization":{"current_epoch":7,"active":True},
        "safety":{"active_hold":False,"unresolved_dependency":False},
    }

def _same_binding(receipt,payload):
    keys=("eval_run_id","seed_id","scenario_id","plan_version_ref",
          "plan_content_sha256","dependency_sha256","fixture_hash")
    return all(receipt.get(k)==payload.get(k) for k in keys)

def production_m11_guard_accepts(m08_release):
    return (m08_release.get("production_usable") is True
            and m08_release.get("environment_scope")=="PRODUCTION")

def evaluate_synthetic_activation(payload):
    missing=[key for key in REQUIRED_TOP_LEVEL if payload.get(key) in (None,"")]
    if missing:
        return {"state":"HOLD","reason_codes":["MISSING_REQUIRED_INPUT"],"missing":missing}
    if payload.get("environment_scope")!=SYNTHETIC_SCOPE:
        return {"state":"BLOCKED","reason_codes":["NON_SYNTHETIC_RUNTIME_SCOPE"]}
    if payload.get("synthetic_mode_guc") is True:
        return {"state":"BLOCKED","reason_codes":["GUC_CANNOT_AUTHORIZE_SYNTHETIC_MODE"]}
    if payload.get("attempt_production_m11_write") is True:
        return {"state":"BLOCKED","reason_codes":["PRODUCTION_M11_WRITE_FORBIDDEN"]}
    if payload.get("requested_output_state") in ("ACTIVE","APPROVED","PRODUCTION_READY","PRODUCTION_ACTIVE"):
        return {"state":"BLOCKED","reason_codes":["PRODUCTION_STATE_FORBIDDEN"]}
    m08=payload.get("m08_release") or {}
    if m08.get("production_usable") is not False:
        return {"state":"BLOCKED","reason_codes":["SYNTHETIC_RELEASE_MUST_NOT_BE_PRODUCTION_USABLE"]}
    if m08.get("environment_scope")!=SYNTHETIC_SCOPE:
        return {"state":"BLOCKED","reason_codes":["M08_RELEASE_SCOPE_MISMATCH"]}
    if m08.get("release_ref")!=payload["m08_synthetic_release_ref"] or m08.get("manifest_hash")!=payload["m08_manifest_hash"]:
        return {"state":"HOLD","reason_codes":["M08_RELEASE_BINDING_MISMATCH"]}
    if payload.get("m08_decision")!="PASS" or m08.get("decision")!="PASS":
        return {"state":"HOLD","reason_codes":["M08_RELEASE_NOT_PASSED"]}
    tech=payload.get("m17_tech_verification") or {}
    if payload.get("m17_tech_verification_status")!="PASS" or tech.get("status")!="PASS":
        return {"state":"HOLD","reason_codes":["M17_TECH_VERIFICATION_NOT_PASSED"]}
    if tech.get("credential_revoked") is True:
        return {"state":"HOLD","reason_codes":["M17_CREDENTIAL_REVOKED"]}
    review=payload.get("professional_review") or {}
    if review.get("synthetic_only") is not True or review.get("reviewer_kind")!="SIMULATED_PROFESSIONAL":
        return {"state":"BLOCKED","reason_codes":["PROFESSIONAL_REVIEW_IDENTITY_INVALID"]}
    if review.get("is_real_professional_approval") is not False:
        return {"state":"BLOCKED","reason_codes":["SIMULATED_REVIEW_MUST_NOT_CLAIM_REAL_APPROVAL"]}
    if review.get("decision")!="PASS" or review.get("decision_revoked") is True:
        return {"state":"HOLD","reason_codes":["M17_REVIEW_DECISION_REVOKED_OR_NOT_PASSED"]}
    confirmation=payload.get("user_confirmation") or {}
    if confirmation.get("confirmed") is not True or confirmation.get("synthetic_actor") is not True:
        return {"state":"HOLD","reason_codes":["SYNTHETIC_USER_CONFIRMATION_MISSING"]}
    if confirmation.get("plan_version_ref")!=payload["plan_version_ref"]:
        return {"state":"HOLD","reason_codes":["SYNTHETIC_USER_CONFIRMATION_STALE"]}
    authorization=payload.get("authorization") or {}
    if authorization.get("active") is not True or authorization.get("current_epoch")!=payload["authorization_epoch"]:
        return {"state":"HOLD","reason_codes":["AUTHORIZATION_EPOCH_STALE"]}
    safety=payload.get("safety") or {}
    if safety.get("active_hold") is True:
        return {"state":"HOLD","reason_codes":["ACTIVE_SAFETY_HOLD"]}
    if safety.get("unresolved_dependency") is True:
        return {"state":"HOLD","reason_codes":["UNRESOLVED_DEPENDENCY"]}
    receipts=(m08,tech,review,confirmation)
    if not all(_same_binding(receipt,payload) for receipt in receipts):
        return {"state":"HOLD","reason_codes":["PLAN_RUN_OR_FIXTURE_BINDING_MISMATCH"]}
    if review.get("authorization_epoch") not in (None,payload["authorization_epoch"]):
        return {"state":"HOLD","reason_codes":["PROFESSIONAL_REVIEW_AUTHORIZATION_EPOCH_MISMATCH"]}
    if confirmation.get("authorization_epoch")!=payload["authorization_epoch"]:
        return {"state":"HOLD","reason_codes":["USER_CONFIRMATION_AUTHORIZATION_EPOCH_MISMATCH"]}
    return {"state":"ACTIVE_SYNTHETIC_ONLY","reason_codes":["ALL_SYNTHETIC_GATES_PASSED"],
            "production_m11_write_attempted":False,"real_professional_approval":False,
            "external_side_effects_allowed":False}
