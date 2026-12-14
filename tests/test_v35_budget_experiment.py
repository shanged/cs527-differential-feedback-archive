from copy import deepcopy
import unittest
import test_v7_review as v7
import test_v5_repair as fixtures
from differential_feedback.budget import BudgetLimits,BudgetUsage
from differential_feedback.budget_experiment import experiment_limits
from differential_feedback.reviewed_workflow import _validate_settings,_reserve,audit_reviewed_run
from differential_feedback.run_records import accepted_run_to_issue_result


class BudgetExperimentTests(unittest.TestCase):
    def test_expanded_budget_completes_eight_call_trace_and_tampering_fails(self):
        run,record,calls,executed=v7.run_case(profile='v35',limits=experiment_limits('expanded'),
            max_revisions=7,verdicts=('unclear','unclear','unclear','aligned'))
        self.assertEqual(run.status,'accepted_on_buggy_revision')
        self.assertEqual(len(calls),8)
        self.assertEqual(executed,[1,3,5,7])
        accepted_run_to_issue_result(record)
        changed=deepcopy(record);changed['limits']=vars(experiment_limits('standard'))
        with self.assertRaises(ValueError):audit_reviewed_run(changed,accepted=True)
        old,_,_,_=v7.run_case(profile='v35',limits=experiment_limits('standard'),
            verdicts=('unclear','unclear','unclear','aligned'))
        self.assertNotEqual(old.status,'accepted_on_buggy_revision')

    def test_old_protocols_cannot_inherit_expanded_limits(self):
        for profile in ('v7','v30','v34'):
            with self.assertRaises(ValueError):_validate_settings(fixtures.CONFIG,experiment_limits('expanded'),profile)
        for tier in ('standard','input','expanded'):
            _validate_settings(fixtures.CONFIG,experiment_limits(tier),'v35')
        with self.assertRaises(ValueError):_validate_settings(fixtures.CONFIG,BudgetLimits(7,120000,32000,.1),'v35')
        with self.assertRaises(ValueError):experiment_limits('unlimited')

    def test_input_tier_changes_token_reservation_without_adding_call_slots(self):
        used=BudgetUsage(3,59000,1000,.01)
        with self.assertRaises(RuntimeError):_reserve({'conservative_input_token_estimate':15000},fixtures.CONFIG,experiment_limits('standard'),used)
        _reserve({'conservative_input_token_estimate':15000},fixtures.CONFIG,experiment_limits('input'),used)
        self.assertEqual(experiment_limits('standard').max_calls,experiment_limits('input').max_calls)

    def test_cli_and_study_freeze_use_the_standard_tier_and_fixed_review_prompt(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self,profile='v35')
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self,profile='v35',repair_first_review=True)


if __name__=='__main__':unittest.main()
