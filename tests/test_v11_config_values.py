"""The actual v10 CLI KEY=VALUE falsely parsed as a Python assignment."""

import json
import unittest

from differential_feedback.candidate import parse_candidate_object
from differential_feedback.alignment_review import build_alignment_evidence, prepare_alignment_request
from differential_feedback.models import TestExecution, Outcome
from differential_feedback.control_contrast import audit_control_contrast
from differential_feedback.quality_policy import validate_pair_v10, validate_pair_v11
from differential_feedback.run_records import accepted_run_to_issue_result
from differential_feedback.study_inputs import build_v4_input_bundle
import test_v5_repair as fixtures
import test_v7_review as v7
from test_v10_workflow import source


class V11ConfigValueTests(unittest.TestCase):
    def test_same_key_cli_value_is_data_not_an_embedded_assignment(self):
        for flag in ('-o','--override-ini'):
            target = source(f', "{flag}", "junit_family=xunit1"')
            control = target.replace('=xunit1','=xunit2')
            pair = parse_candidate_object(dict(fixtures.PAIR, target_test=target, control_test=control))
            self.assertFalse(validate_pair_v10(pair).valid)
            self.assertTrue(validate_pair_v11(pair).valid)
            self.assertTrue(validate_pair_v11(parse_candidate_object(dict(fixtures.PAIR,
                target_test=control,control_test=target))).valid)

    def test_different_key_extra_edits_terminator_and_other_operations_remain_blocked(self):
        original = source(', "-o", "junit_family=xunit1"')
        changed = original.replace('=xunit1','=xunit2')
        examples = ((original, changed.replace('junit_family=','another_key=')),
                    (original, changed.replace('== 0','== 1')),
                    (original, changed.replace('subprocess.run','subprocess.Popen')),
                    (source(', "--", "-o", "x=y"'),source(', "--", "-o", "x=z"')),
                    ('args=["-o", "x=y"]','args=["-o", "x=z"]'),
                    ('path.write_text("x=y")','path.write_text("x=z")'),
                    (original+'\nx=1\n',changed+'\nx=2\n'),
                    (source(', "-o", "x=y", "-o", "a=b"'),source(', "-o", "x=z", "-o", "a=c"')))
        for left,right in examples:
            self.assertTrue(audit_control_contrast(left,right,allow_literal_list_edit=True,
                allow_pytest_option_group=True,allow_pytest_config_value=True),(left,right))

    def test_cli_both_arms_remain_auditable(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self, profile='v11')

    def test_review_feedback_replay_and_shared_budget_are_inherited(self):
        for arm in ('baseline','differential'):
            run,record,calls,_=v7.run_case(arm,profile='v11',verdicts=('misaligned','aligned'))
            self.assertEqual(run.usage.calls,4)
            accepted_run_to_issue_result(record)
            feedback=json.loads(calls[2]['input'])['untrusted_revision_context']['feedback']
            self.assertIn('repair_focus',feedback)

    def test_archives_bind_new_profile_prompts_and_unchanged_review_contract(self):
        fixtures.V5RepairTests.test_v5_input_archive_binds_prompts_implementation_and_profile(self,profile='v11')
        bundle=build_v4_input_bundle(fixtures.ROOT,{'study_id':'v11_mock','validation_profile':'v11',
            'instance_ids':['pytest-dev__pytest-7432']})
        self.assertIn('prompts/issue_alignment_review_v11.txt',bundle['request_files'])
        self.assertIn('src/differential_feedback/contrast_repair.py',bundle['implementation_sha256'])
        execution=TestExecution('target',Outcome.FAILED,1,
            nested_pytest_runs=({'returncode':1,'output_tail':'x'*500},))
        evidence=build_alignment_evidence(fixtures.ISSUE,fixtures.PAIR['target_test'],execution,review_profile='v11')
        self.assertEqual(len(evidence['buggy_execution']['nested_pytest_runs'][0]['output_tail']),500)
        prepare_alignment_request(fixtures.ISSUE,evidence,fixtures.CONFIG,review_profile='v11')

    def test_full_study_collection_finalization_and_calibration(self):
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self,profile='v11')

    def test_batch_and_prospective_github_source_gate(self):
        import test_run_study as batch
        import test_github_source_cohort as sources
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self,profile='v11')
        source_test=sources.GithubSourceCohortTests()
        source_test.setUp()
        try:
            source_test.test_v5_source_gate_binds_profile_and_rejects_prior_v5_run(profile='v11')
        finally:
            source_test.doCleanups()
