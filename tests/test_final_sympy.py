"""Final cohort preparation cannot silently turn setup checks into model scores."""
from copy import deepcopy
from pathlib import Path
from dataclasses import asdict
import json
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from differential_feedback import container_executor
from differential_feedback.container_plan import ContainerPlan
from differential_feedback.sympy_executor import sympy_bootstrap,run_sympy_member
from differential_feedback.sympy_reference import reference_check,REFERENCE_BOOTSTRAP
from differential_feedback.spend_ledger import SpendLedger
from differential_feedback.dataset import PublicIssueContext
from differential_feedback.models import Outcome,TestExecution
from differential_feedback.source_context import retrieve_buggy_source_context
import test_v7_review as v7
import test_v5_repair as fixtures

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import run_final_sympy as final
from prepare_final_sympy_batch import cohort_prefix

PLAN=ContainerPlan('sha256:'+'a'*64)
COMMIT='b'*40


class FinalSympyTests(unittest.TestCase):
    def test_opt_in_bootstrap_preserves_shared_guard_and_old_executor(self):
        original=container_executor._BOOTSTRAP
        adapted=sympy_bootstrap()
        compile(adapted,'<test>','exec');compile(REFERENCE_BOOTSTRAP,'<reference>','exec')
        self.assertEqual(container_executor._BOOTSTRAP,original)
        self.assertNotIn('version_source = ',adapted)
        self.assertNotIn('pytest_entrypoints',adapted)
        self.assertIn('fixed_import_mismatch',adapted)
        self.assertIn('Path(actual).resolve() != Path(expected).resolve()',adapted)
        self.assertIn('revision_mismatch',adapted)

    def test_larger_corpus_is_opt_in_and_keeps_model_context_bounded(self):
        issue=PublicIssueContext('sympy__sympy-1','sympy/sympy',COMMIT,'SymPy simplify bug')
        result=SimpleNamespace(process=SimpleNamespace(returncode=0,timed_out=False,output_exceeded=False,
            stdout=json.dumps({'kind':'context','base_commit':COMMIT,'files':[]}).encode()))
        with patch('differential_feedback.source_context.run_fixed_python_container',return_value=result) as run:
            retrieve_buggy_source_context(PLAN,issue,validation_profile='v37',corpus_limit_bytes=60000000)
            self.assertIn('if total > 60000000:',run.call_args.args[1])
            retrieve_buggy_source_context(PLAN,issue,validation_profile='v37')
            self.assertIn('if total > 12000000:',run.call_args.args[1])
            with self.assertRaises(ValueError):retrieve_buggy_source_context(PLAN,issue,validation_profile='v36',corpus_limit_bytes=60000000)

    def test_patch_binding_is_checked_before_execution(self):
        with patch.object(container_executor,'_run_member_payload') as run:
            with self.assertRaises(ValueError):
                run_sympy_member(PLAN,'def test_x():\n    assert True',COMMIT,fixed_patch='bad',fixed_patch_sha256='0'*64)
            run.assert_not_called()
            run_sympy_member(PLAN,'def test_x():\n    assert True',COMMIT)
            self.assertFalse(run.call_args.kwargs['guard_fixed'])
            self.assertEqual(run.call_args.kwargs['trusted_bootstrap'],sympy_bootstrap())

    def test_reference_failure_and_invalid_selectors_never_qualify(self):
        row={'base_commit':COMMIT,'FAIL_TO_PASS':['../../evil'],'patch':'fix','test_patch':'test'}
        with patch('differential_feedback.sympy_reference.run_fixed_python_container') as run:
            self.assertFalse(reference_check(PLAN,row,fixed=False)['ready']);run.assert_not_called()
            row['FAIL_TO_PASS']=['test_regression']
            run.return_value=SimpleNamespace(process=SimpleNamespace(returncode=-1,timed_out=True,output_exceeded=False))
            self.assertFalse(reference_check(PLAN,row,fixed=True)['ready'])

    def test_both_arms_have_equal_limits_and_a_separate_final_allowance(self):
        self.assertEqual(final.LIMITS.max_calls,4)
        self.assertEqual(final.LIMITS.max_cost_usd,.05)
        self.assertEqual(50*2*final.LIMITS.max_cost_usd,5)
        self.assertNotEqual(final.DIRECTORY,final.ROOT/'runs/generation')
        self.assertEqual(len(final.order({'issues':[{},{}]})),4)
        self.assertEqual([a for _,a in final.order({'issues':[{},{}]})],['baseline','differential','differential','baseline'])

    def test_saved_final_arm_cannot_change_context_or_prompt(self):
        item={'public_issue':{'instance_id':'sympy__sympy-1'},'source_context':{'files':[]}}
        bundle={'model_config':{},'limits':{},'prompts':{'target_generation':'initial','target_revision':'revise'}}
        data={'public_issue':item['public_issue'],'configuration':'baseline','buggy_source_context':item['source_context'],
            'model_config':{},'limits':{},'generation_instructions':'initial','revision_instructions':'revise'}
        with patch.object(final,'audit_run',return_value='audited'):
            self.assertEqual(final.audit_bound_run(data,item,'baseline',bundle),'audited')
            bad=deepcopy(data);bad['buggy_source_context']={'files':['different']}
            with self.assertRaises(ValueError):final.audit_bound_run(bad,item,'baseline',bundle)

    def test_cached_success_requires_the_same_binding_and_a_passing_execution(self):
        expected={'accepted':True,'image_id':'pinned'}
        result={**expected,'success':True,'fixed_execution':final._jsonable(asdict(TestExecution('target',Outcome.FAILED,1)))}
        with self.assertRaisesRegex(ValueError,'success differs'):final.validate_cached_result(result,expected)
        result['fixed_execution']=final._jsonable(asdict(TestExecution('target',Outcome.PASSED,0)))
        final.validate_cached_result(result,expected)
        result['image_id']='other'
        with self.assertRaisesRegex(ValueError,'binding changed'):final.validate_cached_result(result,expected)

    def test_parallel_completion_cannot_skip_an_earlier_unchecked_candidate(self):
        candidates=[{'instance_id':'first'},{'instance_id':'second'}]
        reports={'second':{'status':'eligible'}}
        self.assertEqual(cohort_prefix(candidates,reports),([],[]))
        reports['first']={'status':'ineligible'}
        self.assertEqual(cohort_prefix(candidates,reports),(['second'],['first']))

    def test_real_audit_pipeline_replays_scripted_paid_receipts_and_rejects_modified_reply(self):
        _,record,payloads,_=v7.run_case(arm='baseline',profile='v37')
        item={'public_issue':record['public_issue'],'source_context':record['buggy_source_context']}
        bundle={'issues':[item],'model_config':record['model_config'],'limits':record['limits'],
            'prompts':{'target_generation':record['generation_instructions'],'target_revision':record['revision_instructions']}}
        with tempfile.TemporaryDirectory() as folder,patch.object(final,'DIRECTORY',Path(folder)), \
                patch.object(final,'CONFIG',fixtures.CONFIG):
            ledger=SpendLedger(Path(folder)/'ledger.jsonl',max_calls=400,max_cost_usd=5)
            directory=Path(folder)/'request_records';directory.mkdir()
            raw_responses=[]
            for event,payload in zip(record['attempts'],payloads):
                response=fixtures.response('baseline',profile='v37') if event['kind']=='generation' else v7.review_response(payload)
                response['id']=event['analysis']['response_id']
                usage=event['analysis']['usage'];cost=(usage['input_tokens']*.25+usage['output_tokens']*1.2)/1000000
                ident=item['public_issue']['instance_id'];request=ledger.reserve(ident,event['request_sha256'],cost)
                ledger.settle(request,cost,response['id'])
                (directory/f'{request}.request.json').write_text(json.dumps({'payload':payload,'request_sha256':event['request_sha256']}))
                raw=directory/f'{request}.response.json';raw.write_text(json.dumps({'response':response,'request_sha256':event['request_sha256']}))
                raw_responses.append(raw)
            path=final.run_path(item,'baseline');path.parent.mkdir();path.write_text(json.dumps(record))
            self.assertEqual(final.audit_paid_runs(bundle,require_complete=False)['raw_responses_replayed'],2)
            bad=json.loads(raw_responses[0].read_text());bad['response']['output'][0]['content'][0]['text']='{}'
            raw_responses[0].write_text(json.dumps(bad))
            with self.assertRaisesRegex(ValueError,'raw generation'):
                final.audit_paid_runs(bundle,require_complete=False)


if __name__=='__main__':unittest.main()
