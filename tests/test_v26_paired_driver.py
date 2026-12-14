"""Keep pytest-under-test failures in child processes with a stable outer driver."""
import json
import unittest
import test_v5_repair as fixtures
import test_v7_review as v7
from differential_feedback.candidate import parse_candidate_object
from differential_feedback.quality_policy import validate_pair_v26
from differential_feedback.reviewed_workflow import _quality


class V26PairedDriverTests(unittest.TestCase):
    def test_actual_invalid_outer_reporting_case_is_rejected_before_execution(self):
        m=json.loads((fixtures.ROOT/'config/studies/v25_reproducer_review.json').read_text())
        run=json.loads((fixtures.ROOT/m['issues'][0]['differential']['run_artifact']).read_text())
        e=run['attempts'][0];c=e['analysis']['candidate'];p=e['analysis']['pair_edit_proposal']
        self.assertEqual(e['observation']['target']['stderr'],'invalid container result')
        self.assertTrue(_quality(c,'differential','v25',p).valid)
        checked=_quality(c,'differential','v26',p)
        self.assertFalse(checked.valid)
        self.assertIn('pair_driver_project_import',[x.code for x in checked.findings])
        m=json.loads((fixtures.ROOT/'config/studies/v24_paired_bindings.json').read_text())
        r=json.loads((fixtures.ROOT/next(x for x in m['issues'] if x['instance_id'].endswith('7168'))['differential']['run_artifact']).read_text())
        e=r['attempts'][0]
        self.assertTrue(_quality(e['analysis']['candidate'],'differential','v26',e['analysis']['pair_edit_proposal']).valid)

    def test_direct_and_literal_dynamic_project_imports_reject_but_child_literals_do_not(self):
        for statement in ['import pytest as p','from _pytest._io.saferepr import saferepr',
                '__import__("_pytest")','import importlib\nimportlib.import_module("_pytest._io.saferepr")']:
            pair={**fixtures.PAIR,'target_test':statement+'\n'+fixtures.PAIR['target_test'],
                  'control_test':statement+'\n'+fixtures.PAIR['control_test']}
            self.assertFalse(validate_pair_v26(parse_candidate_object(pair)).valid)

    def test_cli_collection_batch_and_baseline_stay_compatible(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self,profile='v26')
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self,profile='v26',repair_first_review=True)
        import test_run_study as batch
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self,profile='v26')
        for name in ['target_generation_issue_only','target_revision_issue_only','issue_alignment_review']:
            self.assertEqual((fixtures.ROOT/f'prompts/{name}_v25.txt').read_bytes(),(fixtures.ROOT/f'prompts/{name}_v26.txt').read_bytes())


if __name__=='__main__':unittest.main()
