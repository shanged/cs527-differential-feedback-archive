"""Separate generation/evaluation and preserve cumulative paid-call limits."""
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import test_run_study
from differential_feedback.budget_experiment import project_ledger_options
from differential_feedback.spend_ledger import SpendLedger

runner = test_run_study.run_study


class BenchmarkTests(unittest.TestCase):
    def test_generation_precedes_every_fix_and_barrier_is_bound(self):
        with tempfile.TemporaryDirectory(dir=runner.ROOT/'tests') as folder:
            root=Path(folder); (root/'runs/generation').mkdir(parents=True)
            issue='pytest-dev__pytest-7432'
            order=[(issue,'baseline'),(issue,'differential')]
            states={pair:'generation' for pair in order}; sent=[]
            plan={'study_id':'v37_test','validation_profile':'v37','instance_ids':[issue]}
            prepared={'plan_sha256':'a'*64}
            def source(issue_id,arm,profile):
                return root/'runs/generation'/f'{arm}.json'
            def command(argv,*,key=None):
                name=argv[2]; sent.append(name)
                if name.endswith('-v37'):
                    arm='baseline' if name.startswith('baseline') else 'differential'
                    source(issue,arm,'v37').write_text(json.dumps({'arm':arm}))
                    states[issue,arm]='finalize-one'
                else:
                    self.assertEqual(name,'finalize-one'); self.assertIsNone(key)
                    self.assertFalse(any(v=='generation' for v in states.values()))
                    arm=Path(argv[3]).stem
                    del states[issue,arm]
            with patch.object(runner,'ROOT',root), \
                 patch.object(runner,'_stages',side_effect=lambda *_:(prepared,dict(states))), \
                 patch.object(runner,'_bind_live_plan',return_value=0), \
                 patch.object(runner,'_check_unattributed_requests'), \
                 patch.object(runner,'validate_v4_input_bundle'), \
                 patch.object(runner,'_private_key',return_value='test-key'), \
                 patch.object(runner,'_first_run',side_effect=source), \
                 patch.object(runner,'_command',side_effect=command), redirect_stdout(io.StringIO()):
                runner._run_live(Path('test.plan.json'),plan,order,prepared,dict(states))
                self.assertEqual(sent,['baseline-one-v37','run-one-v37','finalize-one','finalize-one'])
                runner._v37_generation_barrier(Path('test.plan.json'),plan,order,'a'*64)
                source(issue,'baseline','v37').write_text('tampered')
                with self.assertRaisesRegex(RuntimeError,'barrier changed'):
                    runner._v37_generation_barrier(Path('test.plan.json'),plan,order,'a'*64)

    def test_incomplete_generation_cannot_cross_barrier(self):
        with patch.object(runner,'_stages',return_value=({}, {('issue','baseline'):'generation'})), \
             patch.object(runner,'_first_run') as source:
            with self.assertRaisesRegex(RuntimeError,'completed generation'):
                runner._v37_generation_barrier(Path('unused'),{},[],'a'*64)
            source.assert_not_called()

    def test_v37_allowance_retains_cumulative_charges_and_defaults(self):
        self.assertEqual(project_ledger_options('v36'),{})
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'ledger.jsonl'
            ledger=SpendLedger(path,max_calls=1,max_cost_usd=.1)
            request=ledger.reserve('issue','a'*64,.01); ledger.settle(request,.01,'response')
            extended=SpendLedger(path,**project_ledger_options('v37'))
            self.assertEqual(extended.state().calls,1)
            self.assertEqual(extended.state().cost_usd,.01)
            self.assertEqual((extended.max_calls,extended.max_cost_usd),(1200,5))


if __name__=='__main__':unittest.main()
