"""The broader run must use identical V29 requests/policies and separate artifacts."""
from copy import deepcopy
import json
import unittest
import test_v5_repair as fixtures
import test_v7_review as v7
from differential_feedback.reviewed_workflow import audit_reviewed_run


class V30ReplicationTests(unittest.TestCase):
    def test_same_backbone_requests_and_audited_decisions_in_both_namespaces(self):
        for arm in ('baseline','differential'):
            old,record,requests,_=v7.run_case(arm=arm,profile='v29')
            new,new_record,new_requests,_=v7.run_case(arm=arm,profile='v30')
            self.assertEqual(old.status,new.status)
            self.assertEqual(requests,new_requests)
            converted=deepcopy(record);converted['validation_profile']='v30'
            self.assertEqual(audit_reviewed_run(converted,accepted=True),audit_reviewed_run(record,accepted=True))
        for arm in ('pair','target'):
            for phase in ('generation','revision'):
                self.assertEqual((fixtures.ROOT/f'prompts/{arm}_{phase}_issue_only_v29.txt').read_bytes(),
                    (fixtures.ROOT/f'prompts/{arm}_{phase}_issue_only_v30.txt').read_bytes())

    def test_cli_batch_collection_and_control_calibration_are_supported(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self,profile='v30')
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self,profile='v30',repair_first_review=True)
        import test_run_study as batch
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self,profile='v30')
        from differential_feedback.review_calibration import build_calibration_materials
        from hashlib import sha256
        _,record,_,_=v7.run_case(profile='v30')
        materials=build_calibration_materials([(sha256(json.dumps(record).encode()).hexdigest(),record)],'a'*64)
        self.assertEqual(materials['index']['entries'][0]['machine_control_assessment'],'valid')


if __name__=='__main__':unittest.main()
