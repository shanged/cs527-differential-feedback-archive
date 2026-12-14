"""An unavailable transport is retained financially, never a hidden resample."""
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace
import json
import sys
import tempfile
import unittest
from unittest.mock import Mock,patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import recover_matched_repeats as recovery
from run_matched_repeats import Campaign,save
from test_revision_limited_workflow import exercise
import test_v5_repair as fixtures
from revision_limited_workflow import revision_limits


class RecoveryTests(unittest.TestCase):
    def campaign(self,folder):
        campaign=recovery.RecoveryCampaign(directory=folder)
        m={'recovery_repeat_ceiling_usd':1,'conservative_debit_usd':.01,'request_sha256':'a'*64}
        campaign.manifest=lambda:m;campaign.protocol=lambda:{'shared_repeat_ceiling_usd':1}
        campaign.recovery.mkdir(parents=True,exist_ok=True)
        return campaign

    def test_audit_view_is_read_only(self):
        with tempfile.TemporaryDirectory() as folder:
            view=recovery.AuditOnlyLedger(Path(folder)/'view.jsonl',max_calls=2400,max_cost_usd=1)
            self.assertEqual(view.state().calls,0)
            for action in (view.reserve,view.settle,view.reconcile_pending):
                with self.assertRaisesRegex(RuntimeError,'audit view'):action('anything')

    def test_conservative_charge_remains_live_while_only_known_transport_is_excluded_from_response_audit(self):
        with tempfile.TemporaryDirectory() as folder:
            campaign=self.campaign(folder);ledger=campaign.ledger(recovery.POLICY)
            failed=ledger.reserve('failed-case','a'*64,.01)
            ledger.reconcile_pending(failed,budget_debit_usd=.01,evidence='Mock independent provider review; charge unknown.')
            _,record,_=exercise(aligned=True,ledger=ledger)
            path=ledger.path
            campaign.validate_failed_request=lambda m,**kwargs:[json.loads(line) for line in path.read_text().splitlines()]
            with patch.object(recovery,'REQUEST_ID',failed):
                module=campaign.runtime(recovery.POLICY);module.CONFIG=fixtures.CONFIG
                item={'public_issue':fixtures.ISSUE.to_dict(),'source_context':None}
                bundle={'issues':[item],'model_config':asdict(fixtures.CONFIG),'limits':asdict(revision_limits(fixtures.CONFIG)),
                    'prompts':{f'{prefix}_{phase}':'Generate.' if phase=='generation' else 'Revise.'
                        for prefix in ('target','pair') for phase in ('generation','revision')}}
                save(module.run_path(item,'differential'),record)
                with patch.object(module,'order',return_value=[(item,'differential')]):
                    audit=module.audit_paid_runs(bundle,require_complete=True)
                    self.assertEqual(audit['raw_responses_replayed'],2)
                    self.assertEqual(audit['ledger_calls'],2)
                    self.assertAlmostEqual(ledger.state().cost_usd-audit['estimated_cost_usd'],.01)
                    self.assertEqual(ledger.state().calls,3)
                    self.assertEqual(module._study_ledger(bundle).path,ledger.path)
                    self.assertIn(failed,path.read_text())
                    # A second unknown transport is never hidden by the view.
                    ledger.reserve('other-case','b'*64,.01)
                    with self.assertRaisesRegex(RuntimeError,'another uncertain'):module.audit_paid_runs(bundle,require_complete=True)

    def test_retry_payload_must_match_before_a_paid_send(self):
        for matches in (True,False):
            with self.subTest(matches=matches),tempfile.TemporaryDirectory() as folder:
                campaign=self.campaign(folder);payload={'input':'fresh input'}
                expected=recovery.digest_bytes(json.dumps(payload,ensure_ascii=False,separators=(',',':')).encode())
                m=campaign.manifest();m['request_sha256']=expected if matches else 'f'*64
                campaign.usage=lambda:{'limited':SimpleNamespace(cost_usd=0),'revision_limited':SimpleNamespace(cost_usd=0)}
                module=SimpleNamespace(DIRECTORY=Path(folder),LIMITS=SimpleNamespace(max_cost_usd=.1))
                campaign.runtime=lambda policy:module
                paid=Mock(return_value={'id':'mock'})
                def execute(*args,**kwargs):
                    sender=campaign.sender_factory(None,recovery.ISSUE,None,'mock-key',archive_requests=True)
                    return sender(payload)
                with patch.object(Campaign,'generate_arm',side_effect=execute),patch.object(recovery,'DurableSender',return_value=paid):
                    item={'public_issue':{'instance_id':recovery.ISSUE}}
                    if matches:
                        campaign.generate_arm(recovery.POLICY,item,'differential',{},'mock-key')
                        paid.assert_called_once_with(payload)
                    else:
                        with self.assertRaisesRegex(RuntimeError,'payload differs'):
                            campaign.generate_arm(recovery.POLICY,item,'differential',{},'mock-key')
                        paid.assert_not_called()

    def test_recovery_financial_limit_is_shared_and_pending_still_blocks(self):
        with tempfile.TemporaryDirectory() as folder:
            campaign=self.campaign(folder);m=campaign.manifest();m['recovery_repeat_ceiling_usd']=.02
            one=campaign.ledger('limited');two=campaign.ledger('revision_limited')
            pending=one.reserve('case','a'*64,.015)
            with self.assertRaisesRegex(RuntimeError,'uncertain'):two.reserve('case','b'*64,.001)
            one.settle(pending,.015,'mock-response')
            with self.assertRaisesRegex(RuntimeError,'recovery overall'):two.reserve('case','c'*64,.01)


if __name__=='__main__':unittest.main()
