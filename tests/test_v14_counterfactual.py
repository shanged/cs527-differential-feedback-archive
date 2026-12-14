"""Source-bound repair context, legacy replay and complete v14 workflow checks."""
from copy import deepcopy
from hashlib import sha256
import json
import unittest
from unittest.mock import patch

from differential_feedback.contrast_evidence import describe_contrast, code_fingerprint
from differential_feedback.counterfactual_revision import counterfactual_context
from differential_feedback.models import Outcome, PairObservation, TestExecution
from differential_feedback.run_records import accepted_run_to_issue_result
from differential_feedback.study_inputs import build_v4_input_bundle
import test_v5_repair as fixtures
import test_v7_review as v7


def report_pair():
    source=('import subprocess\nimport sys\n\ndef test_report(tmp_path):\n'
            '    report = tmp_path / {name!r}\n'
            '    result = subprocess.run([sys.executable, "-m", "pytest", "--junitxml=" + str(report)])\n'
            '    assert result.returncode == 0\n')
    return {**fixtures.PAIR,'target_test':source.format(name='target.xml'),
            'control_test':source.format(name='control.xml')}


class V14CounterfactualTests(unittest.TestCase):
    def test_output_path_edit_is_advisory_not_semantic_rejection(self):
        cue=describe_contrast(report_pair())
        self.assertEqual(cue['status'],'observed_syntax')
        self.assertEqual(len(cue['edits']),1)
        self.assertEqual(cue['edits'][0]['binding'],'report')
        self.assertEqual(cue['edits'][0]['role'],'junit_output_path_reference')
        self.assertEqual(cue['edits'][0]['target_line'],5)
        self.assertIn('may themselves be relevant',cue['interpretation'])

    def test_input_change_is_not_mislabeled_as_output_path(self):
        cue=describe_contrast(fixtures.PAIR)
        self.assertEqual(cue['edits'][0]['role'],'unclassified_input_or_structure')

    def test_repeated_comments_are_structurally_equal_but_trigger_changes_are_not(self):
        other=deepcopy(fixtures.PAIR);other['target_test']='# cosmetic\n'+other['target_test']
        self.assertNotEqual(code_fingerprint(other),code_fingerprint(fixtures.PAIR))
        self.assertEqual(code_fingerprint(other,structural=True),code_fingerprint(fixtures.PAIR,structural=True))
        other['target_test']=fixtures.SOURCE.format(2)
        self.assertNotEqual(code_fingerprint(other,structural=True),code_fingerprint(fixtures.PAIR,structural=True))

    def test_advisory_cues_are_bounded_and_unsupported_is_unknown(self):
        invalid=deepcopy(fixtures.PAIR);invalid['target_test']='not python ('
        self.assertEqual(describe_contrast(invalid)['status'],'unsupported')
        self.assertEqual(describe_contrast({'target_test':'x'*20001})['status'],'unsupported')
        source='def test_case():\n'+''.join('    value'+str(i)+' = {value}\n' for i in range(20))
        cue=describe_contrast({'target_test':source.format(value=1),'control_test':source.format(value=2)})
        self.assertEqual(len(cue['edits']),4);self.assertTrue(cue['edits_truncated'])
        self.assertLess(len(json.dumps(cue)),8000)

    def test_retained_witness_survives_static_repair_and_binds_its_original_source(self):
        bad=deepcopy(fixtures.PAIR);bad['target_test']='def test_broken(:\n'
        def execute(_,number):
            return PairObservation(fixtures.ISSUE.instance_id,number,
                TestExecution('target',Outcome.FAILED,1,stderr='boundary mismatch'),
                TestExecution('control',Outcome.FAILED if number==1 else Outcome.PASSED,1 if number==1 else 0,stderr='shared unmet prerequisite'))
        _,record,calls,_=v7.run_case(profile='v14',candidates=[fixtures.PAIR,bad,fixtures.PAIR],execute_override=execute)
        feedback=json.loads(calls[2]['input'])['untrusted_revision_context']['feedback']
        self.assertEqual(feedback['kind'],'static_validation')
        witness=feedback['last_execution_witness']
        self.assertEqual(witness['source_generation_call'],1)
        self.assertEqual(witness['source_code_sha256'],code_fingerprint(fixtures.PAIR))
        self.assertIn('shared unmet prerequisite',witness['members']['control']['failure_excerpt'])
        self.assertTrue(witness['historical_details_retained'])
        self.assertEqual(feedback['control_viability_evidence']['status'],'not_demonstrated_both_failed')
        self.assertEqual(feedback['revision_guidance']['version'],2)
        accepted_run_to_issue_result(record)

    def test_witness_cannot_be_rebound_by_editing_and_rehashing_the_request(self):
        _,record,calls,_=v7.run_case(profile='v14',verdicts=('misaligned','aligned'))
        request=record['attempts'][2]['request'];supplied=json.loads(request['input'])
        supplied['untrusted_revision_context']['feedback']['last_execution_witness']['source_generation_call']=99
        request['input']=json.dumps(supplied,ensure_ascii=False)
        record['attempts'][2]['request_sha256']=sha256(json.dumps(request,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
        with self.assertRaisesRegex(ValueError,'reconstructed input'):accepted_run_to_issue_result(record)

    def test_pair_memory_does_not_enter_blinded_target_review(self):
        _,record,calls,_=v7.run_case(profile='v14',verdicts=('misaligned','aligned'))
        for call in (calls[1],calls[3]):
            self.assertNotIn('last_execution_witness',call['input'])
            self.assertNotIn('current_contrast',call['input'])
            self.assertNotIn('control_test',call['input'])
        accepted_run_to_issue_result(record)

    def test_matched_baseline_witness_has_no_control_or_contrast(self):
        _,record,calls,_=v7.run_case('baseline',profile='v14',verdicts=('misaligned','aligned'))
        feedback=json.loads(calls[2]['input'])['untrusted_revision_context']['feedback']
        self.assertEqual(set(feedback['last_execution_witness']['members']),{'target'})
        self.assertFalse(feedback['last_execution_witness']['historical_details_retained'])
        self.assertNotIn('failure_excerpt',feedback['last_execution_witness']['members']['target'])
        self.assertNotIn('current_contrast',feedback)
        self.assertNotIn('control_viability_evidence',feedback)
        accepted_run_to_issue_result(record)

    def test_legacy_v13_request_stays_unchanged(self):
        _,record,calls,_=v7.run_case(profile='v13',verdicts=('misaligned','aligned'))
        self.assertNotIn('last_execution_witness',calls[2]['input'])
        self.assertNotIn('current_contrast',calls[2]['input'])
        self.assertEqual(json.loads(calls[2]['input'])['untrusted_revision_context']['feedback']['revision_guidance']['version'],1)
        accepted_run_to_issue_result(record)

    def test_cli_source_lock_and_complete_study(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self,profile='v14')
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self,profile='v14',repair_first_review=True)
        bundle=build_v4_input_bundle(fixtures.ROOT,{'study_id':'v14_mock','validation_profile':'v14','instance_ids':['pytest-dev__pytest-8365']})
        self.assertIn('src/differential_feedback/contrast_evidence.py',bundle['implementation_sha256'])
        self.assertIn('src/differential_feedback/counterfactual_revision.py',bundle['implementation_sha256'])

    def test_v14_batch_and_source_declaration_gates(self):
        import test_run_study as batch
        import test_github_source_cohort as sources
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self,profile='v14')
        check=sources.GithubSourceCohortTests();check.setUp()
        try:check.test_v5_source_gate_binds_profile_and_rejects_prior_v5_run(profile='v14')
        finally:check.doCleanups()

    def test_unrelated_junit_string_is_not_treated_as_an_output_argument(self):
        pair=report_pair()
        for key in ('target_test','control_test'):
            pair[key]=pair[key].replace('subprocess.run','unknown.run')
        self.assertEqual(describe_contrast(pair)['edits'][0]['role'],'unclassified_input_or_structure')

    def test_sequence_change_and_non_ascii_names_remain_bounded(self):
        pair={'target_test':'def test_case():\n    args = ["根", "-q"]\n',
              'control_test':'def test_case():\n    args = ["根"]\n'}
        result=describe_contrast(pair)
        self.assertEqual(result['edits'][0]['kind'],'sequence_length_change')
        huge=deepcopy(fixtures.PAIR);huge['target_test']='def test_case():\n    assert '+repr('根'*5000)+'\n'
        self.assertLess(len(json.dumps(describe_contrast(huge),ensure_ascii=True)),8000)


if __name__=='__main__':unittest.main()
