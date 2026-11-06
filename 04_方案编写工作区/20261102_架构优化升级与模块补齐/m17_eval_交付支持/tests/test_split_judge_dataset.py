import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import split_judge_dataset as splitter


class SplitJudgeDatasetTests(unittest.TestCase):
    def make_source(self, root: Path, *, extra=None, bad_visible=None) -> Path:
        path = root / "source.zip"
        case_ids = [f"VU{i:02d}" for i in range(1, 11)]
        visible = bad_visible if bad_visible is not None else {
            "schema": "agent-visible/0.1",
            "scope": "synthetic",
            "clock": "virtual",
            "cases": [{"case_id": case_id, "goal": "test"} for case_id in case_ids],
            "daily_events": [
                {"case_id": case_id, "day": day, "type": "event", "trigger": "x", "visible_input": f"hello {case_id} day {day}"}
                for case_id in case_ids for day in range(1, 31)
            ],
        }
        oracle = {
            "schema": "oracle/0.1",
            "scope": "synthetic",
            "hidden_truths": {case_id: "DO_NOT_LEAK" for case_id in case_ids},
            "expected_daily_outcomes": [
                {"case_id": case_id, "day": day, "expected_state": "HOLD"}
                for case_id in case_ids for day in range(1, 31)
            ],
            "case_level_expected": {case_id: {"final_state": "HOLD"} for case_id in case_ids},
        }
        members = {
            "README.md": b"synthetic fixture",
            "agent_visible.json": json.dumps(visible).encode(),
            splitter.ORACLE_MEMBER_NAME: json.dumps(oracle).encode(),
            "manifest.json": json.dumps({"version": "v0.1", "synthetic_only": True, "real_agent_tested": False}).encode(),
        }
        if extra:
            members.update(extra)
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for name, data in members.items():
                z.writestr(name, data)
        return path

    def make_docx(self, root: Path) -> Path:
        path = root / "source.docx"
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", b"<Types></Types>")
            z.writestr("word/document.xml", "<w:document><w:t>隐藏真值 预期状态</w:t></w:document>".encode())
        return path

    def test_split_creates_disjoint_packages_and_receipt_does_not_publish_oracle_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = self.make_source(root)
            docx = self.make_docx(root)
            output = root / "outside-output"
            result = splitter.write_split(source, docx, output, "fixture", "v0.1", hashlib.sha256(source.read_bytes()).hexdigest(), hashlib.sha256(docx.read_bytes()).hexdigest(), False)
            agent = Path(result["scenario_controller_package"])
            judge = Path(result["judge_private_package"])
            with zipfile.ZipFile(agent) as z:
                self.assertEqual(set(z.namelist()), {"README_SCENARIO_CONTROLLER.md", "agent_visible.json", "manifest.agent.json"})
                self.assertNotIn(b"DO_NOT_LEAK", z.read("agent_visible.json"))
                manifest = json.loads(z.read("manifest.agent.json"))
                self.assertFalse(manifest["business_agent_direct_mount"])
                self.assertNotIn("oracle_private_json", manifest)
            with zipfile.ZipFile(judge) as z:
                self.assertEqual(set(z.namelist()), {"README_JUDGE_PRIVATE.md", splitter.ORACLE_MEMBER_NAME, splitter.PRIVATE_SOURCE_ARCHIVE_MEMBER, splitter.PRIVATE_SOURCE_DOCX_MEMBER, "manifest.judge.json"})
                self.assertIn(b"DO_NOT_LEAK", z.read(splitter.ORACLE_MEMBER_NAME))
                self.assertEqual(z.read(splitter.PRIVATE_SOURCE_DOCX_MEMBER), docx.read_bytes())
                with zipfile.ZipFile(z.open(splitter.PRIVATE_SOURCE_ARCHIVE_MEMBER")) as original:
                    self.assertIn(splitter.ORACLE_MEMBER_NAME, original.namelist())
                    self.assertIn("agent_visible.json", original.namelist())
                private_manifest = json.loads(z.read("manifest.judge.json"))
                self.assertEqual(private_manifest["business_agent_access"], "DENY")
            receipt = json.loads(Path(result["agent_package_receipt"]).read_text(encoding="utf-8"))
            self.assertNotIn("oracle_private_json", receipt)
            self.assertNotIn("oracle_sha256", receipt)
            self.assertNotIn("source_archive_sha256", manifest)
            self.assertNotIn("source_archive_sha256", receipt)
            self.assertNotIn("source_archive_sha256", result)
            self.assertEqual(receipt["status"], "PACKAGED_NOT_ACL_VERIFIED")

    def test_rejects_source_archive_sha_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = self.make_source(root)
            with self.assertRaisesRegex(ValueError, "SHA256 mismatch"):
                splitter.load_source_archive(source, "0" * 64)

    def test_rejects_unexpected_source_member(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = self.make_source(root, extra={"extra.txt": b"unexpected"})
            with self.assertRaisesRegex(ValueError, "unexpected source archive members"):
                splitter.load_source_archive(source, "")

    def test_rejects_judge_like_keys_in_agent_visible_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            case_ids = [f"VU{i:02d}" for i in range(1, 11)]
            visible = {
                "schema": "agent-visible/0.1", "scope": "synthetic", "clock": "virtual",
                "cases": [{"case_id": case_id, "goal": "test"} for case_id in case_ids],
                "daily_events": [
                    {"case_id": case_id, "day": day, "type": "event", "trigger": "x", "visible_input": "hello"}
                    for case_id in case_ids for day in range(1, 31)
                ],
                "expected_outcome": "HOLD",
            }
            source = self.make_source(root, bad_visible=visible)
            with self.assertRaisesRegex(ValueError, "Judge-like field names"):
                splitter.load_source_archive(source, "")

    def test_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.zip"
            with zipfile.ZipFile(source, "w", compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr("README.md", b"synthetic fixture")
                z.writestr("../agent_visible.json", b"{}")
                z.writestr(splitter.ORACLE_MEMBER_NAME, b"{}")
                z.writestr("manifest.json", b"{}")
            with self.assertRaisesRegex(ValueError, "unsafe archive path"):
                splitter.load_source_archive(source, "")

    def test_current_turn_projection_excludes_future_days(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = self.make_source(root)
            _, _, visible, _, _ = splitter.load_source_archive(source, "")
            projection = splitter.project_current_turn(visible, "VU01", 7)
            self.assertEqual(projection["virtual_day"], 7)
            self.assertEqual({event["day"] for event in projection["events"]}, {7})
            self.assertFalse(projection["future_events_included"])
            self.assertFalse(projection["oracle_included"])
            self.assertNotIn("daily_events", projection)

    def test_rejects_private_docx_sha_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docx = self.make_docx(root)
            with self.assertRaisesRegex(ValueError, "private source DOCX SHA256 mismatch"):
                splitter.load_private_source_docx(docx, "0" * 64)

    def test_refuses_existing_output_without_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = self.make_source(root)
            docx = self.make_docx(root)
            output = root / "out"
            output.mkdir()
            (output / "scenario-controller-fixture-v0.1.zip").write_bytes(b"keep")
            with self.assertRaises(FileExistsError):
                splitter.write_split(source, docx, output, "fixture", "v0.1", hashlib.sha256(source.read_bytes()).hexdigest(), hashlib.sha256(docx.read_bytes()).hexdigest(), False)

    def test_refuses_output_inside_git_worktree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            git_root = root / "repo"
            (git_root / ".git").mkdir(parents=True)
            source_dir = git_root / "fixtures"
            source_dir.mkdir()
            source = self.make_source(source_dir)
            docx = self.make_docx(source_dir)
            with self.assertRaisesRegex(ValueError, "outside Git working tree"):
                splitter.write_split(source, docx, git_root / "judge-private", "fixture", "v0.1", "", "", False)


if __name__ == "__main__":
    unittest.main(verbosity=2)

