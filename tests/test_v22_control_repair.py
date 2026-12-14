"""Source-bound repair memory, real failure regressions and unchanged gates."""
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import test_v5_repair as fixtures
import test_v7_review as v7
from differential_feedback.candidate import parse_candidate_object
from differential_feedback.control_repair_memory import control_repair_context, structural_edits
from differential_feedback.contrast_evidence import code_fingerprint
from differential_feedback.models import Outcome, PairObservation, TestExecution
from differential_feedback.quality_policy import validate_pair_v20
from differential_feedback.run_records import accepted_run_to_issue_result
from differential_feedback.study_inputs import build_v4_input_bundle


def archived(issue):
    p=next((fixtures.ROOT/'runs/generation').glob(f'*{issue}-run-v21-*.json'))
    return json.loads(p.read_text())


def static_context(event):
    return {'previous_candidate':event['analysis']['candidate'], 'feedback':{
        'kind':'static_validation','findings':event['analysis']['validation']['findings']}}


def proposal(after='f(1)'):
    return {k:v for k,v in fixtures.PAIR.items() if k!='control_test'} | {
        'control_edit':{'before':'f(0)','after':after}}


class V22ControlRepairTests(unittest.TestCase):
    def test_archived_repr_failure_identifies_inner_statement_replacement(self):
        r=archived('7168');e=r['attempts'][0]
        cue=structural_edits(e['analysis']['candidate'])
        edit=cue['edits'][0]
        self.assertEqual((edit['scope'],edit['target_node'],edit['control_node']),('__repr__','Raise','Return'))
        self.assertIn('.embedded.',edit['path'])
        context=control_repair_context(static_context(e),[e],calls_remaining=3,generations_remaining=3)
        self.assertIn('identical shared method/control-flow bodies',context['feedback']['control_contract_repair']['next_action'])
        self.assertFalse(validate_pair_v20(parse_candidate_object(e['analysis']['candidate'])).valid)

    def test_archived_bytes_repair_retains_actual_typeerror_and_review_binding(self):
        r=archived('5495');e=r['attempts'][-1];original=deepcopy(r)
        context=control_repair_context(static_context(e),r['attempts'],calls_remaining=1,generations_remaining=2)
        repair=context['feedback']['control_contract_repair']
        self.assertEqual(len(repair['syntax']['edits']),2)
        self.assertEqual(repair['control_execution_cues']['reported_exceptions'][0]['reported_exception'],'TypeError')
        self.assertEqual(repair['control_execution_cues']['source_generation_call'],1)
        self.assertEqual(repair['last_target_review']['verdict'],'aligned')
        self.assertEqual(repair['last_target_review']['target_sha256'],sha256(r['attempts'][0]['analysis']['candidate']['target_test'].encode()).hexdigest())
        self.assertEqual(r,original)
        self.assertIn('historical',repair['last_target_review']['interpretation'])

    def test_recurring_support_limit_and_structural_repeats_are_explicit(self):
        r=archived('7168');events=r['attempts'][:2]
        context=control_repair_context(static_context(events[-1]),events,calls_remaining=2,generations_remaining=2)
        repair=context['feedback']['control_contract_repair']
        self.assertEqual(repair['recurring_static_codes'],['control_shared_structure_changed'])
        self.assertTrue(repair['reconsider_hypothesis'])
        self.assertEqual(context['feedback']['revision_guidance']['version'],3)
        # Comments and rationales do not disguise an identical executable attempt.
        altered=deepcopy(events[0]);altered['number']=2
        altered['analysis']['candidate']['target_test']='# cosmetic\n'+altered['analysis']['candidate']['target_test']
        context=control_repair_context(static_context(altered),[events[0],altered],calls_remaining=2,generations_remaining=2)
        self.assertEqual(context['feedback']['revision_guidance']['prior_generations'][1]['structural_repeat_of_generation'],1)

    def test_single_trigger_representation_passes_without_raise_return_exemption(self):
        inner='''bad_repr = {trigger}
class Broken:
    def __repr__(self):
        if bad_repr:
            raise RuntimeError('repr failed')
        return 'Broken()'
def test_inner():
    assert Broken().missing
'''
        template=('import subprocess\nimport sys\n\ndef test_repr(tmp_path):\n'
                  '    path = tmp_path / "test_inner.py"\n'
                  '    path.write_text({source!r})\n'
                  '    result = subprocess.run([sys.executable, "-m", "pytest", str(path)], capture_output=True, text=True)\n'
                  '    assert result.returncode == 1\n'
                  '    assert "INTERNALERROR" not in result.stdout\n')
        pair=fixtures.PAIR|{'target_test':template.format(source=inner.format(trigger=True)),
                            'control_test':template.format(source=inner.format(trigger=False))}
        self.assertTrue(validate_pair_v20(parse_candidate_object(pair)).valid)
        self.assertEqual(structural_edits(pair)['edits'][0]['kind'],'literal_change')

    def test_bounds_malformed_programs_and_no_source_execution(self):
        self.assertEqual(structural_edits({'target_test':'broken (','control_test':'x'})['status'],'unsupported')
        self.assertEqual(structural_edits({'target_test':'x'*20001,'control_test':'x'})['status'],'unsupported')
        source='raise RuntimeError("must not execute")\n'+''.join(f'x{i}={{value}}\n' for i in range(30))
        cue=structural_edits({'target_test':source.format(value=1),'control_test':source.format(value=2)})
        self.assertEqual(len(cue['edits']),4);self.assertTrue(cue['truncated'])
        self.assertLessEqual(len(json.dumps(cue,ensure_ascii=True)),8000)
        for p in ['control_repair_memory.py']:
            ast.parse((fixtures.ROOT/'src/differential_feedback'/p).read_text(),feature_version=(3,10))

    def test_workflow_keeps_execution_evidence_after_static_rejection(self):
        def execute(_,number):
            passing=number==1
            return PairObservation(fixtures.ISSUE.instance_id,number,
                TestExecution('target',Outcome.PASSED if passing else Outcome.FAILED,0 if passing else 1,stderr='boundary mismatch'),
                TestExecution('control',Outcome.PASSED,0))
        run,record,calls,executed=v7.run_case(profile='v22',candidates=[proposal(),proposal('g(1)'),proposal()],execute_override=execute)
        self.assertEqual(run.status,'accepted_on_buggy_revision');self.assertEqual(executed,[1,3])
        feedback=json.loads(calls[2]['input'])['untrusted_revision_context']['feedback']
        self.assertEqual(feedback['last_execution_witness']['source_generation_call'],1)
        self.assertEqual(feedback['last_execution_witness']['source_code_sha256'],code_fingerprint(record['attempts'][0]['analysis']['candidate']))
        self.assertTrue(feedback['last_execution_witness']['historical_details_retained'])
        self.assertIn('control_contract_repair',feedback)
        self.assertNotIn('control_contract_repair',calls[-1]['input'])
        accepted_run_to_issue_result(record)

    def test_rehashed_tampered_witness_does_not_pass_artifact_replay(self):
        _,record,_,_=v7.run_case(profile='v22',verdicts=('misaligned','aligned'))
        request=record['attempts'][2]['request'];data=json.loads(request['input'])
        data['untrusted_revision_context']['feedback']['control_contract_repair']['source_code_sha256']='0'*64
        request['input']=json.dumps(data,ensure_ascii=False)
        record['attempts'][2]['request_sha256']=sha256(json.dumps(request,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
        with self.assertRaisesRegex(ValueError,'reconstructed input'):accepted_run_to_issue_result(record)

    def test_baseline_retains_target_history_and_reviewer_stays_blinded(self):
        _,record,calls,_=v7.run_case('baseline',profile='v22',verdicts=('misaligned','aligned'))
        feedback=json.loads(calls[2]['input'])['untrusted_revision_context']['feedback']
        self.assertEqual(set(feedback['last_execution_witness']['members']),{'target'})
        self.assertNotIn('control_contract_repair',feedback)
        for call in (calls[1],calls[3]):
            self.assertNotIn('last_execution_witness',call['input'])
            self.assertNotIn('control_test',call['input'])
        accepted_run_to_issue_result(record)

    def test_legacy_v21_revision_memory_is_unchanged(self):
        _,record,calls,_=v7.run_case(profile='v21',verdicts=('misaligned','aligned'))
        feedback=json.loads(calls[2]['input'])['untrusted_revision_context']['feedback']
        self.assertEqual(feedback['revision_guidance']['version'],1)
        self.assertNotIn('control_contract_repair',feedback)
        self.assertNotIn('last_execution_witness',feedback)
        accepted_run_to_issue_result(record)

    def test_cli_collection_calibration_and_batch_integration(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self,profile='v22')
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self,profile='v22',repair_first_review=True)
        import test_run_study as batch
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self,profile='v22')

    def test_frozen_inputs_bind_new_module_same_prompts_model_and_context(self):
        common={'study_id':'repair','instance_ids':['pytest-dev__pytest-7168']}
        old=build_v4_input_bundle(fixtures.ROOT,common|{'validation_profile':'v21'})
        new=build_v4_input_bundle(fixtures.ROOT,common|{'validation_profile':'v22'})
        self.assertIn('src/differential_feedback/control_repair_memory.py',new['implementation_sha256'])
        self.assertEqual(old['model_settings'],new['model_settings'])
        self.assertEqual(old['implementation_sha256']['src/differential_feedback/context_grounding.py'],new['implementation_sha256']['src/differential_feedback/context_grounding.py'])
        for name in ['pair_generation_issue_only','pair_revision_issue_only','target_generation_issue_only','target_revision_issue_only','issue_alignment_review']:
            self.assertEqual((fixtures.ROOT/f'prompts/{name}_v21.txt').read_bytes(),(fixtures.ROOT/f'prompts/{name}_v22.txt').read_bytes())


if __name__=='__main__':unittest.main()
