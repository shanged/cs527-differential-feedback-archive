"""Guard the predeclared pilot inputs against accidental drift."""

import hashlib
import json
from pathlib import Path
import unittest

from differential_feedback.approved_issues import load_approved_issue
from differential_feedback.fixed_verification import verify_fixed_binding


ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "prompts/target_generation_issue_only_v1.txt": "47d5a79c516b3988554467ec2675f5acc7557cc78d4eb370ffe79459dab65afc",
    "prompts/target_revision_issue_only_v1.txt": "e3ab58beb43394a5a0d55dfb6456de31412b8016247dcbfadb681e8c91b0b2de",
    "schemas/target_candidate.schema.json": "33847dd3eb0fd4bdd11df958b26b7150fea1d2d6ee13e3cf2a9d3f8d205109c9",
    "prompts/pair_generation_issue_only_v1.txt": "1632bffa7e503b2a2fc972c4b8df1b7ba22a93d98a2715924556d6e1b7266c76",
    "prompts/pair_revision_issue_only_v1.txt": "47e5f7c5eea86698a8bbdca3fb8fbb9c47eed683cc1a38dd1829ea1f77400ce2",
    "schemas/pair_candidate.schema.json": "7468e316f2115d115a3ee1cd36b8550c295678f42959d0cec8f4e1355b62975d",
}


class ExperimentPlanTests(unittest.TestCase):
    def test_predeclared_issues_have_pinned_fixed_bindings(self):
        ids = json.loads((ROOT / "config" / "experiment_issues.json").read_text(encoding="utf-8"))
        self.assertEqual(ids, ["pytest-dev__pytest-7168", "pytest-dev__pytest-5221"])
        for issue_id in ids:
            approved = load_approved_issue(ROOT / "config" / "approved_issues.json", issue_id)
            self.assertEqual(len(verify_fixed_binding(approved)), 64)
        with self.assertRaisesRegex(ValueError, "not approved"):
            load_approved_issue(ROOT / "config" / "approved_issues.json", "pytest-dev__pytest-5413")

    def test_prompt_and_schema_hashes_are_frozen_for_primary_pilot(self):
        for relative, digest in EXPECTED.items():
            with self.subTest(file=relative):
                self.assertEqual(hashlib.sha256((ROOT / relative).read_bytes()).hexdigest(), digest)


if __name__ == "__main__":
    unittest.main()
