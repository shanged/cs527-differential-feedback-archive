import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from scripts.finish_study import finish_study


ROOT = Path(__file__).resolve().parents[1]


class FinishStudyTests(unittest.TestCase):
    def test_optional_denominators_and_uncertainty_use_offline_steps(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            plan = Path(folder) / "sample.plan.json"
            plan.write_text(json.dumps({"study_id": "sample"}), encoding="utf-8")
            with patch.dict("os.environ", {"OPENAI_API_KEY": "test-secret"}), \
                 patch("scripts.finish_study.subprocess.run",
                       return_value=SimpleNamespace(returncode=0, stdout="")) as invoked:
                result = finish_study(plan, execution_coverage=True, allow_unclear=True)
            self.assertEqual(invoked.call_count, 6)
            commands = [call.args[0] for call in invoked.call_args_list]
            self.assertTrue(any("audit_study_execution.py" in command[1] for command in commands))
            self.assertTrue(any("prepare_study_review.py" in command[1] and "--allow-unclear" in command for command in commands))
            self.assertTrue(all("OPENAI_API_KEY" not in call.kwargs["env"] for call in invoked.call_args_list))
            self.assertIn("review_uncertainty_template.md", result["review_template"])
            self.assertIn("execution-coverage-", result["execution_coverage_reports"])

    def test_runs_all_offline_outputs_without_exposing_key(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            plan = Path(folder) / "sample.plan.json"
            plan.write_text(json.dumps({"study_id": "sample"}), encoding="utf-8")
            with patch.dict("os.environ", {"OPENAI_API_KEY": "test-secret"}), \
                 patch("scripts.finish_study.subprocess.run",
                       return_value=SimpleNamespace(returncode=0, stdout="")) as invoked:
                result = finish_study(plan)
            self.assertEqual(invoked.call_count, 5)
            commands = [call.args[0] for call in invoked.call_args_list]
            self.assertTrue(commands[0][-1] == "--collect")
            self.assertTrue(all(command[-1] == "--write" for command in commands[1:]))
            self.assertTrue(all("--live" not in command for command in commands))
            self.assertTrue(all("OPENAI_API_KEY" not in call.kwargs["env"]
                                for call in invoked.call_args_list))
            self.assertEqual(result["api_requests_sent"], 0)

    def test_stops_at_first_failed_offline_step(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            plan = Path(folder) / "sample.plan.json"
            plan.write_text(json.dumps({"study_id": "sample"}), encoding="utf-8")
            with patch("scripts.finish_study.subprocess.run",
                       return_value=SimpleNamespace(returncode=1, stdout="")) as invoked:
                with self.assertRaisesRegex(RuntimeError, "run_study.py failed"):
                    finish_study(plan)
            self.assertEqual(invoked.call_count, 1)


if __name__ == "__main__":
    unittest.main()
