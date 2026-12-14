from copy import deepcopy
import json
import unittest
from differential_feedback.binding_use import binding_use_evidence,binding_use_codes
from differential_feedback.ini_control import construct_ini_pair
from differential_feedback.reviewed_workflow import _quality
import test_v5_repair as fixtures
import test_v7_review as v7
from differential_feedback.budget_experiment import experiment_limits
from differential_feedback.run_records import accepted_run_to_issue_result


class BindingUseTests(unittest.TestCase):
    def test_rejects_unused_duplicate_child_setting_but_recognizes_actual_outer_consumer(self):
        source='family="xunit2"\nchild='+repr('family="xunit2"\ndef test_inner():\n    assert True\n')+'\npath.write_text(child)\nrun("junit_family="+family)\n'
        self.assertEqual(binding_use_evidence(source,'child/family')['status'],'unread')
        self.assertEqual(binding_use_evidence(source,'family')['reason'],'selector_not_unique')
        other='family="xunit2"\nrun("junit_family="+family)\n'
        self.assertEqual(binding_use_evidence(other,'family')['status'],'read')
        unused='scope="module"\nchild='+repr('import pytest\n@pytest.fixture(scope="module")\ndef fixture():\n    return 1\n')+'\npath.write_text(child)\n'
        self.assertEqual(binding_use_evidence(unused,'scope')['status'],'unread')

    def test_enclosing_source_text_consumers_are_unknown_not_rejected(self):
        inner='runxfail=True\ndef test_inner():\n    assert True\n'
        for consume in ('runxfail = "runxfail=True" in child','alias=child','run(child)', 'run(source=child)', 'assert child'):
            source='child='+repr(inner)+'\n'+consume+'\npath.write_text(child)'
            self.assertEqual(binding_use_evidence(source,'child/runxfail')['status'],'unknown',consume)
        ordinary='child='+repr(inner)+'\npath.write_text(child, encoding="utf-8")\n'
        self.assertEqual(binding_use_evidence(ordinary,'child/runxfail')['status'],'unread')

    def test_does_not_reject_dynamic_string_framework_and_attribute_reads(self):
        for suffix in ('assert globals()["flag"]', 'assert eval("flag")', 'assert obj.flag',
                'import pytest\n@pytest.mark.skipif("check(flag)")\ndef test_inner():\n    pass',
                'condition="check(flag)"\nuse(condition)', 'from third_party import helper\nhelper()',
                'assert sys._getframe().f_locals["flag"]'):
            self.assertEqual(binding_use_evidence('flag=True\n'+suffix,'flag')['status'],'unknown',suffix)
        for name in ('__test__','pytestmark','pytest_plugins','collect_ignore'):
            self.assertEqual(binding_use_evidence(name+'=True',name)['status'],'unknown')
        self.assertEqual(binding_use_evidence('class C:\n    flag=True\n','flag')['status'],'unknown')
        self.assertEqual(binding_use_evidence('flag=True\nalias=flag\nuse(alias)','flag')['status'],'read')

    def test_errors_and_unsupported_ini_sources_do_not_invent_unused_findings(self):
        for source,selector in [('not python!', 'flag'),('flag=True\nflag=False','flag'),('x'*21000,'flag'),('',None),('\ud800','flag')]:
            self.assertEqual(binding_use_evidence(source,selector)['status'],'unknown')
        self.assertEqual(binding_use_codes({'target_test':'config="[pytest]"'}, {'control_edit':{'literal_type':'pytest_ini'}}),())

    def test_production_quality_gate_rejects_only_the_new_profile(self):
        p=json.loads(fixtures.response('differential',profile='v36')['output'][0]['content'][0]['text'])
        p['target_test']=p['target_test'].replace('value = f(trigger)','value = f(0)')
        candidate,_=construct_ini_pair(p)
        old=_quality(candidate,'differential','v35',p)
        new=_quality(candidate,'differential','v36',p)
        self.assertNotIn('control_binding_no_supported_use',[f.code for f in old.findings])
        self.assertIn('control_binding_no_supported_use',[f.code for f in new.findings])

    def test_expanded_repair_context_and_saved_trace_remain_auditable(self):
        run,record,calls,_=v7.run_case(profile='v36',limits=experiment_limits('expanded'),max_revisions=7,verdicts=('unclear','aligned'))
        self.assertEqual(run.status,'accepted_on_buggy_revision')
        c=json.loads(calls[2]['input'])['untrusted_revision_context']
        self.assertIn('binding_use',c['feedback'])
        accepted_run_to_issue_result(record)
        tampered=deepcopy(record);tampered['attempts'][2]['request']['input']='{}'
        with self.assertRaises(ValueError):accepted_run_to_issue_result(tampered)

    def test_cli_and_collection_integrate_new_profile(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self,profile='v36')
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self,profile='v36',repair_first_review=True)


if __name__=='__main__':unittest.main()
