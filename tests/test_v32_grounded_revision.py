from copy import deepcopy
import json
import unittest

from differential_feedback.grounded_revision import public_reproducer_anchors, lost_reproducer_anchors, grounded_revision_context
import test_v5_repair as fixtures
import test_v7_review as v7


PUBLIC = '```python\nclass Subject:\n    def __getattribute__(self, name):\n        raise RuntimeError("broken")\n```'
SOURCE = 'class Subject:\n    def __getattribute__(self, name):\n        raise RuntimeError("broken")\n'


def context(source=SOURCE):
    return {'previous_candidate': {'target_test': source}, 'feedback': {
        'kind': 'issue_alignment_review', 'target': {'outcome': 'failed'}, 'control': {'outcome': 'passed'},
        'review': {'verdict': 'unclear', 'control_verdict': 'valid'}}}


class GroundedRevisionTests(unittest.TestCase):
    def test_protects_public_condition_in_nested_program_without_executing_it(self):
        old=context('child = ' + repr(SOURCE))
        anchors=public_reproducer_anchors(old,PUBLIC)
        self.assertEqual([a['method'] for a in anchors], ['Subject.__getattribute__'])
        narrowed=SOURCE.replace('        raise', '        if name == "attr":\n            raise')
        self.assertEqual(lost_reproducer_anchors({'target_test': 'child = '+repr(narrowed)},old,PUBLIC),
            ('public_reproducer_condition_removed',))
        observed=SOURCE.replace('        raise','        print("entered", file=__import__("sys").stderr)\n        raise')
        self.assertFalse(lost_reproducer_anchors({'target_test': 'child = '+repr(observed)},old,PUBLIC))
        self.assertFalse(lost_reproducer_anchors({'target_test':SOURCE},old,PUBLIC))

    def test_does_not_anchor_unobserved_invalid_control_or_nonpublic_conditions(self):
        for field,value in [('target','passed'),('control','failed')]:
            c=context();c['feedback'][field]['outcome']=value
            self.assertEqual(public_reproducer_anchors(c,PUBLIC),[])
        for field,value in [('verdict','aligned'),('control_verdict','invalid')]:
            c=context();c['feedback']['review'][field]=value
            self.assertEqual(public_reproducer_anchors(c,PUBLIC),[])
        self.assertEqual(public_reproducer_anchors(context(),PUBLIC.replace('Subject','Other')),[])
        self.assertEqual(public_reproducer_anchors(context(),PUBLIC*9),[])
        self.assertEqual(public_reproducer_anchors(context(SOURCE+SOURCE),PUBLIC),[])
        self.assertEqual(public_reproducer_anchors(context(SOURCE.replace('        raise','        if name:\n            raise')),PUBLIC),[])

    def test_anchors_are_source_bound_and_context_does_not_mutate(self):
        c=context();original=deepcopy(c)
        first=public_reproducer_anchors(c,PUBLIC)[0]
        second=public_reproducer_anchors(context(SOURCE+'\n'),PUBLIC)[0]
        self.assertNotEqual(first['target_source_sha256'],second['target_source_sha256'])
        out=grounded_revision_context(c,[],calls_remaining=2,generations_remaining=2,problem_statement=PUBLIC)
        self.assertEqual(c,original)
        self.assertEqual(out['feedback']['public_reproducer_anchors'],[first])

    def test_four_call_repair_acceptance_and_audit_still_work(self):
        run,record,calls,executed=v7.run_case(profile='v32',verdicts=('unclear','aligned'))
        self.assertEqual(run.status,'accepted_on_buggy_revision')
        self.assertEqual(len(calls),4)
        self.assertEqual(executed,[1,3])
        from differential_feedback.run_records import accepted_run_to_issue_result
        accepted_run_to_issue_result(record)

    def test_production_validation_enforces_anchor_only_in_new_profiles(self):
        from differential_feedback.ini_control import construct_ini_pair
        from differential_feedback.reviewed_workflow import _quality
        response=fixtures.response('differential',profile='v32')
        proposal=json.loads(response['output'][0]['content'][0]['text'])
        proposal['target_test']=SOURCE+'\n'+proposal['target_test']
        original=proposal['target_test']
        proposal['target_test']=proposal['target_test'].replace('        raise', '        if name == "attr":\n            raise')
        candidate,_=construct_ini_pair(proposal)
        for profile in ('v32','v33'):
            checked=_quality(candidate,'differential',profile,proposal,repair_context=context(original),problem_statement=PUBLIC)
            self.assertIn('public_reproducer_condition_removed',[f.code for f in checked.findings])
        checked=_quality(candidate,'differential','v31',proposal,repair_context=context(original),problem_statement=PUBLIC)
        self.assertNotIn('public_reproducer_condition_removed',[f.code for f in checked.findings])

    def test_cli_collection_and_batch_integrate_new_profile(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self,profile='v32')
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self,profile='v32',repair_first_review=True)
        import test_run_study as batch
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self,profile='v32')


if __name__=='__main__':unittest.main()
