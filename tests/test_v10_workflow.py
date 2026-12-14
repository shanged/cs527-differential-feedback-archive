"""Regressions for the control/repair failures retained in the v9 cohort."""

from copy import deepcopy
from dataclasses import replace
import json
import unittest

from differential_feedback.alignment_review import (ALIGNMENT_INSTRUCTIONS_V10,
    build_alignment_evidence, prepare_alignment_request, validate_alignment_verdict)
from differential_feedback.candidate import parse_candidate_object
from differential_feedback.contrast_repair import repair_focus
from differential_feedback.control_contrast import audit_control_contrast
from differential_feedback.models import Outcome, PairObservation, TestExecution
from differential_feedback.quality_policy import validate_pair_v8, validate_pair_v10
from differential_feedback.run_records import accepted_run_to_issue_result
from differential_feedback.study_inputs import build_v4_input_bundle
import test_v5_repair as fixtures
import test_v7_review as v7


def source(extra=""):
    return ('import subprocess\nimport sys\ndef test_example():\n'
            '    result = subprocess.run([sys.executable, "-m", "pytest", "test_inner.py"'
            + extra + '], capture_output=True)\n    assert result.returncode == 0\n')


class V10WorkflowTests(unittest.TestCase):
    def test_one_pytest_configuration_group_preserves_all_remaining_structure(self):
        for flag in ('-o', '--override-ini'):
            left, right = source(), source(f', "{flag}", "junit_family=xunit2"')
            for target, control in ((left, right), (right, left)):
                self.assertEqual(audit_control_contrast(target, control,
                    allow_literal_list_edit=True, allow_pytest_option_group=True), ())
                self.assertTrue(audit_control_contrast(target, control, allow_literal_list_edit=True))
                pair = parse_candidate_object(dict(fixtures.PAIR, target_test=target, control_test=control))
                self.assertTrue(validate_pair_v10(pair).valid)
                self.assertFalse(validate_pair_v8(pair).valid)

    def test_configuration_group_cannot_hide_other_edits_or_opaque_commands(self):
        original = source()
        changed = source(', "-o", "junit_family=xunit2"')
        examples = ((original, changed.replace('== 0', '== 1')),
                    (original, changed.replace('subprocess.run', 'subprocess.Popen')),
                    (original, changed.replace('"junit_family=xunit2"', 'value')),
                    (original, changed.replace('"junit_family=xunit2"', '"--collect-only"')),
                    (original, source(', "-o", "x=1", "-o", "y=2"')),
                    (source(', "--"'), source(', "--", "-o", "x=1"')),
                    (original.replace('subprocess.run', 'other.run'), changed.replace('subprocess.run', 'other.run')),
                    ('args=["-q"]', 'args=["-q", "-o", "x=1"]'))
        for left, right in examples:
            with self.subTest(right=right):
                self.assertTrue(audit_control_contrast(left, right,
                    allow_literal_list_edit=True, allow_pytest_option_group=True))

    def test_single_trigger_rule_still_blocks_second_literal_delta(self):
        self.assertTrue(audit_control_contrast(source() + 'x=1\n',
            source(', "-o", "x=1"') + 'x=2\n', allow_literal_list_edit=True, allow_pytest_option_group=True))

    def test_repair_hypotheses_follow_both_outcomes_without_changing_decisions(self):
        for left, right, expected in ((Outcome.FAILED, Outcome.FAILED, 'both_failed'),
                                     (Outcome.PASSED, Outcome.PASSED, 'both_passed'),
                                     (Outcome.PASSED, Outcome.FAILED, 'inverted_contrast'),
                                     (Outcome.FAILED, Outcome.PASSED, 'mechanical_contrast')):
            focus = repair_focus(TestExecution('target', left, int(left is Outcome.FAILED)),
                                 TestExecution('control', right, int(right is Outcome.FAILED)))
            self.assertEqual(focus['category'], expected)
            self.assertIn('hypotheses', focus['interpretation'])
        self.assertEqual(repair_focus(TestExecution('target', Outcome.FAILED, 1), None)['category'], 'target_only')

    def test_full_nested_witness_is_quoted_without_reconstructing_missing_output(self):
        marker = 'WARNING distinctive observed log record'
        target = TestExecution('target', Outcome.FAILED, 1, stderr='AssertionError: marker absent',
            nested_pytest_runs=({'returncode': 1, 'output_tail': marker + '\n' + 'x' * 300},))
        old = build_alignment_evidence(fixtures.ISSUE, fixtures.PAIR['target_test'], target, review_profile='v9')
        new = build_alignment_evidence(fixtures.ISSUE, fixtures.PAIR['target_test'], target, review_profile='v10')
        self.assertNotIn(marker, old['buggy_execution']['failure_text'])
        self.assertIn(marker, new['buggy_execution']['failure_text'])
        request, _ = prepare_alignment_request(fixtures.ISSUE, new, fixtures.CONFIG, review_profile='v10')
        self.assertEqual(request['instructions'], ALIGNMENT_INSTRUCTIONS_V10)
        self.assertNotIn('control_test', request['input'])
        with self.assertRaises(ValueError):
            prepare_alignment_request(fixtures.ISSUE, new, fixtures.CONFIG, review_profile='v9')

    def test_evidence_bounds_and_fabricated_quotes_remain_enforced(self):
        target = TestExecution('target', Outcome.FAILED, 1, stderr='a' * 9000, stdout='b' * 9000,
            runner_output_tail='c' * 9000, nested_pytest_runs=tuple(
                {'returncode': 1, 'output_tail': 'd' * 2000} for _ in range(9)))
        evidence = build_alignment_evidence(fixtures.ISSUE, fixtures.PAIR['target_test'], target, review_profile='v10')
        self.assertEqual(len(evidence['buggy_execution']['nested_pytest_runs']), 8)
        self.assertLessEqual(len(evidence['buggy_execution']['failure_text']), 14000)
        prepare_alignment_request(fixtures.ISSUE, evidence, replace(fixtures.CONFIG, max_input_tokens=60000), review_profile='v10')
        review = {'verdict':'aligned','issue_quote':fixtures.ISSUE.problem_statement,
                  'test_quote':'assert value == 1','failure_quote':'made up diagnostic',
                  'reasoning':'A complete scripted validation test.', 'repair_guidance':'Preserve the operation and intended oracle.'}
        self.assertIn('failure_quote_not_bound_to_evidence', validate_alignment_verdict(review, evidence))

    def test_both_arms_and_reviewer_repairs_are_auditable_under_four_calls(self):
        for arm in ('baseline', 'differential'):
            run, record, calls, _ = v7.run_case(arm, profile='v10', verdicts=('misaligned','aligned'))
            self.assertEqual(run.usage.calls, 4)
            self.assertEqual(run.status, 'accepted_on_buggy_revision')
            accepted_run_to_issue_result(record)
            feedback = json.loads(calls[2]['input'])['untrusted_revision_context']['feedback']
            self.assertIn('repair_focus', feedback)
            self.assertEqual('control_nested_runs' in feedback['repair_focus'], arm == 'differential')
            self.assertEqual(calls[1]['instructions'], ALIGNMENT_INSTRUCTIONS_V10)
            self.assertNotIn('control_test', calls[1]['input'])

    def test_both_failed_repair_retains_actual_control_witness_and_replays(self):
        def execute(candidate, number):
            target = TestExecution('target', Outcome.FAILED, 1, stderr='AssertionError: boundary mismatch')
            control = TestExecution('control', Outcome.FAILED if number == 1 else Outcome.PASSED,
                1 if number == 1 else 0, nested_pytest_runs=({'returncode': 0, 'output_tail':'control observed property'},))
            return PairObservation(fixtures.ISSUE.instance_id, number, target, control)
        run, record, calls, _ = v7.run_case(profile='v10', execute_override=execute)
        focus = json.loads(calls[1]['input'])['untrusted_revision_context']['feedback']['repair_focus']
        self.assertEqual(focus['category'], 'both_failed')
        self.assertIn('control observed property', focus['control_nested_runs'][0]['output_tail'])
        self.assertEqual(run.usage.calls, 3)
        accepted_run_to_issue_result(record)
        changed = deepcopy(record)
        changed['attempts'][1]['request']['input'] += 'tampered'
        with self.assertRaises(ValueError):
            accepted_run_to_issue_result(changed)

    def test_v10_cli_both_arms(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self, profile='v10')

    def test_v10_input_archive_binds_repair_code_and_new_review_contract(self):
        fixtures.V5RepairTests.test_v5_input_archive_binds_prompts_implementation_and_profile(self, profile='v10')
        bundle = build_v4_input_bundle(fixtures.ROOT, {'study_id':'v10_mock','validation_profile':'v10',
            'instance_ids':['pytest-dev__pytest-7432']})
        self.assertIn('src/differential_feedback/contrast_repair.py', bundle['implementation_sha256'])
        self.assertEqual(bundle['request_files']['prompts/issue_alignment_review_v10.txt'].replace('\r\n','\n'),
                         ALIGNMENT_INSTRUCTIONS_V10)

    def test_v10_study_collection_calibration_and_frozen_target_finalization(self):
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self, profile='v10')

    def test_v10_batch_and_github_source_gate_remain_prospective(self):
        import test_run_study as batch
        import test_github_source_cohort as sources
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self, profile='v10')
        source_test = sources.GithubSourceCohortTests()
        source_test.setUp()
        try:
            source_test.test_v5_source_gate_binds_profile_and_rejects_prior_v5_run(profile='v10')
        finally:
            source_test.doCleanups()


if __name__ == '__main__':
    unittest.main()
