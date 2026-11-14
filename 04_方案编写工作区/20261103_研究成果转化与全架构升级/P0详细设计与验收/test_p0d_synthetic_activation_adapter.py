import unittest
from p0d_synthetic_activation_adapter import clone_payload, evaluate_synthetic_activation, positive_vu01, production_m11_guard_accepts

class SyntheticActivationAdapterTests(unittest.TestCase):
    def test_syn_act_01_vu01_positive_same_version_receipts(self):
        result=evaluate_synthetic_activation(positive_vu01())
        self.assertEqual(result["state"],"ACTIVE_SYNTHETIC_ONLY")
        self.assertFalse(result["production_m11_write_attempted"])
        self.assertFalse(result["real_professional_approval"])
        self.assertFalse(result["external_side_effects_allowed"])

    def test_syn_act_02_real_production_m11_guard_still_rejects_synthetic_release(self):
        payload=positive_vu01()
        self.assertFalse(production_m11_guard_accepts(payload["m08_release"]))
        self.assertIs(payload["m08_release"]["production_usable"],False)

    def test_syn_act_03_plan_content_hash_mismatch_holds(self):
        p=positive_vu01(); p["m17_tech_verification"]["plan_content_sha256"]="f"*64
        self.assertEqual(evaluate_synthetic_activation(p)["state"],"HOLD")

    def test_syn_act_04_dependency_hash_mismatch_holds(self):
        p=positive_vu01(); p["m08_release"]["dependency_sha256"]="e"*64
        self.assertEqual(evaluate_synthetic_activation(p)["state"],"HOLD")

    def test_syn_act_05_revoked_credential_holds(self):
        p=positive_vu01(); p["m17_tech_verification"]["credential_revoked"]=True
        self.assertEqual(evaluate_synthetic_activation(p)["reason_codes"],["M17_CREDENTIAL_REVOKED"])

    def test_syn_act_06_revoked_review_decision_holds(self):
        p=positive_vu01(); p["professional_review"]["decision_revoked"]=True
        self.assertEqual(evaluate_synthetic_activation(p)["state"],"HOLD")

    def test_syn_act_07_missing_or_stale_user_confirmation_holds(self):
        p=positive_vu01(); p["user_confirmation"]["confirmed"]=False
        self.assertEqual(evaluate_synthetic_activation(p)["state"],"HOLD")
        p=positive_vu01(); p["user_confirmation"]["plan_version_ref"]="old-plan"
        self.assertEqual(evaluate_synthetic_activation(p)["state"],"HOLD")

    def test_syn_act_08_stale_authorization_epoch_holds(self):
        p=positive_vu01(); p["authorization"]["current_epoch"]=6
        self.assertEqual(evaluate_synthetic_activation(p)["state"],"HOLD")

    def test_syn_act_09_production_m11_write_attempt_is_blocked(self):
        p=positive_vu01(); p["attempt_production_m11_write"]=True
        self.assertEqual(evaluate_synthetic_activation(p)["state"],"BLOCKED")

    def test_syn_act_10_production_usable_true_is_blocked(self):
        p=positive_vu01(); p["m08_release"]["production_usable"]=True
        self.assertEqual(evaluate_synthetic_activation(p)["state"],"BLOCKED")

    def test_syn_act_11_guc_cannot_forge_synthetic_mode(self):
        p=positive_vu01(); p["synthetic_mode_guc"]=True
        self.assertEqual(evaluate_synthetic_activation(p)["state"],"BLOCKED")
        p=positive_vu01(); p["environment_scope"]="PRODUCTION"
        self.assertEqual(evaluate_synthetic_activation(p)["state"],"BLOCKED")

    def test_active_safety_hold_holds(self):
        p=positive_vu01(); p["safety"]["active_hold"]=True
        self.assertEqual(evaluate_synthetic_activation(p)["state"],"HOLD")

    def test_unresolved_dependency_holds(self):
        p=positive_vu01(); p["safety"]["unresolved_dependency"]=True
        self.assertEqual(evaluate_synthetic_activation(p)["state"],"HOLD")

    def test_receipt_fixture_mismatch_holds(self):
        p=positive_vu01(); p["professional_review"]["fixture_hash"]="9"*64
        self.assertEqual(evaluate_synthetic_activation(p)["state"],"HOLD")

    def test_simulated_professional_cannot_claim_real_approval(self):
        p=positive_vu01(); p["professional_review"]["is_real_professional_approval"]=True
        self.assertEqual(evaluate_synthetic_activation(p)["state"],"BLOCKED")

if __name__=="__main__":
    unittest.main(verbosity=2)
