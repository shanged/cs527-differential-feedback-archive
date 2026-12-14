from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from differential_feedback.study_diagnostics import render_study_diagnostics


ROOT = Path(__file__).resolve().parents[1]


def _execution(name: str, outcome: str, nested_returncode: int) -> dict:
    return {"name": name, "outcome": outcome,
            "exit_code": 1 if outcome == "failed" else 0,
            "duration_seconds": 0.2,
            "nested_pytest_runs": [{"returncode": nested_returncode,
                                    "output_tail": "one collected test"}]}


class StudyDiagnosticsTests(unittest.TestCase):
    def test_source_bound_report_flags_inner_exit_divergence(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            for name in ("config/studies", "runs/generation", "runs/results"):
                (root / name).mkdir(parents=True)
            issue = "pytest-dev__pytest-9001"
            context = {"base_commit": "a" * 40,
                       "files": [{"path": "src/_pytest/example.py",
                                  "blob_sha256": "b" * 64, "snippet": "example"}]}
            selected = {"instance_id": issue}
            for arm in ("baseline", "differential"):
                observation = {"target": _execution("target", "failed", 1),
                               "control": _execution("control", "passed", 0)}
                attempt = {"analysis": {"candidate": {"target_test": "test"},
                                        "error": None},
                           **({"execution": observation["target"]} if arm == "baseline"
                              else {"observation": observation})}
                run = {"instance_id": issue, "status": "accepted_on_buggy_revision",
                       "buggy_source_context": context, "attempts": [attempt]}
                result = {"instance_id": issue, "configuration": arm,
                          "attempts": 1, "buggy_outcome": "failed", "fixed_outcome": "passed",
                          "runtime_seconds": 0.4, "input_tokens": 100,
                          "output_tokens": 50, "estimated_cost_usd": 0.001}
                run_path = root / "runs/generation" / f"{arm}.json"
                result_path = root / "runs/results" / f"{arm}.jsonl"
                run_path.write_text(json.dumps(run), encoding="utf-8")
                result_path.write_text(json.dumps(result) + "\n", encoding="utf-8")
                selected[arm] = {
                    "run_artifact": f"runs/generation/{arm}.json",
                    "result_artifact": f"runs/results/{arm}.jsonl",
                    "source_run_sha256": sha256(run_path.read_bytes()).hexdigest(),
                    "result_sha256": sha256(result_path.read_bytes()).hexdigest(),
                }
            manifest = {"study_id": "diagnostic_test", "issues": [selected]}
            manifest_path = root / "config/studies/diagnostic_test.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            collected = {"manifest_sha256": sha256(manifest_path.read_bytes()).hexdigest()}
            rendered = render_study_diagnostics(root, manifest, collected)
            self.assertIn("$0.001000", rendered)
            self.assertIn("`src/_pytest/example.py`", rendered)
            self.assertIn("1 pair attempt(s) had an inner pytest failure", rendered)
            self.assertIn("Model request latency was not recorded", rendered)
            result_path.write_text("changed\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "differs from audited manifest"):
                render_study_diagnostics(root, manifest, collected)


if __name__ == "__main__":
    unittest.main()
