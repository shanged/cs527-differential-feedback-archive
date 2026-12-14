import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import sys
import tempfile
import unittest
from unittest.mock import patch

from differential_feedback.models import TestExecution, Outcome


class FinalFeedbackRunnerTests(unittest.TestCase):
    def test_matched_generation_and_resume_make_no_duplicate_calls(self):
        root = Path(__file__).resolve().parents[1]
        with patch.object(sys, 'path', [str(root/'scripts'), *sys.path]):
            spec = importlib.util.spec_from_file_location('diagnostic_runner_test', root/'scripts/final_feedback_diagnostic.py')
            module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        source = 'from pathlib import Path\n\ndef test_x():\n    trigger = "example"\n    observed = Path(trigger).exists()\n    assert observed\n'
        inputs = {'issues':['pytest-dev__pytest-9001'], 'public_issues':{'pytest-dev__pytest-9001':{
            'instance_id':'pytest-dev__pytest-9001','repo':'pytest-dev/pytest','base_commit':'a'*40,'problem_statement':'Example public requirement'}},
            'capabilities':{'pytest-dev__pytest-9001':{'xdist':False}},'source_contexts':{'pytest-dev__pytest-9001':None},
            'target_prompt':(root/'prompts/final_diagnostic_target.txt').read_text(),
            'pair_prompt':(root/'prompts/final_diagnostic_pair.txt').read_text(),
            'target_schema':json.loads((root/'schemas/target_candidate.schema.json').read_text()),
            'pair_schema':json.loads((root/'schemas/pair_binding_ini_candidate.schema.json').read_text())}
        calls = {}
        def sender(payload, ident, scope, ledger, key):
            if scope in calls:
                self.assertEqual(calls[scope][0],payload)
                return calls[scope][1]
            pair = payload['text']['format']['name'] == 'pair_candidate'
            candidate = {'target_test':source,'expected_buggy_behavior':'file should exist'}
            if pair:
                candidate.update(control_edit={'binding':'trigger','literal_type':'str','value':'other'},
                    intended_delta='change input path',expected_buggy_behavior={'target':'file missing','control':'file exists'})
            response = {'id':'resp_'+scope,'model':module.CONFIG.model,'status':'completed','service_tier':'default',
                'usage':{'input_tokens':100,'output_tokens':100},
                'output':[{'type':'message','content':[{'type':'output_text','text':json.dumps(candidate)}]}]}
            calls[scope] = (payload,response)
            return response
        def execute(plan, source, commit, name, **kwargs):
            return TestExecution(name,Outcome.FAILED if name=='target' else Outcome.PASSED,1 if name=='target' else 0,
                                 stdout='CONTROL_ONLY_SENTINEL' if name=='control' else 'target output')
        ledger = SimpleNamespace(state=lambda:SimpleNamespace(calls=0,cost_usd=0,pending_id=None))
        approved = SimpleNamespace(base_commit='a'*40,image_id='sha256:'+'b'*64)
        with tempfile.TemporaryDirectory(dir=root/'tests') as temp:
            temporary = Path(temp); directory = temporary/'diagnostic'; directory.mkdir()
            (directory/'inputs.json').write_text(json.dumps(inputs))
            with patch.object(module,'ROOT',temporary), patch.object(module,'DIRECTORY',directory), \
                 patch.object(module,'load_approved_issue',return_value=approved), \
                 patch.object(module,'send_once',side_effect=sender), \
                 patch.object(module,'run_member_in_container',side_effect=execute):
                module.generate(inputs,ledger,'unused fake credential')
                self.assertEqual(len(calls),12)

                summary = module.read(directory/'generation-summary.json')
                self.assertEqual(len(summary['rows']),3)
                self.assertTrue(all(r['usage']['calls']==4 for r in summary['rows']))
                hidden_scope=module.read(directory/'events/pytest-dev__pytest-9001-pair_hidden-2.json')['call_scope']
                visible_scope=module.read(directory/'events/pytest-dev__pytest-9001-pair_visible-2.json')['call_scope']
                hidden = json.dumps(calls[hidden_scope][0])
                visible = json.dumps(calls[visible_scope][0])
                self.assertNotIn('CONTROL_ONLY_SENTINEL',hidden)
                self.assertIn('CONTROL_ONLY_SENTINEL',visible)
                module.generate(inputs,ledger,'unused fake credential')
                self.assertEqual(len(calls),12)

    def test_settled_reply_recovered_after_interruption_without_resending(self):
        from differential_feedback.spend_ledger import SpendLedger
        root = Path(__file__).resolve().parents[1]
        with patch.object(sys, 'path', [str(root/'scripts'), *sys.path]):
            spec = importlib.util.spec_from_file_location('diagnostic_recovery_test',root/'scripts/final_feedback_diagnostic.py')
            module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory(dir=root/'tests') as temp:
            temporary=Path(temp); path=temporary/'runs/generation/ledger.jsonl'; path.parent.mkdir(parents=True)
            ledger=SpendLedger(path,max_calls=1000,max_cost_usd=5)
            if not path.exists():path.touch()
            response={'id':'resp_recovered','usage':{'input_tokens':100,'output_tokens':100}}
            payload={'example':'exact request'}; calls=[]
            def factory(*args,**kwargs):
                def send(actual):
                    calls.append(actual)
                    request_hash=module.sha256(json.dumps(actual,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
                    ident='pytest-dev__pytest-9001'; request_id=ledger.reserve(ident,request_hash,.01)
                    binding={'request_id':request_id,'issue_id':ident,'request_sha256':request_hash}
                    directory=temporary/'runs/generation/request_records';directory.mkdir()
                    module.save(directory/(request_id+'.request.json'),{**binding,'payload':actual})
                    module.save(directory/(request_id+'.response.json'),{**binding,'response':response})
                    ledger.settle(request_id,module.usage_of({'usage':response['usage']}).cost_usd,response['id'])
                    raise RuntimeError('simulated interruption after settled reply')
                return send
            with patch.object(module,'ROOT',temporary),patch.object(module,'DIRECTORY',temporary/'diagnostic'), \
                 patch.object(module,'LEDGER',path),patch.object(module,'DurableSender',side_effect=factory):
                with self.assertRaisesRegex(RuntimeError,'simulated interruption'):
                    module.send_once(payload,'pytest-dev__pytest-9001','scope',ledger,'unused')
                self.assertEqual(module.send_once(payload,'pytest-dev__pytest-9001','scope',ledger,'unused'),response)
                self.assertEqual(module.authenticated_call('scope')['response'],response)
                self.assertEqual(len(calls),1);self.assertEqual(ledger.state().calls,1)
