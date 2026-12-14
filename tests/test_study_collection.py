from dataclasses import asdict
from hashlib import sha256
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from differential_feedback.fixed_verification import FIXED_PATCH_SHA256
from differential_feedback.run_records import accepted_run_to_issue_result
from differential_feedback.spend_ledger import SpendLedger
from differential_feedback.study_collection import _validate_source_context, collect_study


ROOT = Path(__file__).resolve().parents[1]
ISSUE_ID = "pytest-dev__pytest-7432"
COMMIT = "e6e300e729dd33956e5448d8be9a0b1540b4e53a"
IMAGE = "sha256:8c3e3a3b9bc22d51c79424211e1e4e659d753b2f5eb6e434abf1a334dd7ef252"
PAIR = json.loads((ROOT / "examples/pytest_7432_initial_pair.json").read_text(encoding="utf-8"))


def fixture(root: Path):
    (root / "config/studies").mkdir(parents=True)
    (root / "runs/generation").mkdir(parents=True)
    (root / "runs/results").mkdir(parents=True)
    (root / "config/approved_issues.json").write_text(json.dumps({"version": 1, "issues": [{
        "instance_id": ISSUE_ID, "repo": "pytest-dev/pytest", "base_commit": COMMIT,
        "image_id": IMAGE, "runner": "pytest_standalone_v1",
    }]}), encoding="utf-8")
    ledger = SpendLedger(root / "runs/generation/ledger.jsonl")
    selection = {"instance_id": ISSUE_ID}
    for arm in ("baseline", "differential"):
        request_hash = ("a" if arm == "baseline" else "b") * 64
        response_id = "resp_" + arm
        candidate = ({"target_test": PAIR["target_test"],
                      "expected_buggy_behavior": "fails"} if arm == "baseline" else PAIR)
        attempt = {"number": 1, "request_sha256": request_hash,
                   "analysis": {"response_id": response_id, "served_model": "gpt-5.6-luna",
                                "status": "completed", "candidate": candidate,
                                "usage": {"input_tokens": 100, "output_tokens": 200}}}
        target = {"name": "target", "outcome": "failed", "exit_code": 1,
                  "duration_seconds": 1.0}
        if arm == "baseline":
            attempt["execution"] = target
        else:
            attempt["observation"] = {"instance_id": ISSUE_ID, "iteration": 1,
                                      "target": target,
                                      "control": {"name": "control", "outcome": "passed",
                                                  "exit_code": 0, "duration_seconds": 1.0}}
            attempt["decision"] = "accept_pair"
        run = {"instance_id": ISSUE_ID, "configuration": arm,
               "status": "accepted_on_buggy_revision", "base_commit": COMMIT,
               "image_id": IMAGE, "validation_profile": "v1", "attempts": [attempt],
               "usage": {"calls": 1, "input_tokens": 100, "output_tokens": 200,
                         "cost_usd": 0.000265}}
        label = "baseline" if arm == "baseline" else "run"
        run_name = f"{ISSUE_ID}-{label}-20261109T000000Z-aaaaaaaa.json"
        run_path = root / "runs/generation" / run_name
        run_path.write_text(json.dumps(run), encoding="utf-8")
        run_hash = sha256(run_path.read_bytes()).hexdigest()
        run_path.with_suffix(".sha256").write_text(run_hash + "\n", encoding="ascii")
        request_id = ledger.reserve(ISSUE_ID, request_hash, 0.000265)
        ledger.settle(request_id, 0.000265, response_id)
        result = asdict(accepted_run_to_issue_result(run)) | {
            "source_run_sha256": run_hash, "fixed_verification_status": "not_run",
        }
        result_path = root / "runs/results" / f"{arm}.jsonl"
        result_path.write_text(json.dumps(result, default=lambda value: value.value) + "\n",
                               encoding="utf-8")
        selection[arm] = {"run_artifact": f"runs/generation/{run_name}",
                          "result_artifact": f"runs/results/{arm}.jsonl",
                          "source_run_sha256": run_hash,
                          "result_sha256": sha256(result_path.read_bytes()).hexdigest()}
    manifest = {"version": 1, "study_id": "mock_study", "validation_profile": "v1",
                "issues": [selection]}
    manifest_path = root / "config/studies/mock.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    return manifest_path, manifest


def promote_fixture_to_v2(root: Path, manifest_path: Path, manifest: dict,
                          profile: str = "v2") -> dict:
    context = {"base_commit": COMMIT, "files": [{
        "path": "src/_pytest/skipping.py", "blob_sha256": "c" * 64,
        "snippet": "1: def example(): pass",
    }]}
    manifest["validation_profile"] = profile
    for arm in ("baseline", "differential"):
        selection = manifest["issues"][0][arm]
        old_path = root / selection["run_artifact"]
        run = json.loads(old_path.read_text(encoding="utf-8"))
        run["validation_profile"] = profile
        run["buggy_source_context"] = json.loads(json.dumps(context))
        new_path = old_path.with_name(old_path.name.replace(
            "-baseline-" if arm == "baseline" else "-run-",
            f"-baseline-{profile}-" if arm == "baseline" else f"-run-{profile}-"))
        old_path.unlink()
        old_path.with_suffix(".sha256").unlink()
        new_path.write_text(json.dumps(run), encoding="utf-8")
        run_hash = sha256(new_path.read_bytes()).hexdigest()
        new_path.with_suffix(".sha256").write_text(run_hash + "\n", encoding="ascii")
        selection["run_artifact"] = f"runs/generation/{new_path.name}"
        selection["source_run_sha256"] = run_hash
        result_path = root / selection["result_artifact"]
        result = json.loads(result_path.read_text(encoding="utf-8"))
        result["source_run_sha256"] = run_hash
        result_path.write_text(json.dumps(result) + "\n", encoding="utf-8")
        selection["result_sha256"] = sha256(result_path.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    return context


class StudyCollectionTests(unittest.TestCase):
    def test_v3_manifest_collects_with_distinct_profile_filenames(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            manifest_path, manifest = fixture(root)
            promote_fixture_to_v2(root, manifest_path, manifest, profile="v3")
            collected = collect_study(root, manifest_path)
            self.assertEqual(collected["summary"]["validation_profile"], "v3")
            self.assertEqual(collected["summary"]["baseline"]["issues"], 1)
            self.assertEqual(collected["summary"]["differential"]["issues"], 1)

    def test_later_review_writes_separate_summary_without_replacing_mechanical(self):
        import differential_feedback.cli as cli

        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            manifest_path, manifest = fixture(root)
            def invoke(*extra):
                with patch.object(cli, "__file__", str(root / "src/differential_feedback/cli.py")), \
                     patch.object(sys, "argv", ["diff-feedback", "collect-study",
                                                str(manifest_path), *extra]), \
                     io.StringIO() as output, redirect_stdout(output):
                    cli.main()
                    return json.loads(output.getvalue())
            first = invoke()
            mechanical = (Path(first["output_dir"]) / "summary.json").read_bytes()
            reviews = root / "review.jsonl"
            rows = [{"instance_id": ISSUE_ID, "configuration": arm,
                     "source_run_sha256": manifest["issues"][0][arm]["source_run_sha256"],
                     "reviewer": "separate reviewer", "target_issue_aligned": True,
                     "control_applicable": None if arm == "baseline" else True,
                     "rationale": "The observed target failure follows the reported behavior."}
                    for arm in ("baseline", "differential")]
            reviews.write_text("".join(json.dumps(row) + "\n" for row in rows),
                               encoding="utf-8")
            second = invoke("--reviews", str(reviews))
            self.assertEqual((Path(first["output_dir"]) / "summary.json").read_bytes(), mechanical)
            self.assertTrue(Path(second["review_summary_path"]).is_file())
            self.assertEqual(invoke("--reviews", str(reviews))["review_summary_path"],
                             second["review_summary_path"])

    def test_v2_context_contract_rejects_missing_or_duplicate_blobs(self):
        context = {"base_commit": COMMIT, "files": [{
            "path": "src/_pytest/skipping.py", "blob_sha256": "c" * 64,
            "snippet": "1: def example(): pass",
        }]}
        _validate_source_context({"buggy_source_context": context}, "v2", COMMIT)
        with self.assertRaisesRegex(ValueError, "invalid buggy source context"):
            _validate_source_context({}, "v2", COMMIT)
        with self.assertRaisesRegex(ValueError, "invalid buggy source context"):
            _validate_source_context({"buggy_source_context": context}, "v2", "d" * 40)
        duplicated = {"base_commit": COMMIT, "files": context["files"] * 2}
        with self.assertRaisesRegex(ValueError, "invalid buggy source context file"):
            _validate_source_context({"buggy_source_context": duplicated}, "v2", COMMIT)

    def test_v2_matched_arms_require_identical_bounded_source_context(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            manifest_path, manifest = fixture(root)
            promote_fixture_to_v2(root, manifest_path, manifest)
            self.assertEqual(collect_study(root, manifest_path)["summary"]["validation_profile"],
                             "v2")
            selected = manifest["issues"][0]["differential"]
            run_path = root / selected["run_artifact"]
            run = json.loads(run_path.read_text(encoding="utf-8"))
            run["buggy_source_context"]["files"][0]["snippet"] = "2: changed"
            run_path.write_text(json.dumps(run), encoding="utf-8")
            run_hash = sha256(run_path.read_bytes()).hexdigest()
            run_path.with_suffix(".sha256").write_text(run_hash + "\n", encoding="ascii")
            selected["source_run_sha256"] = run_hash
            result_path = root / selected["result_artifact"]
            result = json.loads(result_path.read_text(encoding="utf-8"))
            result["source_run_sha256"] = run_hash
            result_path.write_text(json.dumps(result) + "\n", encoding="utf-8")
            selected["result_sha256"] = sha256(result_path.read_bytes()).hexdigest()
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "different buggy source context"):
                collect_study(root, manifest_path)

    def test_pending_then_conclusive_matched_collection(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            manifest_path, manifest = fixture(root)
            pending = collect_study(root, manifest_path)
            self.assertFalse(pending["summary"]["comparison_complete"])
            self.assertEqual(pending["attempt_analysis"]["baseline"]["attempt_categories"],
                             {"buggy_target_failed": 1})
            self.assertEqual(pending["attempt_analysis"]["differential"]["control_outcomes"],
                             {"passed": 1})
            self.assertEqual(pending["summary"]["paired_success_table"]["unverified_instance_ids"],
                             [ISSUE_ID])
            for arm in ("baseline", "differential"):
                path = root / "runs/results" / f"{arm}.jsonl"
                row = json.loads(path.read_text())
                row.update({
                    "fixed_outcome": "passed", "fixed_verification_status": "conclusive",
                    "fixed_execution": {"name": "target", "outcome": "passed",
                                        "exit_code": 0, "duration_seconds": 0.5},
                    "fixed_image_id": IMAGE,
                    "fixed_patch_sha256": FIXED_PATCH_SHA256[ISSUE_ID],
                    "frozen_target_sha256": sha256(PAIR["target_test"].encode()).hexdigest(),
                    "runtime_seconds": row["runtime_seconds"] + 0.5,
                })
                path.write_text(json.dumps(row) + "\n", encoding="utf-8")
                manifest["issues"][0][arm]["result_sha256"] = sha256(path.read_bytes()).hexdigest()
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            complete = collect_study(root, manifest_path)
            self.assertTrue(complete["summary"]["comparison_complete"])
            self.assertEqual(complete["summary"]["paired_success_table"]["both_succeed"], 1)
            reviews = root / "quality_reviews.jsonl"
            review_rows = [
                {"instance_id": ISSUE_ID, "configuration": arm,
                 "source_run_sha256": manifest["issues"][0][arm]["source_run_sha256"],
                 "reviewer": "independent reviewer", "target_issue_aligned": True,
                 "control_applicable": None if arm == "baseline" else False,
                 "rationale": "The target matches the issue; this control changes its oracle."
                 if arm == "differential" else "The target checks the reported behavior."}
                for arm in ("baseline", "differential")
            ]
            reviews.write_text("".join(json.dumps(row) + "\n" for row in review_rows),
                               encoding="utf-8")
            reviewed = collect_study(root, manifest_path, reviews)
            self.assertEqual(reviewed["summary"]["quality_review"]["differential"]
                             ["valid_pair_fail_pass_successes"], 0)

    def test_rejects_hash_arm_path_and_metric_tampering(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            manifest_path, manifest = fixture(root)
            original = json.loads(json.dumps(manifest))
            manifest["issues"][0]["baseline"]["source_run_sha256"] = "0" * 64
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "hash differs"):
                collect_study(root, manifest_path)
            manifest = json.loads(json.dumps(original))
            manifest["issues"][0]["baseline"]["run_artifact"] = "runs/generation/../results/baseline.jsonl"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid generation artifact path"):
                collect_study(root, manifest_path)
            manifest_path.write_text(json.dumps(original), encoding="utf-8")
            baseline = root / "runs/results/baseline.jsonl"
            row = json.loads(baseline.read_text())
            row["input_tokens"] += 1
            baseline.write_text(json.dumps(row) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "result hash differs"):
                collect_study(root, manifest_path)
            original["issues"][0]["baseline"]["result_sha256"] = sha256(baseline.read_bytes()).hexdigest()
            manifest_path.write_text(json.dumps(original), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "metrics conflict"):
                collect_study(root, manifest_path)

    def test_duplicate_issue_and_protocol_mismatch_are_rejected(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            manifest_path, manifest = fixture(root)
            manifest["issues"].append(manifest["issues"][0])
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate study issue"):
                collect_study(root, manifest_path)
            manifest["issues"].pop()
            manifest["validation_profile"] = "v2"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "protocol"):
                collect_study(root, manifest_path)
            outside = root / "unreviewed.json"
            outside.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "config/studies"):
                collect_study(root, outside)

    def test_rejects_later_run_selection_even_if_it_passes(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            manifest_path, manifest = fixture(root)
            selected = root / manifest["issues"][0]["baseline"]["run_artifact"]
            earlier = selected.with_name(
                f"{ISSUE_ID}-baseline-20261108T235959Z-bbbbbbbb.json")
            earlier.write_bytes(selected.read_bytes())
            with self.assertRaisesRegex(ValueError, "not the first"):
                collect_study(root, manifest_path)


if __name__ == "__main__":
    unittest.main()
