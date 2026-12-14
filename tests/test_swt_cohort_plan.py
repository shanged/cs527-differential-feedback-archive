import json
from pathlib import Path
import tempfile
import unittest

from differential_feedback.swt_cohort_plan import (
    build_swt_cohort_plan, write_swt_cohort_plan,
)
from differential_feedback.swt_github_source import write_swt_github_binding


ID = "pytest-dev__pytest-9001"
URL = "https://github.com/pytest-dev/pytest/issues/8900"
COMMIT = "a" * 40
REPORT = "Public issue\nBug detail.\n"


class SwtCohortPlanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(self.temp.cleanup)
        parent = Path(self.temp.name)
        self.root = parent / "differential-feedback"
        (self.root / "config" / "cohorts").mkdir(parents=True)
        (self.root / "config" / "studies").mkdir()
        metadata = (parent / "research" / "issue2test" /
                    "issue_to_test_generation" / "results" /
                    "swt_lite_instances.json")
        metadata.parent.mkdir(parents=True)
        metadata.write_text(json.dumps([{"instance_id": ID,
                                         "repo": "pytest-dev/pytest",
                                         "base_commit": COMMIT,
                                         "problem_statement": REPORT}]), encoding="utf-8")
        registry = {"version": 1, "issues": [{"instance_id": ID,
                                              "repo": "pytest-dev/pytest",
                                              "base_commit": COMMIT,
                                              "image_id": "sha256:" + "b" * 64,
                                              "runner": "pytest_standalone_v1",
                                              "fixed_patch_sha256": "c" * 64}]}
        (self.root / "config" / "approved_issues.json").write_text(
            json.dumps(registry), encoding="utf-8")
        self.binding = write_swt_github_binding(self.root, {
            "version": 1, "source_kind": "swt_linked_github_issue",
            "source_verification": "github_api", "instance_id": ID,
            "repo": "pytest-dev/pytest", "base_commit": COMMIT,
            "issue_url": URL, "issue_number": 8900,
            "problem_statement": REPORT,
            "problem_statement_sha256": __import__("hashlib").sha256(REPORT.encode()).hexdigest(),
            "issue_payload_sha256": "d" * 64,
            "commit_payload_sha256": "e" * 64})
        self.request = (self.root / "config" / "cohorts" /
                        "new_cohort.cohort.json")
        self.request.write_text(json.dumps({"version": 1,
                                            "study_id": "new_cohort",
                                            "issues": [{"issue_url": URL,
                                                        "base_commit": COMMIT}]}),
                                encoding="utf-8")

    def test_verified_urls_create_one_declared_plan(self):
        plan = build_swt_cohort_plan(self.root, self.request)
        self.assertEqual(plan["instance_ids"], [ID])
        path = write_swt_cohort_plan(self.root, self.request)
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), plan)
        with self.assertRaisesRegex(ValueError, "already declared"):
            build_swt_cohort_plan(self.root, self.request)

    def test_cohort_can_explicitly_select_v5(self):
        request = json.loads(self.request.read_text())
        request["validation_profile"] = "v5"
        self.request.write_text(json.dumps(request))
        plan = build_swt_cohort_plan(self.root, self.request)
        self.assertEqual(plan["validation_profile"], "v5")
        request["validation_profile"] = "v38"
        self.request.write_text(json.dumps(request))
        with self.assertRaises(ValueError):
            build_swt_cohort_plan(self.root, self.request)

    def test_missing_or_changed_binding_rejected(self):
        self.binding.unlink()
        with self.assertRaisesRegex(ValueError, "match one approved"):
            build_swt_cohort_plan(self.root, self.request)
        self.binding = write_swt_github_binding(self.root, {
            "version": 1, "source_kind": "swt_linked_github_issue",
            "source_verification": "github_api", "instance_id": ID,
            "repo": "pytest-dev/pytest", "base_commit": COMMIT,
            "issue_url": URL, "issue_number": 8900,
            "problem_statement": REPORT,
            "problem_statement_sha256": __import__("hashlib").sha256(REPORT.encode()).hexdigest(),
            "issue_payload_sha256": "d" * 64,
            "commit_payload_sha256": "e" * 64})
        value = json.loads(self.binding.read_text(encoding="utf-8"))
        value["problem_statement"] = "Changed.\n"
        self.binding.write_text(json.dumps(value), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "invalid fields|differs"):
            build_swt_cohort_plan(self.root, self.request)

    def test_duplicate_and_reused_issue_rejected(self):
        data = json.loads(self.request.read_text(encoding="utf-8"))
        data["issues"].append(data["issues"][0])
        self.request.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "repeats"):
            build_swt_cohort_plan(self.root, self.request)
        data["issues"].pop()
        self.request.write_text(json.dumps(data), encoding="utf-8")
        (self.root / "config" / "studies" / "prior.plan.json").write_text(
            json.dumps({"version": 1, "study_id": "prior",
                        "validation_profile": "v4", "instance_ids": [ID],
                        "input_bundle_sha256": "f" * 64}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "already declared"):
            build_swt_cohort_plan(self.root, self.request)


if __name__ == "__main__":
    unittest.main()
