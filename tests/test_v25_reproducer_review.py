"""Full-reproducer review changes reasoning instructions, not evidence or vetoes."""
import json
import unittest

import test_v5_repair as fixtures
import test_v7_review as v7
from differential_feedback.alignment_review import build_alignment_evidence,prepare_alignment_request,ALIGNMENT_INSTRUCTIONS_V25
from differential_feedback.dataset import PublicIssueContext
from differential_feedback.openai_generation import OneShotConfig
from differential_feedback.run_records import _audited_execution,accepted_run_to_issue_result
from differential_feedback.study_inputs import build_v4_input_bundle


class V25ReproducerReviewTests(unittest.TestCase):
    def test_same_actual_pair_failure_has_identical_blinded_evidence_and_schema(self):
        manifest=json.loads((fixtures.ROOT/'config/studies/v24_paired_bindings.json').read_text())
        selection=next(e for e in manifest['issues'] if e['instance_id'].endswith('7168'))['differential']
        run=json.loads((fixtures.ROOT/selection['run_artifact']).read_text());source=run['attempts'][0]
        issue=PublicIssueContext(**run['public_issue']);cfg=OneShotConfig(**run['model_config'])
        self.assertIn('def __getattribute__',issue.problem_statement)
        self.assertIn('no tests ran',issue.problem_statement)
        self.assertEqual(source['observation']['control']['outcome'],'passed')
        self.assertEqual(run['attempts'][1]['state'],'misaligned')
        evidence=[build_alignment_evidence(issue,source['analysis']['candidate']['target_test'],
            _audited_execution(source['observation']['target'],'target'),review_profile=p) for p in ['v24','v25']]
        self.assertEqual(*evidence)
        old,_=prepare_alignment_request(issue,evidence[0],cfg,review_profile='v24')
        new,_=prepare_alignment_request(issue,evidence[1],cfg,review_profile='v25')
        self.assertEqual(old['input'],new['input']);self.assertEqual(old['text'],new['text'])
        self.assertNotEqual(old['instructions'],new['instructions'])
        self.assertEqual(new['instructions'],ALIGNMENT_INSTRUCTIONS_V25)
        self.assertNotIn('control_test',new['input'])

    def test_negative_or_unclear_review_still_prevents_pair_acceptance(self):
        for verdict in ['misaligned','unclear']:
            run,record,_,_=v7.run_case(profile='v25',verdicts=(verdict,verdict))
            self.assertNotEqual(run.status,'accepted_on_buggy_revision')
            with self.assertRaises(ValueError):accepted_run_to_issue_result(record)

    def test_profile_cli_collection_batch_and_instruction_binding(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self,profile='v25')
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self,profile='v25',repair_first_review=True)
        import test_run_study as batch
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self,profile='v25')
        common={'study_id':'reproducer','instance_ids':['pytest-dev__pytest-7168']}
        old=build_v4_input_bundle(fixtures.ROOT,common|{'validation_profile':'v24'})
        new=build_v4_input_bundle(fixtures.ROOT,common|{'validation_profile':'v25'})
        self.assertEqual(old['model_settings'],new['model_settings'])
        self.assertNotEqual(old['request_files']['prompts/issue_alignment_review_v24.txt'],new['request_files']['prompts/issue_alignment_review_v25.txt'])
        for name in ['pair_generation_issue_only','pair_revision_issue_only','target_generation_issue_only','target_revision_issue_only']:
            self.assertEqual((fixtures.ROOT/f'prompts/{name}_v24.txt').read_bytes(),(fixtures.ROOT/f'prompts/{name}_v25.txt').read_bytes())


if __name__=='__main__':unittest.main()
