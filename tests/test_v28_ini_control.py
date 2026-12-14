"""Source-bound INI intervention, budget scheduling and full audit integration."""
from copy import deepcopy
import json
import unittest

import test_v5_repair as fixtures
import test_v7_review as v7
from differential_feedback.ini_control import construct_ini_pair, ini_values, ini_revision_context
from differential_feedback.binding_control import construct_binding_pair
from differential_feedback.models import Outcome, PairObservation, TestExecution
from differential_feedback.reviewed_workflow import _quality
from differential_feedback.run_records import accepted_run_to_issue_result, rejected_run_to_issue_result


def logging_proposal():
    # Minimal regression derived from the observed failure; no paid archive is
    # required to test the new constructor and its data-flow boundary.
    source='''import subprocess
import sys

def test_logging(tmp_path):
    config_text = "[pytest]\\nlog_cli=true\\n"
    inner = tmp_path / "test_inner.py"
    inner.write_text("def test_inner():\\n    assert True\\n")
    config = tmp_path / "pytest.ini"
    config.write_text(config_text)
    result = subprocess.run([sys.executable, "-m", "pytest", "-c", str(config), str(inner)], capture_output=True, text=True)
    assert result.returncode == 0
    assert "demo.module" in result.stdout
'''
    return {'target_test':source,'control_edit':{'binding':'config_text','literal_type':'pytest_ini',
        'value':'[pytest]\nlog_cli=true\nlog_cli_format=%(levelname)-8s %(name)s:%(filename)s:%(lineno)d %(message)s\n'},
        'intended_delta':'Configure the supported output format while preserving the logger-name invariant.',
        'expected_buggy_behavior':{'target':'fails','control':'passes'}}


class V28IniTests(unittest.TestCase):
    def test_actual_rejected_logging_input_is_constructed_without_changing_target(self):
        proposal=logging_proposal(); original=deepcopy(proposal)
        pair,codes=construct_ini_pair(proposal)
        self.assertFalse(codes)
        self.assertEqual(proposal,original)
        self.assertEqual(pair['target_test'],proposal['target_test'])
        self.assertEqual(pair['target_test'].count('\n'),pair['control_test'].count('\n'))
        self.assertTrue(_quality(pair,'differential','v28',proposal).valid)
        legacy=deepcopy(proposal);legacy['control_edit']['literal_type']='str'
        self.assertEqual(construct_binding_pair(legacy)[1],('control_binding_missing',))
        self.assertEqual(ini_values(proposal['control_edit']['value'])['log_cli_format'],
            '%(levelname)-8s %(name)s:%(filename)s:%(lineno)d %(message)s')

    def test_ambiguous_or_executable_payloads_and_multiple_options_fail_closed(self):
        for value in ['[pytest]\nlog_cli=true\nlog_cli=false\n',
                '[DEFAULT]\nlog_cli_format=x\n[pytest]\nlog_cli=true\n',
                '[pytest]\nlog_cli=true\n[other]\nx=1\n',
                '[pytest]\nlog_cli=true\nlog_cli_format=x\n  continuation\n',
                '[pytest]\nlog_cli=true\nassert False\n',
                '[pytest]\nlog_cli=false\nlog_cli_format=x\n',
                '[pytest]\nlog_cli=true\naddopts=--help\n',
                '[pytest]\nlog_cli=true\n', '[pytest]\nx='+('a'*513)]:
            proposal=logging_proposal();proposal['control_edit']['value']=value
            pair,codes=construct_ini_pair(proposal)
            self.assertEqual(codes,('control_ini_unsupported',),value[:80])
            self.assertEqual(pair['target_test'],pair['control_test'])

    def test_file_and_consumer_binding_reject_aliases_rebinding_and_python_files(self):
        base=logging_proposal()
        for before,after in [('config.write_text(config_text)','alias = config_text\n    config.write_text(alias)'),
                ('config.write_text(config_text)','config_text = "[pytest]\\n"\n    config.write_text(config_text)'),
                ('tmp_path / "pytest.ini"','tmp_path / "test_injected.py"'),
                ('"-c", str(config)','"-c", "other.ini"'),
                ('"-c", str(config)','"--", "-c", str(config)'),
                ('config.write_text(config_text)','if True:\n        config.write_text(config_text)'),
                ('config.write_text(config_text)','config.write_text(config_text)\n    print(config)'),
                ('config.write_text(config_text)','config.write_text(config_text)\n    config.unlink()'),
                ('import subprocess','import subprocess as subprocess'),
                ('config.write_text(config_text)','str = lambda value: value\n    config.write_text(config_text)'),
                ('config.write_text(config_text)','subprocess.run = lambda *a, **k: None\n    config.write_text(config_text)')]:
            proposal=deepcopy(base);self.assertIn(before,proposal['target_test'])
            proposal['target_test']=proposal['target_test'].replace(before,after)
            self.assertEqual(construct_ini_pair(proposal)[1],('control_ini_unsupported',),(before,after))

    def test_constructor_does_not_replace_child_python_or_allow_changed_oracles(self):
        proposal=logging_proposal();proposal['control_edit']['binding']='inner'
        self.assertEqual(construct_ini_pair(proposal)[1],('control_ini_unsupported',))
        proposal=logging_proposal();pair,codes=construct_ini_pair(proposal);self.assertFalse(codes)
        pair['control_test']=pair['control_test'].replace('assert result.returncode == 0','assert result.returncode != 0')
        with self.assertRaises(ValueError):_quality(pair,'differential','v28',proposal)

    def test_ini_candidate_runs_and_review_evidence_reconstructs_exact_control(self):
        proposal=logging_proposal()
        run,record,calls,executed=v7.run_case(profile='v28',candidates=[proposal])
        self.assertEqual(run.status,'accepted_on_buggy_revision')
        self.assertEqual(executed,[1])
        contrast=json.loads(calls[1]['input'])['untrusted_revision_context']['alignment_evidence']['paired_contrast']
        self.assertEqual(contrast['control_edit']['literal_type'],'pytest_ini')
        self.assertEqual(contrast['intervention']['binding'],'config_text')
        accepted_run_to_issue_result(record)
        changed=deepcopy(record);changed['attempts'][0]['analysis']['pair_edit_proposal']['control_edit']['value']+='log_format=x\n'
        with self.assertRaises(ValueError):accepted_run_to_issue_result(changed)

    def test_failed_ini_proposal_repair_catalogue_exposes_its_actual_data_binding(self):
        bad=logging_proposal();bad['control_edit']['binding']='missing'
        good=logging_proposal()
        run,record,calls,_=v7.run_case(profile='v28',candidates=[bad,good])
        self.assertEqual(run.status,'accepted_on_buggy_revision')
        repair=json.loads(calls[1]['input'])['untrusted_revision_context']['feedback']['binding_control_repair']
        self.assertIn({'binding':'config_text','literal_type':'pytest_ini'},repair['available_ini_bindings'])
        accepted_run_to_issue_result(record)

    def test_late_both_fail_preserves_generation_and_fresh_review_budget(self):
        good=json.loads(fixtures.response('differential',profile='v28')['output'][0]['content'][0]['text'])
        bad=deepcopy(good);bad['control_edit']['binding']='missing'
        def execute(candidate,number):
            return PairObservation(fixtures.ISSUE.instance_id,number,
                TestExecution('target',Outcome.FAILED,1,stderr='AssertionError: boundary mismatch'),
                TestExecution('control',Outcome.FAILED if number==2 else Outcome.PASSED,
                    1 if number==2 else 0,stderr='AssertionError: boundary mismatch' if number==2 else ''))
        for profile,expected in [('v27','alignment_review_budget_exhausted'),('v28','accepted_on_buggy_revision')]:
            run,record,calls,executed=v7.run_case(profile=profile,candidates=[bad,good],execute_override=execute)
            self.assertEqual(run.status,expected)
            if profile in {'v28', 'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36'}:
                self.assertEqual([e['kind'] for e in record['attempts']],['generation']*3+['alignment_review'])
                self.assertEqual(executed,[2,3]);accepted_run_to_issue_result(record)
            else:rejected_run_to_issue_result(record)

    def test_early_both_fail_can_review_and_still_requires_a_new_pair(self):
        def execute(candidate,number):
            return PairObservation(fixtures.ISSUE.instance_id,number,
                TestExecution('target',Outcome.FAILED,1,stderr='AssertionError: boundary mismatch'),
                TestExecution('control',Outcome.FAILED if number==1 else Outcome.PASSED,
                    1 if number==1 else 0,stderr='AssertionError: boundary mismatch' if number==1 else ''))
        run,record,calls,_=v7.run_case(profile='v28',verdicts=('misaligned','aligned'),execute_override=execute)
        self.assertEqual(run.status,'accepted_on_buggy_revision')
        self.assertEqual(record['attempts'][0]['state'],'target_review_candidate')
        accepted_run_to_issue_result(record)
        self.assertEqual(len(calls),4)

    def test_cli_collection_batch_and_frozen_contract(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self,profile='v28')
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self,profile='v28',repair_first_review=True)
        import test_run_study as batch
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self,profile='v28')

    def test_calibration_keeps_control_assessments_separate_from_target_decisions(self):
        from hashlib import sha256
        from differential_feedback.review_calibration import build_calibration_materials
        runs=[]
        for arm in ('baseline','differential'):
            _,record,_,_=v7.run_case(arm=arm,profile='v28')
            runs.append((sha256(json.dumps(record).encode()).hexdigest(),record))
        materials=build_calibration_materials(runs,'a'*64)
        rows={row['configuration']:row for row in materials['index']['entries']}
        self.assertEqual(rows['baseline']['machine_control_assessment'],'not_assessed')
        self.assertEqual(rows['differential']['machine_control_assessment'],'valid')
        self.assertEqual(rows['differential']['review_scope'],'target_and_control')
        self.assertTrue(all(row['verdict']=='' for row in materials['worksheet']['judgments']))


if __name__=='__main__':unittest.main()
