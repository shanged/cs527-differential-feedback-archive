from copy import deepcopy
import json
import unittest
from unittest.mock import Mock
import test_v5_repair as fixtures
from test_v7_review import review_response
from test_control_sites import SOURCE
from differential_feedback.control_sites import catalog
from differential_feedback.control_repair_workflow import run_control_repair,analyze_control_response
from differential_feedback.models import Outcome,PairObservation,TestExecution


class ControlRepairWorkflowTests(unittest.TestCase):
    def run_case(self,*,control=Outcome.PASSED,verdict='aligned',rewrite=False,bad_first_review=False):
        calls=[];executed=[]
        site=next(x['binding'] for x in catalog(SOURCE) if x['literal_repr']==repr('__init__.py'))
        reply={'decision':'propose_control','control_edit':{'binding':site,'literal_type':'str','value':'ordinary.py'},
            'intended_delta':'Remove only the public trigger while preserving the operation and invariant.',
            'expected_buggy_behavior':{'target':'The issue trigger fails.','control':'The same operation passes without the trigger.'}}
        if rewrite:reply['target_test']='def test_replaced():\n    assert True\n'
        def send(payload):
            calls.append(deepcopy(payload))
            if payload['text']['format']['name']=='issue_alignment_review':return review_response(payload,verdict,index=len(calls),bad_quote=bad_first_review and len(calls)==2)
            response=fixtures.response('baseline');response['id']='resp_'+str(len(calls))
            response['output'][0]['content'][0]['text']=json.dumps(reply);return response
        def execute(pair,number):
            executed.append(pair)
            return PairObservation(fixtures.ISSUE.instance_id,number,TestExecution('target',Outcome.FAILED,1,stderr='AssertionError: boundary mismatch'),
                TestExecution('control',control,0 if control is Outcome.PASSED else 1,stdout='control execution witness'))
        result=run_control_repair(fixtures.ISSUE,SOURCE,fixtures.CONFIG,fixtures.LIMITS,send_request=send,execute_pair=execute)
        return result,calls,executed

    def test_success_requires_fresh_pair_and_evidence_bound_review(self):
        result,calls,executed=self.run_case()
        self.assertEqual(result['status'],'accepted_on_buggy_revision')
        self.assertEqual(result['target_test'],SOURCE);self.assertEqual(len(executed),1)
        self.assertEqual(executed[0].target_test,SOURCE)
        self.assertEqual(len(calls),2)
        request=json.loads(calls[0]['input'])['untrusted_revision_context']
        self.assertEqual(request['frozen_target'],SOURCE)
        self.assertNotIn('target_test',calls[0]['text']['format']['schema']['properties'])
        evidence=json.loads(calls[1]['input'])['untrusted_revision_context']['alignment_evidence']
        self.assertEqual(evidence['paired_contrast']['relation'],'target_fail_control_pass')
        self.assertEqual(evidence['target_source'],SOURCE)

    def test_repeated_failed_control_stops_without_reexecuting_or_rewriting(self):
        result,calls,executed=self.run_case(control=Outcome.FAILED)
        self.assertEqual(result['status'],'control_repair_stalled')
        self.assertEqual(len(calls),2);self.assertEqual(len(executed),1)
        self.assertEqual(result['target_test'],SOURCE)
        history=json.loads(calls[1]['input'])['untrusted_revision_context']['previous_control_attempts']
        self.assertEqual(history[0]['state'],'control_failed')

    def test_model_cannot_replace_target(self):
        result,calls,executed=self.run_case(rewrite=True)
        self.assertEqual(result['status'],'control_repair_stalled')
        self.assertFalse(executed)
        self.assertEqual(result['target_test'],SOURCE)

    def test_review_rejection_never_accepts_mechanical_pair(self):
        result,calls,executed=self.run_case(verdict='misaligned')
        self.assertNotEqual(result['status'],'accepted_on_buggy_revision')
        self.assertEqual(len(executed),1)

    def test_target_without_supported_sites_returns_refactor_required(self):
        send=Mock();execute=Mock()
        source='''def test_input(tmp_path):
    assert tmp_path.exists()
'''
        result=run_control_repair(fixtures.ISSUE,source,fixtures.CONFIG,fixtures.LIMITS,send_request=send,execute_pair=execute)
        self.assertEqual(result['status'],'target_refactor_required')
        send.assert_not_called();execute.assert_not_called()

    def test_abstention_never_fabricates_a_control_or_accepts_target_only(self):
        reply={'decision':'no_supported_control','control_edit':None,'intended_delta':'The frozen target lacks a defensible non-triggering variant.',
               'expected_buggy_behavior':{'target':'Known failing target.','control':'No control proposed.'}}
        response=fixtures.response('baseline');response['output'][0]['content'][0]['text']=json.dumps(reply)
        send=Mock(return_value=response);execute=Mock()
        result=run_control_repair(fixtures.ISSUE,SOURCE,fixtures.CONFIG,fixtures.LIMITS,send_request=send,execute_pair=execute)
        self.assertEqual(result['status'],'no_supported_control');self.assertEqual(result['target_test'],SOURCE)
        self.assertEqual(send.call_count,1);execute.assert_not_called()

    def test_raw_reply_replay_reconstructs_requests_and_rejects_tampering(self):
        from differential_feedback.control_repair_workflow import replay_control_repair
        result,_,_=self.run_case()
        def raw(event):
            if event['kind']=='alignment_review':return review_response(event['request'],index=event['number'])
            response=fixtures.response('baseline');response['id']=event['analysis']['response_id']
            response['output'][0]['content'][0]['text']=json.dumps(event['analysis']['control_reply'])
            return response
        self.assertEqual(replay_control_repair(result,raw),result)
        altered=deepcopy(result);altered['events'][0]['request']['instructions']='tampered'
        with self.assertRaises(ValueError):replay_control_repair(altered,raw)

    def test_review_format_repair_preserves_pair_and_execution(self):
        result,calls,executed=self.run_case(bad_first_review=True)
        self.assertEqual(result['status'],'accepted_on_buggy_revision')
        self.assertEqual(result['configuration'],'frozen_target_control_repair_v1_2')
        self.assertEqual(len(calls),3);self.assertEqual(len(executed),1)
        self.assertEqual(calls[2]['text']['format']['name'],'issue_alignment_review')
        self.assertEqual(result['events'][1]['analysis']['candidate'],result['events'][2]['analysis']['candidate'])
        self.assertTrue(result['events'][2]['review_repair_findings'])
