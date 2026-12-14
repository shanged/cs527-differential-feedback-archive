"""Exercise checkpoint scheduling and acceptance attacks with scripted execution."""
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
import unittest
from unittest.mock import Mock

from differential_feedback.models import Outcome, PairObservation, TestExecution
from differential_feedback.run_records import accepted_run_to_issue_result, rejected_run_to_issue_result
from differential_feedback.target_checkpoint import checkpoint_eligible
from differential_feedback.study_inputs import build_v4_input_bundle
from test_v12_review_repair import scripted_reviews
import test_v5_repair as fixtures
import test_v7_review as v7


def observe(control_passes_after=None, target_outcomes=None):
    def execute(candidate, number):
        outcome = (target_outcomes or {}).get(number, Outcome.FAILED)
        target = TestExecution('target', outcome, 0 if outcome is Outcome.PASSED else 1,
                               stderr='AssertionError: boundary mismatch', duration_seconds=.25)
        passing = control_passes_after is not None and number >= control_passes_after
        control = TestExecution('control', Outcome.PASSED if passing else Outcome.FAILED,
                                0 if passing else 1, stderr='AssertionError: control boundary mismatch',
                                duration_seconds=.25)
        return PairObservation(fixtures.ISSUE.instance_id, number, target, control)
    return execute


class V19TargetCheckpointTests(unittest.TestCase):
    def test_aligned_checkpoint_guides_control_repair_but_requires_new_review(self):
        run, record, calls, executed = v7.run_case(profile='v19', execute_override=observe(3))
        self.assertEqual(run.status, 'accepted_on_buggy_revision')
        self.assertEqual(run.usage.calls, 4)
        self.assertEqual(executed, [1, 3])
        self.assertEqual([e['state'] for e in record['attempts']],
                         ['target_review_candidate', 'aligned', 'mechanical_candidate', 'aligned'])
        feedback = json.loads(calls[2]['input'])['untrusted_revision_context']['feedback']
        self.assertFalse(feedback['target_quality_checkpoint']['pair_accepted'])
        self.assertEqual(feedback['target_quality_checkpoint']['target_alignment'], 'aligned')
        self.assertIn('control still fails', feedback['next_action'])
        self.assertTrue(accepted_run_to_issue_result(record).generation_accepted)
        self.assertNotEqual(record['attempts'][1]['source_attempt'], record['attempts'][3]['source_attempt'])

    def test_two_aligned_target_reviews_with_failing_controls_never_accept(self):
        run, record, _, executed = v7.run_case(profile='v19', execute_override=observe())
        self.assertEqual(executed, [1, 3])
        self.assertEqual(run.status, 'revision_limit_reached')
        self.assertFalse(rejected_run_to_issue_result(record).generation_accepted)
        record['status'] = 'accepted_on_buggy_revision'
        with self.assertRaises(ValueError): accepted_run_to_issue_result(record)

    def test_negative_checkpoint_revises_the_target_and_binds_fresh_source(self):
        first = json.loads(fixtures.response('differential', profile='v19')['output'][0]['content'][0]['text'])
        second = deepcopy(first); second['target_test'] += '# repaired target\n'
        run, record, calls, _ = v7.run_case(profile='v19', verdicts=('misaligned', 'aligned'),
            candidates=[first, second], execute_override=observe(3))
        self.assertTrue(accepted_run_to_issue_result(record).generation_accepted)
        feedback = json.loads(calls[2]['input'])['untrusted_revision_context']['feedback']
        self.assertEqual(feedback['target_quality_checkpoint']['target_alignment'], 'misaligned')
        self.assertNotEqual(record['attempts'][1]['evidence_sha256'], record['attempts'][3]['evidence_sha256'])

    def test_missing_checkpoint_and_forged_mechanical_state_are_rejected(self):
        _, record, _, _ = v7.run_case(profile='v19', execute_override=observe(3))
        altered = deepcopy(record); altered['attempts'][0]['state'] = 'mechanical_candidate'
        with self.assertRaises(ValueError): accepted_run_to_issue_result(altered)
        altered = deepcopy(record); altered['attempts'].pop(1)
        with self.assertRaises(ValueError): accepted_run_to_issue_result(altered)
        altered = deepcopy(record)
        altered['attempts'][3]['source_attempt'] = 1
        altered['attempts'][3]['evidence_sha256'] = altered['attempts'][1]['evidence_sha256']
        with self.assertRaises(ValueError): accepted_run_to_issue_result(altered)

    def test_fixed_finalization_requires_checkpoint_and_final_review_settlement(self):
        from differential_feedback.fixed_verification import freeze_accepted_target
        _, record, _, _ = v7.run_case(profile='v19', execute_override=observe(3))
        record.update(base_commit=fixtures.ISSUE.base_commit, image_id=fixtures.IMAGE)
        raw = json.dumps(record).encode('utf-8')
        arguments = dict(expected_issue_id=fixtures.ISSUE.instance_id,
                         expected_base_commit=fixtures.ISSUE.base_commit,
                         expected_image_id=fixtures.IMAGE, frozen_sha256=sha256(raw).hexdigest())
        for missing in ('resp_review_1', 'resp_review_2'):
            ledger = Mock()
            ledger.has_settled_response.side_effect = lambda _i, _h, response, _c: response != missing
            with self.assertRaisesRegex(ValueError, 'settled request'):
                freeze_accepted_target(raw, ledger, **arguments)
        ledger = Mock(); ledger.has_settled_response.return_value = True
        self.assertEqual(freeze_accepted_target(raw, ledger, **arguments).target_source,
                         fixtures.PAIR['target_test'])

    def test_checkpoint_contract_repair_cannot_spend_past_four_calls(self):
        run, record, _, executed = v7.run_case(profile='v19', execute_override=observe(),
            reviewer_override=scripted_reviews(['quote', 'valid']))
        self.assertEqual(run.usage.calls, 3)
        self.assertEqual(executed, [1])
        self.assertEqual(run.status, 'alignment_review_budget_exhausted')
        rejected_run_to_issue_result(record)

    def test_checkpoint_eligibility_excludes_unknown_results_and_bad_exits(self):
        failed = TestExecution('target', Outcome.FAILED, 1)
        control = TestExecution('control', Outcome.FAILED, 1)
        self.assertTrue(checkpoint_eligible(failed, control))
        self.assertFalse(checkpoint_eligible(failed, None))
        for outcome in (Outcome.PASSED, Outcome.ERROR, Outcome.TIMEOUT, Outcome.SKIPPED):
            self.assertFalse(checkpoint_eligible(replace(failed, outcome=outcome), control))
            self.assertFalse(checkpoint_eligible(failed, replace(control, outcome=outcome)))
        self.assertFalse(checkpoint_eligible(replace(failed, exit_code=0), control))
        self.assertFalse(checkpoint_eligible(failed, replace(control, exit_code=2)))
        self.assertFalse(checkpoint_eligible(replace(failed, stderr='returncode=5; no tests ran'), control))

    def test_passing_or_inverted_pairs_do_not_trigger_checkpoint(self):
        for executor in (observe(None, {1: Outcome.PASSED, 2: Outcome.PASSED, 3: Outcome.PASSED}),
                         observe(1, {1: Outcome.PASSED, 2: Outcome.PASSED, 3: Outcome.PASSED})):
            run, record, _, _ = v7.run_case(profile='v19', execute_override=executor)
            self.assertFalse(any(e['kind'] == 'alignment_review' for e in record['attempts']))
            rejected_run_to_issue_result(record)

    def test_blinding_and_legacy_scheduling_are_preserved(self):
        _, record, calls, _ = v7.run_case(profile='v19', execute_override=observe(3))
        for index in (1, 3):
            self.assertNotIn('control_test', calls[index]['input'])
            self.assertNotIn('target_quality_checkpoint', calls[index]['input'])
        for profile in ('v17', 'v18'):
            run, old, _, executed = v7.run_case(profile=profile, execute_override=observe())
            self.assertEqual(executed, [1, 2, 3])
            self.assertEqual(run.usage.calls, 3)
            self.assertFalse(any(e['kind'] == 'alignment_review' for e in old['attempts']))
            rejected_run_to_issue_result(old)
        for arm in ('pair', 'target'):
            for phase in ('generation', 'revision'):
                self.assertEqual((fixtures.ROOT/f'prompts/{arm}_{phase}_issue_only_v19.txt').read_bytes(),
                                 (fixtures.ROOT/f'prompts/{arm}_{phase}_issue_only_v18.txt').read_bytes())

    def test_cli_collection_calibration_batch_source_and_archive(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self, profile='v19')
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self, profile='v19', repair_first_review=True)
        bundle = build_v4_input_bundle(fixtures.ROOT, {'study_id':'checkpoint', 'validation_profile':'v19',
            'instance_ids':['pytest-dev__pytest-5692']})
        self.assertIn('src/differential_feedback/target_checkpoint.py', bundle['implementation_sha256'])
        import test_run_study as batch
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self, profile='v19')
        import test_github_source_cohort as sources
        check = sources.GithubSourceCohortTests(); check.setUp()
        try: check.test_v5_source_gate_binds_profile_and_rejects_prior_v5_run(profile='v19')
        finally: check.doCleanups()


if __name__ == '__main__': unittest.main()
