"""Construction safety, repair and artifact replay; no effectiveness claims."""
from copy import deepcopy
import json
import unittest

from differential_feedback.pair_construction import construct_pair
from differential_feedback.reviewed_workflow import _quality
from differential_feedback.run_records import accepted_run_to_issue_result
from differential_feedback.study_inputs import build_v4_input_bundle
import test_v5_repair as fixtures
import test_v7_review as v7


def proposal(before="f(0)", after="f(1)", source=None):
    return {"target_test": source or fixtures.PAIR["target_test"],
            "control_edit": {"before": before, "after": after},
            "intended_delta": "Change only the triggering input.",
            "expected_buggy_behavior": {"target": "fails", "control": "passes"}}


class V17PairConstructionTests(unittest.TestCase):
    def test_exact_edit_materializes_without_changing_target(self):
        raw = proposal(); original = deepcopy(raw)
        pair, codes = construct_pair(raw)
        self.assertEqual(pair, fixtures.PAIR | {"intended_delta": raw["intended_delta"]})
        self.assertEqual(raw, original)
        self.assertFalse(codes)
        self.assertTrue(_quality(pair, "differential", "v17", raw).valid)

    def test_bad_anchors_noops_and_bounds_fail_closed(self):
        cases = [(proposal("missing", "1"), "anchor_missing"),
                 (proposal("f(0)", "f(0)"), "no_change"),
                 (proposal("", "1"), "bounds_invalid"),
                 (proposal("f(0)", "x" * 2001), "bounds_invalid"),
                 (proposal("aa", "b", "aaa"), "anchor_ambiguous"),
                 (proposal("value", "input"), "anchor_ambiguous")]
        for raw, code in cases:
            with self.subTest(code=code):
                pair, codes = construct_pair(raw)
                self.assertEqual(codes, ("control_edit_" + code,))
                self.assertEqual(pair["target_test"], pair["control_test"])
                self.assertFalse(_quality(pair, "differential", "v17", raw).valid)

    def test_malformed_protocol_and_oversized_result(self):
        for raw in (None, {}, proposal() | {"control_test": "injected"},
                    proposal() | {"control_edit": {"before": 1, "after": "2"}},
                    proposal() | {"expected_buggy_behavior": {"target": "fails"}}):
            with self.assertRaises(ValueError): construct_pair(raw)
        raw = proposal("f(0)", "x" * 2000,
                       fixtures.PAIR["target_test"] + "#" * 19_900)
        self.assertEqual(construct_pair(raw)[1], ("control_edit_result_oversized",))
        raw["target_test"] += "#" * 100
        self.assertEqual(construct_pair(raw)[1], ("control_edit_target_oversized",))

    def test_oracle_operation_and_multiple_changes_are_still_rejected(self):
        for raw in (proposal("== 1", "== 0"), proposal("f(0)", "g(0)"),
                    proposal("f(0)\n    assert value == 1", "f(1)\n    assert value == 0")):
            pair, codes = construct_pair(raw)
            self.assertFalse(codes)
            self.assertFalse(_quality(pair, "differential", "v17", raw).valid)

    def test_embedded_python_and_literal_list_deletion(self):
        source = ('def test_boundary():\n    program = "def test_inner():\\n    value = f(0)\\n    assert value == 1\\n"\n'
                  '    result = run(program)\n    assert result == 1\n')
        for raw in (proposal(source=source), proposal("[0, 1]", "[1]",
                    'def test_boundary():\n    inputs = [0, 1]\n    value = f(inputs)\n    assert value == 1\n')):
            pair, codes = construct_pair(raw)
            self.assertFalse(codes)
            self.assertTrue(_quality(pair, "differential", "v17", raw).valid)

    def test_invalid_edit_repairs_without_execution_then_replays(self):
        run, record, calls, executed = v7.run_case(profile="v17",
            candidates=[proposal("missing", "1"), proposal()])
        self.assertEqual(executed, [2])
        self.assertEqual(run.usage.calls, 3)
        self.assertEqual(record["attempts"][0]["state"], "static_rejected")
        feedback = json.loads(calls[1]["input"])["untrusted_revision_context"]["feedback"]
        self.assertIn("control_edit_anchor_missing", str(feedback))
        self.assertTrue(accepted_run_to_issue_result(record).generation_accepted)

    def test_replay_rejects_changed_proposal_or_materialized_control(self):
        for key in ("proposal", "control", "missing"):
            _, record, _, _ = v7.run_case(profile="v17")
            analysis = record["attempts"][0]["analysis"]
            if key == "proposal": analysis["pair_edit_proposal"]["control_edit"]["after"] = "f(2)"
            elif key == "control": analysis["candidate"]["control_test"] += "# altered\n"
            else: del analysis["pair_edit_proposal"]
            with self.assertRaises(ValueError): accepted_run_to_issue_result(record)

    def test_both_arms_review_blinding_and_baseline_unchanged(self):
        for arm in ("baseline", "differential"):
            _, record, calls, executed = v7.run_case(arm, profile="v17")
            self.assertEqual(executed, [1])
            accepted_run_to_issue_result(record)
            self.assertNotIn("control_edit", calls[1]["input"])
            self.assertNotIn("control_test", calls[1]["input"])
        for phase in ("generation", "revision"):
            self.assertEqual((fixtures.ROOT / f"prompts/target_{phase}_issue_only_v16.txt").read_bytes(),
                             (fixtures.ROOT / f"prompts/target_{phase}_issue_only_v17.txt").read_bytes())

    def test_cli_collection_calibration_archive_and_batch(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self, profile="v17")
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self, profile="v17", repair_first_review=True)
        bundle = build_v4_input_bundle(fixtures.ROOT, {"study_id": "edit_probe", "validation_profile": "v17",
            "instance_ids": ["pytest-dev__pytest-8365"]})
        self.assertIn("schemas/pair_edit_candidate.schema.json", bundle["request_files"])
        self.assertIn("src/differential_feedback/pair_construction.py", bundle["implementation_sha256"])
        import test_run_study as batch
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self, profile="v17")
        import test_github_source_cohort as sources
        check = sources.GithubSourceCohortTests()
        check.setUp()
        try:
            check.test_v5_source_gate_binds_profile_and_rejects_prior_v5_run(profile="v17")
        finally:
            check.doCleanups()


if __name__ == "__main__": unittest.main()
