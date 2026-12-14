"""Contrast evidence integrity and acceptance; not semantic effectiveness claims."""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

import test_v5_repair as fixtures
import test_v7_review as v7
from differential_feedback.alignment_review import prepare_alignment_request
from differential_feedback.alignment_review import validate_alignment_verdict
from differential_feedback.models import Outcome,PairObservation,TestExecution
from differential_feedback.reviewed_workflow import _review_accepts
from differential_feedback.run_records import accepted_run_to_issue_result


class V27ContrastReviewTests(unittest.TestCase):
    def test_source_bound_control_is_supplied_without_fixed_or_previous_verdict(self):
        _, record, calls, _ = v7.run_case(profile='v27')
        request=json.loads(calls[1]['input'])
        evidence=request['untrusted_revision_context']['alignment_evidence']
        self.assertEqual(evidence['review_scope'],'target_and_control')
        contrast=evidence['paired_contrast']
        evidence['public_issue']=fixtures.ISSUE.to_dict()
        prepare_alignment_request(fixtures.ISSUE,evidence,fixtures.CONFIG,review_profile='v27')
        self.assertEqual(contrast['relation'],'target_fail_control_pass')
        self.assertNotIn('fixed',contrast['control_execution'])
        self.assertEqual(contrast['intervention']['binding'],'trigger')
        accepted_run_to_issue_result(record)
        for mutate in (lambda c:c.update(control_sha256='0'*64),
                       lambda c:c['intervention'].update(target_literal='999'),
                       lambda c:c['control_execution'].update(exit_code=1),
                       lambda c:c.update(relation='both_failed')):
            altered=deepcopy(evidence); mutate(altered['paired_contrast'])
            with self.assertRaises(ValueError):
                prepare_alignment_request(fixtures.ISSUE,altered,fixtures.CONFIG,review_profile='v27')

    def test_baseline_explicitly_does_not_assess_a_control(self):
        run, record, calls, _=v7.run_case(arm='baseline',profile='v27')
        evidence=json.loads(calls[1]['input'])['untrusted_revision_context']['alignment_evidence']
        self.assertEqual(evidence['review_scope'],'target_only')
        self.assertNotIn('paired_contrast',evidence)
        review=record['attempts'][-1]['analysis']['review']
        self.assertEqual(review['control_verdict'],'not_assessed')
        self.assertEqual(review['control_quote'],'')
        self.assertEqual(run.status,'accepted_on_buggy_revision')

    def test_invalid_control_forces_fresh_generation_and_review(self):
        reviews=[]
        def reviewer(payload):
            response=v7.review_response(payload,index=len(reviews)+1)
            raw=response['output'][0]['content'][0]
            review=json.loads(raw['text'])
            review['control_verdict']='invalid' if not reviews else 'valid'
            reviews.append(review)
            raw['text']=json.dumps(review)
            return response
        run,record,calls,executed=v7.run_case(profile='v27',reviewer_override=reviewer)
        self.assertEqual(run.status,'accepted_on_buggy_revision')
        self.assertEqual(len(calls),4)
        self.assertEqual(len(executed),2)
        context=json.loads(calls[2]['input'])['untrusted_revision_context']
        self.assertEqual(context['feedback']['control_assessment']['control_verdict'],'invalid')
        self.assertIn('Preserve',context['feedback']['next_action'])
        accepted_run_to_issue_result(record)

    def test_control_and_target_are_independent_acceptance_requirements(self):
        for verdict in ('misaligned','unclear'):
            self.assertFalse(_review_accepts({'verdict':verdict,'control_verdict':'valid'},'differential','v27'))
        for verdict in ('invalid','unclear','not_assessed'):
            self.assertFalse(_review_accepts({'verdict':'aligned','control_verdict':verdict},'differential','v27'))
        self.assertTrue(_review_accepts({'verdict':'aligned','control_verdict':'not_assessed'},'baseline','v27'))
        self.assertTrue(_review_accepts({'verdict':'aligned'},'differential','v26'))

    def test_control_contract_requires_bound_quotes_and_actual_passing_observation(self):
        _,record,calls,_=v7.run_case(profile='v27')
        evidence=json.loads(calls[1]['input'])['untrusted_revision_context']['alignment_evidence']
        review=record['attempts'][-1]['analysis']['review']
        evidence['public_issue']=fixtures.ISSUE.to_dict()
        for replacement,code in [({'control_quote':''},'control_quote_required_for_validity'),
                ({'control_quote':'fabricated control evidence'},'control_quote_not_bound_to_evidence'),
                ({'control_verdict':'not_assessed'},'control_assessment_required'),
                ({'control_reasoning':''},'control_reasoning_missing_or_oversized')]:
            self.assertIn(code,validate_alignment_verdict({**review,**replacement},evidence,review_profile='v27'))
        both=deepcopy(evidence)
        both['paired_contrast']['control_execution'].update(outcome='failed',exit_code=1)
        both['paired_contrast']['relation']='both_failed'
        self.assertIn('control_validity_requires_passing_control',validate_alignment_verdict(review,both,review_profile='v27'))
        baseline=deepcopy(evidence);baseline.pop('paired_contrast');baseline['review_scope']='target_only'
        self.assertIn('control_verdict_requires_contrast',validate_alignment_verdict(review,baseline,review_profile='v27'))

    def test_both_fail_checkpoint_never_accepts(self):
        def execute(candidate,number):
            return PairObservation(fixtures.ISSUE.instance_id,number,
                TestExecution('target',Outcome.FAILED,1,stderr='AssertionError: boundary mismatch'),
                TestExecution('control',Outcome.FAILED,1,stderr='AssertionError: boundary mismatch'))
        run,record,calls,_=v7.run_case(profile='v27',execute_override=execute)
        self.assertNotEqual(run.status,'accepted_on_buggy_revision')
        self.assertTrue(any(x['state']=='target_review_candidate' for x in record['attempts']))

    def test_rehashed_review_request_cannot_replace_actual_control_evidence(self):
        _,record,_,_=v7.run_case(profile='v27')
        event=record['attempts'][-1]
        request=event['request']; supplied=json.loads(request['input'])
        contrast=supplied['untrusted_revision_context']['alignment_evidence']['paired_contrast']
        contrast['control_execution']['output_text']='fabricated but source-shaped observation'
        request['input']=json.dumps(supplied,ensure_ascii=False,sort_keys=True)
        event['request_sha256']=sha256(json.dumps(request,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
        with self.assertRaises(ValueError):accepted_run_to_issue_result(record)

    def test_cli_collection_calibration_and_batch_integrate(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self,profile='v27')
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self,profile='v27',repair_first_review=True)
        import test_run_study as batch
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self,profile='v27')


if __name__=='__main__':unittest.main()
