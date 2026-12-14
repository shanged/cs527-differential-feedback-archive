import ast
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
import unittest
from types import SimpleNamespace
from differential_feedback.models import TestExecution, Outcome

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'scripts'))
import run_fresh_swt20 as runner
from differential_feedback.spend_ledger import LedgerState


class FreshRunnerTests(unittest.TestCase):
    def test_progress_sender_preserves_one_transport_call_and_exact_response(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger=runner.RevisionStudyLedger(Path(tmp)/'ledger.jsonl',max_calls=480,max_cost_usd=3)
            response=dict(id='resp_progress_test',model=runner.CONFIG.model,service_tier='default',
                          usage=dict(input_tokens=10,output_tokens=5))
            calls=[]
            def transport(payload,key):
                calls.append(payload)
                return response
            sender=runner.DurableSender(ledger,'fixture__case-1',runner.CONFIG,'test-secret',transport=transport)
            payload={'text':{'format':{'name':'pair_candidate'}}}
            output=io.StringIO()
            with redirect_stdout(output):
                self.assertIs(sender(payload),response)
            self.assertEqual(calls,[payload])
            self.assertEqual(ledger.state().calls,1)
            self.assertIsNone(ledger.state().pending_id)
            self.assertNotIn('test-secret',output.getvalue())
            self.assertIn('request_complete',output.getvalue())

    def test_reused_method_helpers_are_unchanged(self):
        old = ast.parse((ROOT/'scripts/run_revision_limited_lite100.py').read_text(encoding='utf-8'))
        new = ast.parse((ROOT/'scripts/run_fresh_swt20.py').read_text(encoding='utf-8'))
        for name in ('run_baseline_with_callbacks','run_issue_with_callbacks','prompts','order',
                     'repository_comparison','audit_run','audit_bound_run','validate_cached_result','audit_paid_runs'):
            a = next(n for n in old.body if isinstance(n,ast.FunctionDef) and n.name==name)
            b = next(n for n in new.body if isinstance(n,ast.FunctionDef) and n.name==name)
            self.assertEqual(ast.dump(a),ast.dump(b),name)

    def test_no_paid_execution_without_provider_flag(self):
        with patch.object(sys,'argv',['run_fresh_swt20.py','run']), \
                patch.object(runner,'_private_key') as key, redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as exc:
                runner.main()
            self.assertEqual(exc.exception.code,2)
            key.assert_not_called()

    def test_evaluation_requires_all_forty_generations(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp); bundle = directory/'frozen-inputs.json'; bundle.write_text('{}')
            runner.save(directory/'generation-complete.json',dict(frozen_inputs_sha256=runner.digest(bundle),runs={str(i):'x' for i in range(39)}))
            with patch.object(runner,'DIRECTORY',directory), patch.object(runner,'BUNDLE',bundle), \
                    patch.object(runner,'audit_paid_runs',return_value={}), patch.object(runner,'run_member') as execute:
                with self.assertRaisesRegex(ValueError,'all-generation barrier'):
                    runner.evaluate({})
                execute.assert_not_called()

    def test_revision_allowance_and_global_budget_are_distinct(self):
        policy = runner.stopping_policy()
        self.assertEqual(policy['max_revisions'],3)
        self.assertIsNone(policy['per_issue_call_limit'])
        self.assertIsNone(policy['per_issue_cost_limit_usd'])
        self.assertEqual(policy['review_format_repairs_per_candidate'],1)
        with tempfile.TemporaryDirectory() as tmp, patch.object(runner,'DIRECTORY',Path(tmp)):
            ledger = runner._study_ledger({'study_spend_cap_usd':3})
            self.assertEqual(ledger.max_calls,480)
            self.assertEqual(ledger.max_cost_usd,3)

    def test_existing_inputs_cannot_be_replaced(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'inputs.json'
            runner.immutable_save(p,{'version':1})
            runner.immutable_save(p,{'version':1})
            with self.assertRaises(RuntimeError):
                runner.immutable_save(p,{'version':2})

    def test_zero_api_freeze_and_tamper_detection_on_real_prepared_cohort(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'runs') as tmp:
            directory=Path(tmp)
            with patch.object(runner,'DIRECTORY',directory), patch.object(runner,'BUNDLE',directory/'frozen-inputs.json'), \
                    patch.object(runner,'METADATA',directory/'reference-metadata.json'), patch.object(runner,'_private_key') as key:
                runner.freeze();runner.freeze()
                bundle=runner.load_bundle()
                self.assertEqual(len(runner.initial_requests(bundle)),40)
                self.assertEqual(runner.preview(bundle)['ledger_calls'],0)
                checks={(c['instance_id'],c['arm']):c['request_sha256'] for c in runner.initial_requests(bundle)}
                class Captured(BaseException):
                    pass
                for item,arm in runner.order(bundle):
                    observed=[]
                    def capture(payload):
                        observed.append(payload)
                        raise Captured()
                    prefix='target' if arm=='baseline' else 'pair'
                    schema=json.loads((ROOT/f"schemas/{'target' if arm=='baseline' else 'pair_joint'}_candidate.schema.json").read_bytes())
                    callback=runner.run_baseline_with_callbacks if arm=='baseline' else runner.run_issue_with_callbacks
                    execute={'execute_target':lambda *args:None} if arm=='baseline' else {'execute_pair':lambda *args:None}
                    with self.assertRaises(Captured):
                        callback(runner.PublicIssueContext(**item['public_issue']),bundle['prompts'][prefix+'_generation'],
                                 bundle['prompts'][prefix+'_revision'],schema,runner.CONFIG,runner.LIMITS,
                                 send_request=capture,source_context=item['source_context'],validation_profile='v37',**execute)
                    self.assertEqual(set(json.loads(observed[0]['input'])),{'public_issue','buggy_source_context'})
                    # Use the same canonical request hash function as prepare_request.
                    raw=json.dumps(observed[0],ensure_ascii=False,separators=(',',':')).encode('utf-8')
                    self.assertEqual(runner.sha256(raw).hexdigest(),
                                     checks[item['public_issue']['instance_id'],arm])
                key.assert_not_called()
                altered=json.loads(runner.BUNDLE.read_bytes());altered['issues'].reverse()
                runner.save(runner.BUNDLE,altered)
                with self.assertRaisesRegex(RuntimeError,'Frozen study inputs changed'):
                    runner.load_bundle()

    def test_forty_arm_evaluation_keeps_rejections_and_only_executes_accepted_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp);bundle_path=directory/'frozen-inputs.json';bundle_path.write_text('{}')
            items=[dict(public_issue=dict(instance_id=f'fixture__issue-{i}',repo='fixture/library',base_commit='a'*40),
                        image_id='sha256:'+'b'*64,production_patch_sha256='c'*64) for i in range(20)]
            bundle={'issues':items,'study_id':'fixture','stopping_policy':runner.stopping_policy(),
                    'analysis_label':'fixture','study_spend_cap_usd':3}
            metadata=directory/'metadata.json';runner.save(metadata,[dict(instance_id=i['public_issue']['instance_id'],patch='patch') for i in items])
            barrier={};usage=dict(calls=1,input_tokens=1,output_tokens=1,cost_usd=.001)
            with patch.object(runner,'DIRECTORY',directory), patch.object(runner,'BUNDLE',bundle_path), \
                    patch.object(runner,'METADATA',metadata), patch.object(runner,'audit_paid_runs',return_value={}), \
                    patch.object(runner,'audit_bound_run',side_effect=lambda d,*args:SimpleNamespace(generation_accepted=d['fixture_accepted'])), \
                    patch.object(runner,'final_generation_attempt',return_value={'analysis':{'candidate':{'target_test':'def test_case():\n    assert True\n'}}}), \
                    patch.object(runner,'run_member',return_value=TestExecution('target',Outcome.PASSED,0)) as execute:
                for index,(item,arm) in enumerate(runner.order(bundle)):
                    data=dict(fixture_accepted=index==0,status='accepted_on_buggy_revision' if index==0 else 'revision_limit_reached',
                              usage=usage,attempts=[dict(kind='generation',state='fixture',model_latency_seconds=0)])
                    path=runner.run_path(item,arm);runner.save(path,data)
                    barrier[path.relative_to(directory).as_posix()]=runner.digest(path)
                runner.save(directory/'generation-complete.json',dict(frozen_inputs_sha256=runner.digest(bundle_path),runs=barrier))
                runner.evaluate(bundle)
                summary=json.loads((directory/'summary.json').read_bytes())
                self.assertEqual(len(summary['rows']),40)
                self.assertEqual(summary['issues_per_arm'],20)
                self.assertEqual(summary['successes'],{'baseline':1,'differential':0})
                self.assertEqual(summary['paired_comparison']['neither'],19)
                self.assertEqual(execute.call_count,1)

    def test_uncertain_prior_charge_and_excess_development_spending_block_preparation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); path=root/'runs/generation/ledger.jsonl';path.parent.mkdir(parents=True);path.write_text('')
            with patch.object(runner,'ROOT',root), patch.object(runner,'DIRECTORY',root/'runs/new'), \
                    patch.object(runner,'RevisionStudyLedger') as ledger:
                ledger.return_value.state.return_value=LedgerState(1,.01,'pending')
                with self.assertRaisesRegex(RuntimeError,'unreconciled'):
                    runner.prior_finances()
                ledger.return_value.state.return_value=LedgerState(1,3.1,None)
                with self.assertRaisesRegex(RuntimeError,'development testing'):
                    runner.prior_finances()


if __name__=='__main__':
    unittest.main()
