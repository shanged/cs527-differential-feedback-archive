from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from differential_feedback.dataset import PublicIssueContext
from differential_feedback.github_source_cohort import (
    build_github_source_cohort, validate_github_source_cohort,
    write_github_source_cohort,
)
from differential_feedback.swt_github_source import binding_path


ID = "pytest-dev__pytest-6001"
COMMIT = "a" * 40
REPORT = "Public issue\nReproduction details.\n"


class GithubSourceCohortTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "config" / "studies").mkdir(parents=True)
        (self.root / "config" / "issue_intake").mkdir()
        self.plan = self.root / "config" / "studies" / "new_cohort.plan.json"
        self.plan.write_text(json.dumps({"version": 1, "study_id": "new_cohort",
                                         "validation_profile": "v4",
                                         "instance_ids": [ID],
                                         "input_bundle_sha256": "b" * 64}), encoding="utf-8")
        self.context = PublicIssueContext(ID, "pytest-dev/pytest", COMMIT, REPORT)
        self.bundle = {"approved_bindings": {ID: {"base_commit": COMMIT}},
                       "public_issues": {ID: self.context.to_dict()}}
        self.binding = binding_path(self.root, ID, COMMIT)
        self.binding.write_text(json.dumps({"issue_url":
                                "https://github.com/pytest-dev/pytest/issues/5999",
                                "problem_statement_sha256": sha256(REPORT.encode()).hexdigest()}),
                                encoding="utf-8")
        self.validate_bundle = patch(
            "differential_feedback.github_source_cohort.validate_v4_input_bundle",
            return_value=self.bundle)
        self.load_binding = patch(
            "differential_feedback.github_source_cohort.load_swt_github_binding",
            return_value=self.context)
        self.validate_bundle.start()
        self.load_binding.start()
        self.addCleanup(self.validate_bundle.stop)
        self.addCleanup(self.load_binding.stop)

    def test_freeze_then_validate_and_refuse_replacement(self):
        path = write_github_source_cohort(self.root, self.plan)
        declaration = validate_github_source_cohort(self.root, self.plan)
        self.assertEqual(declaration["sources"][0]["issue_url"],
                         "https://github.com/pytest-dev/pytest/issues/5999")
        self.assertEqual(declaration["sources"][0]["binding_sha256"],
                         sha256(self.binding.read_bytes()).hexdigest())
        with self.assertRaisesRegex(ValueError, "already exists"):
            write_github_source_cohort(self.root, self.plan)
        self.binding.write_text(self.binding.read_text(encoding="utf-8") + " ",
                                encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "differs"):
            validate_github_source_cohort(self.root, self.plan)
        self.assertTrue(path.exists())

    def test_v5_source_gate_binds_profile_and_rejects_prior_v5_run(self, profile="v5"):
        plan = json.loads(self.plan.read_text())
        plan["validation_profile"] = profile
        self.plan.write_text(json.dumps(plan))
        directory = self.root / "runs/generation"
        directory.mkdir(parents=True)
        prior = directory / f"{ID}-run-{profile}-20261116T000000Z-abcd1234.json"
        prior.touch()
        with self.assertRaisesRegex(ValueError, "already exists"):
            build_github_source_cohort(self.root, self.plan)
        prior.unlink()
        write_github_source_cohort(self.root, self.plan)
        validate_github_source_cohort(self.root, self.plan)
        plan["validation_profile"] = "v4"
        self.plan.write_text(json.dumps(plan))
        with self.assertRaisesRegex(ValueError, "differs"):
            validate_github_source_cohort(self.root, self.plan)

    def test_late_freeze_rejected_for_saved_run_or_batch(self):
        directory = self.root / "runs" / "generation"
        directory.mkdir(parents=True)
        (directory / f"{ID}-baseline-v4-20261115T000000Z-abcd1234.json").touch()
        with self.assertRaisesRegex(ValueError, "already exists"):
            build_github_source_cohort(self.root, self.plan)
        (directory / f"{ID}-baseline-v4-20261115T000000Z-abcd1234.json").unlink()
        (directory / "batch_plans").mkdir()
        (directory / "batch_plans" / "new_cohort.json").touch()
        with self.assertRaisesRegex(ValueError, "already started"):
            build_github_source_cohort(self.root, self.plan)

    def test_frozen_report_and_plan_must_match(self):
        self.bundle["public_issues"][ID] = self.context.to_dict() | {
            "problem_statement": "Other report\n"}
        with self.assertRaisesRegex(ValueError, "differs"):
            build_github_source_cohort(self.root, self.plan)
        self.bundle["public_issues"][ID] = self.context.to_dict()
        write_github_source_cohort(self.root, self.plan)
        self.plan.write_text(self.plan.read_text(encoding="utf-8") + " ", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "differs"):
            validate_github_source_cohort(self.root, self.plan)


if __name__ == "__main__":
    unittest.main()
