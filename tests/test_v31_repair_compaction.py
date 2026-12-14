"""Lossless duplicate removal, original resource caps and full request auditing."""
from copy import deepcopy
import json
import unittest
import test_v5_repair as fixtures
import test_v7_review as v7
from differential_feedback.repair_compaction import compact_duplicate_assessment
from differential_feedback.openai_generation import prepare_request
from differential_feedback.reviewed_workflow import _reserve
from differential_feedback.budget import BudgetLimits,BudgetUsage
from differential_feedback.run_records import accepted_run_to_issue_result


class V31CompactionTests(unittest.TestCase):
    def test_only_the_exact_duplicate_is_removed_without_mutating_or_losing_unique_evidence(self):
        _,_,calls,_=v7.run_case(profile='v30',verdicts=('unclear','aligned'))
        context=json.loads(calls[2]['input'])['untrusted_revision_context'];original=deepcopy(context)
        result=compact_duplicate_assessment(context)
        self.assertEqual(context,original)
        expected=deepcopy(context);expected['feedback'].pop('control_assessment')
        self.assertEqual(result,expected)
        for name,value in original['feedback']['control_assessment'].items():
            self.assertEqual(result['feedback']['review'][name],value)
        self.assertEqual(result['previous_candidate'],context['previous_candidate'])

    def test_different_extra_or_nontext_assessments_and_baseline_contexts_are_preserved(self):
        base={'feedback':{'review':{'control_verdict':'valid','control_quote':'pass','control_reasoning':'Observed evidence'},
            'control_assessment':{'control_verdict':'valid','control_quote':'pass','control_reasoning':'Observed evidence'}}}
        for alter in (lambda c:c['feedback']['control_assessment'].update(control_quote='different'),
                lambda c:c['feedback']['control_assessment'].update(extra='unique information'),
                lambda c:c['feedback']['control_assessment'].update(control_quote=1),
                lambda c:c['feedback']['review'].pop('control_quote')):
            context=deepcopy(base);alter(context)
            self.assertEqual(compact_duplicate_assessment(context),context)
        for context in (None,{}, {'feedback':{'review':{'verdict':'unclear'}}}):
            self.assertEqual(compact_duplicate_assessment(context),context)

    def test_duplicate_removal_can_admit_a_repair_without_relaxing_the_token_or_call_limit(self):
        _,_,calls,_=v7.run_case(profile='v30',verdicts=('unclear','aligned'))
        context=json.loads(calls[2]['input'])['untrusted_revision_context']
        schema=json.loads((fixtures.ROOT/'schemas/pair_binding_ini_candidate.schema.json').read_text())
        _,old=prepare_request(fixtures.ISSUE,'Revise.',schema,fixtures.CONFIG,revision_context=context)
        _,new=prepare_request(fixtures.ISSUE,'Revise.',schema,fixtures.CONFIG,
            revision_context=compact_duplicate_assessment(context))
        used=BudgetUsage(2,200,400,.001)
        limits=BudgetLimits(4,used.input_tokens+old['conservative_input_token_estimate']-1,16000,.05)
        with self.assertRaises(RuntimeError):_reserve(old,fixtures.CONFIG,limits,used)
        _reserve(new,fixtures.CONFIG,limits,used)
        self.assertLess(new['conservative_input_token_estimate'],old['conservative_input_token_estimate'])

    def test_compacted_four_call_workflow_still_requires_fresh_review_and_replays_exactly(self):
        run,record,calls,executed=v7.run_case(profile='v31',verdicts=('unclear','aligned'))
        self.assertEqual(run.status,'accepted_on_buggy_revision')
        self.assertEqual(len(calls),4);self.assertEqual(executed,[1,3])
        feedback=json.loads(calls[2]['input'])['untrusted_revision_context']['feedback']
        self.assertNotIn('control_assessment',feedback)
        self.assertEqual(feedback['review']['control_verdict'],'valid')
        accepted_run_to_issue_result(record)

    def test_cli_batch_collection_and_calibration_remain_integrated(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self,profile='v31')
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self,profile='v31',repair_first_review=True)
        import test_run_study as batch
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self,profile='v31')


if __name__=='__main__':unittest.main()
