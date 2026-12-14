import json
import unittest
import test_v5_repair as fixtures
import test_v7_review as v7
from differential_feedback.budget import BudgetLimits,BudgetUsage
from differential_feedback.reviewed_workflow import _budgeted_review_request,_reserve
from differential_feedback.dataset import PublicIssueContext


class CompactReviewTests(unittest.TestCase):
    def test_only_budget_blocked_review_changes_instructions_and_retains_all_evidence(self):
        run,record,calls,_=v7.run_case(profile='v33')
        issue=PublicIssueContext(**record['public_issue'])
        context=json.loads(calls[1]['input'])['untrusted_revision_context']
        evidence={'public_issue':issue.to_dict(),**context['alignment_evidence']}
        used=BudgetUsage(3,1000,200,.001)
        original,preview=_budgeted_review_request(issue,evidence,fixtures.CONFIG,fixtures.LIMITS,used,review_profile='v34')
        self.assertEqual(original,calls[1])
        limits=BudgetLimits(4,1000+preview['conservative_input_token_estimate']-1,16000,.05)
        compact,newpreview=_budgeted_review_request(issue,evidence,fixtures.CONFIG,limits,used,review_profile='v34')
        expected=dict(original);expected['instructions']=compact['instructions']
        self.assertEqual(compact,expected)
        self.assertEqual(json.loads(compact['input']),json.loads(original['input']))
        self.assertNotEqual(compact['instructions'],original['instructions'])
        _reserve(newpreview,fixtures.CONFIG,limits,used)
        self.assertLess(newpreview['conservative_input_token_estimate'],preview['conservative_input_token_estimate'])
        with self.assertRaises(RuntimeError):
            _budgeted_review_request(issue,evidence,fixtures.CONFIG,BudgetLimits(3,60000,16000,.05),used,review_profile='v34')
        with self.assertRaises(RuntimeError):
            _budgeted_review_request(issue,evidence,fixtures.CONFIG,BudgetLimits(4,1001,16000,.05),used,review_profile='v34')

    def test_fresh_four_call_review_and_cli_still_audit(self):
        run,record,calls,_=v7.run_case(profile='v34',verdicts=('unclear','aligned'))
        self.assertEqual(run.status,'accepted_on_buggy_revision')
        self.assertEqual(len(calls),4)
        from differential_feedback.run_records import accepted_run_to_issue_result
        accepted_run_to_issue_result(record)
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self,profile='v34')


if __name__=='__main__':unittest.main()
