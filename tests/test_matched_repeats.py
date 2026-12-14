"""Repeat isolation, shared accounting and real protocol mock-response replay."""
from dataclasses import asdict
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import run_matched_repeats as repeat
from differential_feedback.spend_ledger import DurableSender
from differential_feedback.models import Outcome,TestExecution
import test_v5_repair as fixtures
import test_v7_review as reviews
from revision_limited_workflow import revision_limits


class RepeatTests(unittest.TestCase):
    def campaign(self,path,cap=1,sender_factory=DurableSender):
        campaign=repeat.Campaign(directory=path,sender_factory=sender_factory)
        protocol={'shared_repeat_ceiling_usd':cap}
        repeat.save(Path(path)/'protocol.json',protocol)
        campaign.protocol=lambda:protocol
        return campaign

    def test_shared_allowance_counts_both_separate_ledgers(self):
        with tempfile.TemporaryDirectory() as folder:
            campaign=self.campaign(folder,.02)
            one=campaign.ledger('limited');two=campaign.ledger('revision_limited')
            request=one.reserve('case','a'*64,.015);one.settle(request,.015,'reply-one')
            with self.assertRaisesRegex(RuntimeError,'shared repeat spending'):two.reserve('case','b'*64,.01)
            self.assertEqual(two.state().calls,0)
            self.assertAlmostEqual(one.state().cost_usd,.015)

    def test_repeat_rejects_changed_benchmark_metadata_binding(self):
        with tempfile.TemporaryDirectory() as folder:
            campaign=self.campaign(folder)
            bundle=json.loads(repeat.limited.BUNDLE.read_bytes())
            bundle['metadata_sha256']='0'*64
            path=campaign.child('limited')/'frozen-inputs.json';repeat.save(path,bundle)
            repeat.save(campaign.directory/'ready.json',{'inputs':{'limited':repeat.digest(path)}})
            with self.assertRaisesRegex(RuntimeError,'benchmark metadata'):campaign.load_child('limited')

    def test_uncertain_charge_blocks_other_policy(self):
        with tempfile.TemporaryDirectory() as folder:
            campaign=self.campaign(folder)
            one=campaign.ledger('limited');one.reserve('case','a'*64,.01)
            with self.assertRaisesRegex(RuntimeError,'uncertain repeat charge'):
                campaign.ledger('revision_limited').reserve('case','b'*64,.01)

    def test_budget_stops_before_starting_whole_arm(self):
        with tempfile.TemporaryDirectory() as folder:
            sender=Mock();campaign=self.campaign(folder,.01,sender_factory=sender)
            item={'public_issue':fixtures.ISSUE.to_dict()}
            for policy in repeat.POLICIES:
                with self.subTest(policy=policy),self.assertRaisesRegex(RuntimeError,'complete arm'):
                    campaign.generate_arm(policy,item,'baseline',{},'mock-only')
            sender.assert_not_called()

    def test_all_four_conditions_start_fresh_and_audit_their_own_replies(self):
        requests=[]
        def transport(payload,key):
            requests.append(payload)
            if payload['text']['format']['name']=='issue_alignment_review':
                response=reviews.review_response(payload,index=len(requests))
            else:
                arm='baseline' if payload['text']['format']['name']=='target_candidate' else 'differential'
                response=fixtures.response(arm,profile='v37')
            response['id']='mock_repeat_response_'+str(len(requests))
            return response
        def factory(ledger,ident,config,key,**kwargs):
            return DurableSender(ledger,ident,config,key,transport=transport,**kwargs)
        with tempfile.TemporaryDirectory() as folder:
            campaign=self.campaign(folder,sender_factory=factory)
            context={'base_commit':fixtures.ISSUE.base_commit,'files':[]}
            item={'public_issue':fixtures.ISSUE.to_dict(),'source_context':context,'image_id':'sha256:'+'a'*64}
            for policy in repeat.POLICIES:
                module=campaign.runtime(policy)
                module.CONFIG=fixtures.CONFIG
                module.LIMITS=fixtures.LIMITS if policy=='limited' else revision_limits(fixtures.CONFIG)
                def execute(repo,plan,source,commit,name='target'):
                    return TestExecution(name,Outcome.FAILED if name=='target' else Outcome.PASSED,
                        1 if name=='target' else 0,stderr='boundary mismatch' if name=='target' else '',duration_seconds=.1)
                module.run_member=execute
                bundle={'issues':[item],'model_config':asdict(module.CONFIG),'limits':asdict(module.LIMITS),
                    'prompts':{f'{prefix}_{phase}':'Generate.' if phase=='generation' else 'Revise.'
                        for prefix in ('target','pair') for phase in ('generation','revision')}}
                for arm in ('baseline','differential'):
                    campaign.generate_arm(policy,item,arm,bundle,'unit-test-only-key')
                    saved=json.loads(module.run_path(item,arm).read_bytes())
                    self.assertEqual(saved['status'],'accepted_on_buggy_revision')
                    first=json.loads(saved['attempts'][0]['request']['input'])
                    self.assertEqual(set(first),{'public_issue','buggy_source_context'})
                    self.assertFalse(any(k in saved['attempts'][0]['request'] for k in ('conversation','previous_response_id','messages')))
                audit=module.audit_paid_runs(bundle,require_complete=True)
                self.assertEqual(audit['raw_responses_replayed'],4)
            self.assertEqual(len(requests),8)
            self.assertEqual(sum(s.calls for s in campaign.usage().values()),8)
            self.assertEqual(repeat.limited.CONFIG.max_input_tokens,60000)
            self.assertEqual(repeat.revision.CONFIG.max_input_tokens,60000)


if __name__=='__main__':unittest.main()
