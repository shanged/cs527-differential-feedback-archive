"""Cross-process serialization and complete fixed-profile integration."""
from copy import deepcopy
from hashlib import sha256
import json
import os
import subprocess
import sys
import unittest

import test_v5_repair as fixtures
import test_v7_review as v7
from differential_feedback.control_repair_memory import structural_edits
from differential_feedback.run_records import accepted_run_to_issue_result
from differential_feedback.models import Outcome, PairObservation, TestExecution
from differential_feedback.study_inputs import build_v4_input_bundle


class V23DeterministicRepairTests(unittest.TestCase):
    def test_actual_interrupted_list_diagnostic_is_deterministic_across_processes(self):
        path=next((fixtures.ROOT/'runs/generation').glob('*7432-run-v22-*.json'))
        run=json.loads(path.read_text());candidate=run['attempts'][0]['analysis']['candidate']
        expected=structural_edits(candidate)
        self.assertEqual(expected['edits'][0]['kind'],'sequence_length_change')
        self.assertNotIn('object at 0x',json.dumps(expected))
        for _ in range(5):self.assertEqual(structural_edits(deepcopy(candidate)),expected)
        env=os.environ.copy();env['PYTHONPATH']=str(fixtures.ROOT/'src');env.pop('OPENAI_API_KEY',None)
        script='import json,sys;from differential_feedback.control_repair_memory import structural_edits;print(json.dumps(structural_edits(json.load(sys.stdin)),sort_keys=True))'
        for _ in range(2):
            result=subprocess.run([sys.executable,'-c',script],input=json.dumps(candidate),
                capture_output=True,text=True,env=env,check=True,timeout=20)
            self.assertEqual(json.loads(result.stdout),expected)
        original=fixtures.ROOT/'runs/validation/v22-control-repair-memory-original.py'
        bundle=json.loads((fixtures.ROOT/'config/studies/v22_control_repair.inputs.json').read_text())
        self.assertEqual(sha256(original.read_bytes()).hexdigest(),bundle['implementation_sha256']['src/differential_feedback/control_repair_memory.py'])

    def test_real_list_contrast_after_checkpoint_replays_complete_artifact(self):
        path=next((fixtures.ROOT/'runs/generation').glob('*7432-run-v22-*.json'))
        bad=json.loads(path.read_text())['attempts'][0]['analysis']['pair_edit_proposal']
        good={k:v for k,v in fixtures.PAIR.items() if k!='control_test'}|{
            'control_edit':{'before':'f(0)','after':'f(1)'}}
        def execute(_,number):
            return PairObservation(fixtures.ISSUE.instance_id,number,
                TestExecution('target',Outcome.FAILED,1,stderr='boundary mismatch'),
                TestExecution('control',Outcome.FAILED if number==1 else Outcome.PASSED,1 if number==1 else 0,stderr='boundary mismatch'))
        run,record,calls,executed=v7.run_case(profile='v23',candidates=[bad,good],
            verdicts=('misaligned','aligned'),execute_override=execute)
        self.assertEqual(run.status,'accepted_on_buggy_revision')
        self.assertEqual(executed,[1,3])
        feedback=json.loads(calls[2]['input'])['untrusted_revision_context']['feedback']
        self.assertEqual(feedback['control_contract_repair']['syntax']['edits'][0]['kind'],'sequence_length_change')
        accepted_run_to_issue_result(record)

    def test_fixed_profile_cli_collection_calibration_batch_and_inputs(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self,profile='v23')
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self,profile='v23',repair_first_review=True)
        import test_run_study as batch
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self,profile='v23')
        common={'study_id':'repair','instance_ids':['pytest-dev__pytest-7432']}
        a=build_v4_input_bundle(fixtures.ROOT,common|{'validation_profile':'v21'})
        b=build_v4_input_bundle(fixtures.ROOT,common|{'validation_profile':'v23'})
        self.assertEqual(a['model_settings'],b['model_settings'])
        self.assertIn('src/differential_feedback/control_repair_memory.py',b['implementation_sha256'])
        for name in ['pair_generation_issue_only','pair_revision_issue_only','target_generation_issue_only','target_revision_issue_only','issue_alignment_review']:
            self.assertEqual((fixtures.ROOT/f'prompts/{name}_v21.txt').read_bytes(),(fixtures.ROOT/f'prompts/{name}_v23.txt').read_bytes())


if __name__=='__main__':unittest.main()
