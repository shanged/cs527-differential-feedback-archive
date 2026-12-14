import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from differential_feedback.study_collection import collect_study
from differential_feedback.study_preparation import prepare_study_manifest
from tests.test_study_collection import fixture, promote_fixture_to_v2, ISSUE_ID, ROOT


class StudyPreparationTests(unittest.TestCase):
    def test_fresh_checkout_preview_reports_missing_generation_without_writing(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            (root / "config/studies").mkdir(parents=True)
            (root / "runs").mkdir()
            shutil.copyfile(ROOT / "config/approved_issues.json",
                            root / "config/approved_issues.json")
            plan = root / "config/studies/fresh_study.plan.json"
            plan.write_text(json.dumps({"version": 1, "study_id": "fresh_study",
                                        "validation_profile": "v2",
                                        "instance_ids": ["pytest-dev__pytest-7432"]}),
                            encoding="utf-8")
            prepared = prepare_study_manifest(root, plan)
            self.assertEqual(prepared["missing"], [
                {"instance_id": "pytest-dev__pytest-7432", "arm": "baseline",
                 "stage": "generation"},
                {"instance_id": "pytest-dev__pytest-7432", "arm": "differential",
                 "stage": "generation"}])
            self.assertFalse((root / "runs/generation").exists())

    def test_v3_plan_previews_missing_arms_without_reusing_v2_declaration(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            (root / "config/studies").mkdir(parents=True)
            (root / "runs").mkdir()
            shutil.copyfile(ROOT / "config/approved_issues.json",
                            root / "config/approved_issues.json")
            issue_id = "pytest-dev__pytest-7432"
            for profile in ("v2", "v3"):
                plan = root / f"config/studies/{profile}_study.plan.json"
                plan.write_text(json.dumps({"version": 1, "study_id": f"{profile}_study",
                                            "validation_profile": profile,
                                            "instance_ids": [issue_id]}), encoding="utf-8")
            prepared = prepare_study_manifest(root, root / "config/studies/v3_study.plan.json")
            self.assertEqual(prepared["missing"], [
                {"instance_id": issue_id, "arm": "baseline", "stage": "generation"},
                {"instance_id": issue_id, "arm": "differential", "stage": "generation"}])

    def _named_results(self, root: Path) -> None:
        for arm in ("baseline", "differential"):
            (root / f"runs/results/{arm}.jsonl").rename(
                root / f"runs/results/{ISSUE_ID}-{arm}.jsonl")

    def _plan(self, root: Path) -> Path:
        path = root / "config/studies/mock_study.plan.json"
        path.write_text(json.dumps({"version": 1, "study_id": "mock_study",
                                    "validation_profile": "v1",
                                    "instance_ids": [ISSUE_ID]}), encoding="utf-8")
        return path

    def test_builds_first_run_manifest_and_collects_without_api(self):
        import differential_feedback.cli as cli

        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            fixture(root)
            self._named_results(root)
            plan = self._plan(root)
            preview = prepare_study_manifest(root, plan)
            self.assertTrue(preview["ready"])
            self.assertEqual(preview["missing"], [])
            with patch.object(cli, "__file__", str(root / "src/differential_feedback/cli.py")), \
                 patch.object(cli, "post_once") as send, \
                 patch.object(sys, "argv", ["diff-feedback", "prepare-study", str(plan),
                                           "--write"]), \
                 io.StringIO() as output, redirect_stdout(output):
                cli.main()
                reported = json.loads(output.getvalue())
            self.assertTrue(reported["manifest_written"])
            self.assertEqual(reported["api_requests_sent"], 0)
            send.assert_not_called()
            collected = collect_study(root, Path(reported["manifest_path"]))
            self.assertFalse(collected["summary"]["comparison_complete"])

    def test_missing_result_and_duplicate_issue_are_not_silently_filled(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            fixture(root)
            self._named_results(root)
            plan = self._plan(root)
            (root / f"runs/results/{ISSUE_ID}-differential.jsonl").unlink()
            preview = prepare_study_manifest(root, plan)
            self.assertFalse(preview["ready"])
            self.assertIsNone(preview["manifest"])
            self.assertEqual(preview["missing"], [{"instance_id": ISSUE_ID,
                                                    "arm": "differential",
                                                    "stage": "finalize-one"}])
            plan.write_text(json.dumps({"version": 1, "study_id": "mock_study",
                                        "validation_profile": "v1",
                                        "instance_ids": [ISSUE_ID, ISSUE_ID]}),
                            encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid declared study plan"):
                prepare_study_manifest(root, plan)

    def test_same_issue_and_profile_cannot_be_reused_under_new_study_id(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            fixture(root)
            plan = self._plan(root)
            other = root / "config/studies/other_study.plan.json"
            other.write_text(json.dumps({"version": 1, "study_id": "other_study",
                                         "validation_profile": "v1",
                                         "instance_ids": [ISSUE_ID]}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "already declared"):
                prepare_study_manifest(root, plan)

    def test_v2_preparation_rejects_context_mismatch_before_manifest(self):
        from hashlib import sha256

        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            manifest_path, manifest = fixture(root)
            promote_fixture_to_v2(root, manifest_path, manifest)
            self._named_results(root)
            plan = self._plan(root)
            plan.write_text(json.dumps({"version": 1, "study_id": "mock_study",
                                        "validation_profile": "v2",
                                        "instance_ids": [ISSUE_ID]}), encoding="utf-8")
            self.assertTrue(prepare_study_manifest(root, plan)["ready"])
            selected = manifest["issues"][0]["differential"]
            run_path = root / selected["run_artifact"]
            run = json.loads(run_path.read_text(encoding="utf-8"))
            run["buggy_source_context"]["files"][0]["snippet"] = "2: changed"
            run_path.write_text(json.dumps(run), encoding="utf-8")
            run_hash = sha256(run_path.read_bytes()).hexdigest()
            run_path.with_suffix(".sha256").write_text(run_hash + "\n", encoding="ascii")
            result_path = root / f"runs/results/{ISSUE_ID}-differential.jsonl"
            result = json.loads(result_path.read_text(encoding="utf-8"))
            result["source_run_sha256"] = run_hash
            result_path.write_text(json.dumps(result) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "different buggy source context"):
                prepare_study_manifest(root, plan)


if __name__ == "__main__":
    unittest.main()
