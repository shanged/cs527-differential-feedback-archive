"""Revision count, rather than aggregate per-issue expenditure, stops the search."""
from copy import deepcopy
from dataclasses import asdict
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import ast
import re

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import revision_limited_workflow as engine
import run_revision_limited_lite100 as runner
import run_final_lite100 as original
from revision_study_ledger import RevisionStudyLedger
import test_v5_repair as fixtures
import test_v7_review as reviews
from test_control_sites import proposal
from test_v37_joint_revision import DIRECT
from differential_feedback.models import Outcome,PairObservation,TestExecution
from differential_feedback.spend_ledger import DurableSender


def exercise(arm='differential',*,static=False,repair=False,aligned=False,accept_at_generation=None,ledger=None):
    calls=[];generations=0;review_count=0
    candidate=proposal(DIRECT,'missing_binding' if static else 'trigger','False','bool')
    def sender(payload):
        nonlocal generations,review_count
        calls.append(deepcopy(payload))
        if payload['text']['format']['name']=='issue_alignment_review':
            review_count+=1
            accepted=aligned or (accept_at_generation is not None and generations>=accept_at_generation)
            response=reviews.review_response(payload,'aligned' if accepted else 'misaligned',
                bad_quote=repair and review_count%2==1,index=review_count)
        else:
            generations+=1;response=fixtures.response(arm,profile='v37')
            response['id']='generation_'+str(generations)
            if arm=='differential':response['output'][0]['content'][0]['text']=json.dumps(candidate)
        # Every response is within the request bound, but a long trace exceeds
        # the original arbitrary .05-per-issue cap. No real API is contacted.
        response['usage']={'input_tokens':fixtures.CONFIG.max_input_tokens,'output_tokens':fixtures.CONFIG.max_output_tokens}
        return response
    def execute(candidate,number):
        target=TestExecution('target',Outcome.FAILED,1,stderr='AssertionError: boundary mismatch',duration_seconds=.1)
        return target if arm=='baseline' else PairObservation(fixtures.ISSUE.instance_id,number,target,
            TestExecution('control',Outcome.PASSED,0,duration_seconds=.1))
    schema=json.loads((fixtures.ROOT/'schemas'/('target_candidate.schema.json' if arm=='baseline' else 'pair_joint_candidate.schema.json')).read_bytes())
    send=sender if ledger is None else DurableSender(ledger,fixtures.ISSUE.instance_id,fixtures.CONFIG,
        'unit-test-only-key',transport=lambda payload,key:sender(payload),archive_requests=True)
    run=engine.run_reviewed_issue(fixtures.ISSUE,'Generate.','Revise.',schema,fixtures.CONFIG,
        engine.revision_limits(fixtures.CONFIG),arm=arm,send_request=send,execute=execute,validation_profile='v37')
    record=json.loads(json.dumps(run.to_dict(),default=lambda value:value.value))
    return run,record,calls


class RevisionLimitedTests(unittest.TestCase):
    def test_saved_runs_replay_from_durable_mock_api_archives_for_both_arms(self):
        for arm in ('baseline','differential'):
            with self.subTest(arm=arm),tempfile.TemporaryDirectory() as folder:
                directory=Path(folder);ledger=RevisionStudyLedger(directory/'ledger.jsonl',max_cost_usd=1)
                run,record,calls=exercise(arm,aligned=True,ledger=ledger)
                item={'public_issue':fixtures.ISSUE.to_dict(),'source_context':None}
                bundle={'issues':[item],'model_config':asdict(fixtures.CONFIG),
                    'limits':asdict(engine.revision_limits(fixtures.CONFIG)),
                    'prompts':{f'{prefix}_{phase}':'Generate.' if phase=='generation' else 'Revise.'
                        for prefix in ('target','pair') for phase in ('generation','revision')},
                    'maximum_calls':2400,'study_spend_cap_usd':1}
                with patch.object(runner,'DIRECTORY',directory),patch.object(runner,'CONFIG',fixtures.CONFIG), \
                        patch.object(runner,'order',return_value=[(item,arm)]):
                    runner.save(runner.run_path(item,arm),record)
                    audit=runner.audit_paid_runs(bundle,require_complete=True)
                self.assertEqual(audit['raw_responses_replayed'],2)
                self.assertEqual(audit['ledger_calls'],2)
                self.assertIsNone(audit['pending_id'])

    def test_study_journal_supports_more_than_2000_calls_and_retains_pending_guard(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'ledger.jsonl';events=[]
            for index in range(2000):
                events.append({'kind':'reserve','request_id':str(index),'estimated_cost_usd':0,'padding':'x'*400})
                events.append({'kind':'settle','request_id':str(index),'actual_cost_usd':0,'padding':'x'*400})
            path.write_text(''.join(json.dumps(e)+'\n' for e in events),encoding='utf-8')
            self.assertGreater(path.stat().st_size,1000000)
            ledger=RevisionStudyLedger(path,max_cost_usd=1)
            self.assertEqual(ledger.state().calls,2000)
            request=ledger.reserve('fixture','a'*64,.01)
            with self.assertRaisesRegex(RuntimeError,'reconcile'):ledger.reserve('fixture','b'*64,.01)
            ledger.settle(request,.01,'fixture-response')
            self.assertEqual(ledger.state().calls,2001)
            self.assertAlmostEqual(ledger.state().cost_usd,.01)

    def test_study_journal_retains_dollar_and_incomplete_record_guards(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'ledger.jsonl';ledger=RevisionStudyLedger(path,max_cost_usd=.01)
            with self.assertRaises(RuntimeError):ledger.reserve('fixture','a'*64,.02)
            self.assertEqual(ledger.state().calls,0)
            path.write_text('{"kind":"reserve"}',encoding='utf-8')
            with self.assertRaisesRegex(RuntimeError,'incomplete'):ledger.state()

    def test_fourth_candidate_can_be_reviewed_and_accepted_for_both_arms(self):
        for arm in ('baseline','differential'):
            with self.subTest(arm=arm):
                run,record,calls=exercise(arm,accept_at_generation=4)
                self.assertEqual(run.status,'accepted_on_buggy_revision')
                self.assertEqual(len(calls),8)
                self.assertEqual(sum(e['kind']=='generation' for e in record['attempts']),4)
                engine.audit_reviewed_run(record,accepted=True)

    def test_overall_budget_stops_before_starting_an_arm_or_reading_key(self):
        with tempfile.TemporaryDirectory() as folder:
            directory=Path(folder)
            ledger=SimpleNamespace(path=directory/'ledger.jsonl',max_cost_usd=.1,
                state=lambda:SimpleNamespace(pending_id=None,calls=0,cost_usd=0))
            item={'public_issue':{'instance_id':'unused'},'image_id':'unused'}
            with patch.object(runner,'DIRECTORY',directory),patch.object(runner,'_study_ledger',return_value=ledger), \
                    patch.object(runner,'audit_paid_runs'),patch.object(runner,'order',return_value=[(item,'baseline')]), \
                    patch.object(runner,'inspect_local_image',return_value={'ok':True}),patch.object(runner,'_private_key') as key:
                with self.assertRaisesRegex(RuntimeError,'Overall study allowance'):runner.generate({})
                key.assert_not_called()

    def test_original_semantic_and_feedback_helpers_are_identical(self):
        source=(fixtures.ROOT/'src/differential_feedback/reviewed_workflow.py').read_text()
        source=re.sub(r'(?m)^(\s*)from \.',r'\1from differential_feedback.',source)
        before={n.name:ast.dump(n,include_attributes=False) for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)}
        after={n.name:ast.dump(n,include_attributes=False) for n in ast.parse(Path(engine.__file__).read_text()).body if isinstance(n,ast.FunctionDef)}
        changed={'_reserve','_exceeded','_validate_settings','run_reviewed_issue','audit_reviewed_run'}
        for name in before.keys()-changed:
            with self.subTest(helper=name):self.assertEqual(before[name],after[name])

    def test_static_rejections_get_initial_plus_three_revisions(self):
        run,record,calls=exercise(static=True)
        self.assertEqual(run.status,'revision_limit_reached')
        self.assertEqual(len(calls),4)
        self.assertEqual([e['kind'] for e in record['attempts']],['generation']*4)
        engine.audit_reviewed_run(record,accepted=False)

    def test_both_arms_can_use_four_candidates_and_four_reviews(self):
        for arm in ('baseline','differential'):
            with self.subTest(arm=arm):
                run,record,calls=exercise(arm)
                self.assertEqual(run.status,'revision_limit_reached')
                self.assertEqual(len(calls),8)
                self.assertEqual(sum(e['kind']=='generation' for e in record['attempts']),4)
                self.assertGreater(run.usage.cost_usd,.05)
                engine.audit_reviewed_run(record,accepted=False)

    def test_review_format_repairs_do_not_consume_candidate_revisions(self):
        run,record,calls=exercise(repair=True)
        self.assertEqual(run.status,'revision_limit_reached')
        self.assertEqual(len(calls),12)
        self.assertEqual(sum(e['kind']=='generation' for e in record['attempts']),4)
        self.assertEqual(sum(e['kind']=='alignment_review' for e in record['attempts']),8)
        engine.audit_reviewed_run(record,accepted=False)

    def test_early_acceptance_and_replay_tamper_detection(self):
        run,record,calls=exercise(aligned=True)
        self.assertEqual(run.status,'accepted_on_buggy_revision');self.assertEqual(len(calls),2)
        engine.audit_reviewed_run(record,accepted=True)
        tampered=deepcopy(record);tampered['max_revisions']=7
        with self.assertRaises(ValueError):engine.audit_reviewed_run(tampered,accepted=True)
        tampered=deepcopy(record);tampered['attempts']=tampered['attempts'][:-1]
        with self.assertRaises(ValueError):engine.audit_reviewed_run(tampered,accepted=True)

    def test_new_limits_are_derived_and_do_not_replace_original_policy(self):
        self.assertEqual(original.LIMITS.max_calls,4)
        self.assertEqual(runner.LIMITS.max_calls,12)
        self.assertEqual(engine.MAX_REVISIONS,3)
        self.assertNotEqual(runner.DIRECTORY,original.DIRECTORY)
        self.assertIsNone(runner.stopping_policy()['per_issue_cost_limit_usd'])
        self.assertIsNone(runner.stopping_policy()['per_issue_call_limit'])
        self.assertTrue(all('four-call' not in text and 'four total model calls' not in text for text in runner.prompts().values()))
        self.assertEqual(original.code_hashes(),json.loads(original.BUNDLE.read_bytes())['implementation_sha256'])

    def test_quality_rules_are_unchanged(self):
        from differential_feedback.reviewed_workflow import _quality
        candidate=proposal(DIRECT,'trigger','False','bool')
        from differential_feedback.joint_revision import construct_joint_pair
        pair,_=construct_joint_pair(candidate)
        self.assertEqual(engine._quality(pair,'differential','v37',candidate),_quality(pair,'differential','v37',candidate))

    def test_run_phase_sequences_generation_then_evaluation_and_stops_on_error(self):
        for fail in (False,True):
            with self.subTest(fail=fail),tempfile.TemporaryDirectory() as folder:
                directory=Path(folder);(directory/'ready.json').write_text('{}');events=[]
                def generate(bundle):
                    events.append('generation')
                    if fail:raise RuntimeError('overall study cap')
                with patch.object(runner,'DIRECTORY',directory),patch.object(runner,'load_bundle',return_value={}), \
                        patch.object(runner,'generate',side_effect=generate),patch.object(runner,'evaluate',side_effect=lambda bundle:events.append('evaluation')), \
                        patch.object(sys,'argv',['run_revision_limited_lite100.py','run','--provider-limit-confirmed']):
                    if fail:
                        with self.assertRaises(RuntimeError):runner.main()
                    else:runner.main()
                self.assertEqual(events,['generation'] if fail else ['generation','evaluation'])
                self.assertFalse((directory/'execution.lock').exists())


if __name__=='__main__':unittest.main()
