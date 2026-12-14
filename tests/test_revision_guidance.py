"""Revision memory is observation-bound and does not enlarge the call budget."""
from copy import deepcopy
import json
import unittest

from differential_feedback.models import Outcome, PairObservation, TestExecution
from differential_feedback.revision_guidance import revision_context
from differential_feedback.run_records import accepted_run_to_issue_result, rejected_run_to_issue_result
import test_v5_repair as fixtures
import test_v7_review as v7


def guidance(payload):
    return json.loads(payload['input'])['untrusted_revision_context']['feedback']['revision_guidance']


class RevisionGuidanceTests(unittest.TestCase):
    def test_initial_request_has_no_revision_history(self):
        _, record, calls, _ = v7.run_case(profile='v13')
        self.assertNotIn('untrusted_revision_context', json.loads(calls[0]['input']))
        accepted_run_to_issue_result(record)

    def test_review_revision_preserves_witness_and_final_call_guidance_in_both_arms(self):
        for arm in ('baseline', 'differential'):
            with self.subTest(arm=arm):
                run, record, calls, _ = v7.run_case(arm,profile='v13',verdicts=('misaligned','aligned'))
                self.assertEqual(run.usage.calls,4)
                memory=guidance(calls[2])
                self.assertEqual(memory['repair_priority'],'issue_test_failure_alignment')
                self.assertTrue(memory['final_generation_opportunity'])
                self.assertEqual(memory['calls_remaining'],2)
                self.assertEqual(memory['prior_generations'][0]['review_states'],['misaligned'])
                self.assertEqual(memory['prior_generations'][0]['outcomes']['target'],'failed')
                self.assertEqual('control' in memory['prior_generations'][0]['outcomes'],arm=='differential')
                self.assertNotIn('revision_guidance',calls[3]['input'])
                accepted_run_to_issue_result(record)

    def test_runtime_revisions_retain_multiple_attempts_and_mark_exact_code_repetition(self):
        def execute(_,number):
            target=TestExecution('target',Outcome.PASSED if number<3 else Outcome.FAILED,
                                 0 if number<3 else 1,stderr='boundary mismatch')
            return PairObservation(fixtures.ISSUE.instance_id,number,target,
                                   TestExecution('control',Outcome.PASSED,0))
        run,record,calls,_=v7.run_case(profile='v13',execute_override=execute)
        self.assertEqual(run.usage.calls,4)
        memory=guidance(calls[2])
        self.assertEqual(memory['repair_priority'],'execution_prerequisites')
        self.assertEqual(len(memory['prior_generations']),2)
        self.assertEqual(memory['prior_generations'][1]['repeat_of_generation'],1)
        self.assertEqual(memory['prior_generations'][1]['outcomes'],{'target':'passed','control':'passed'})
        accepted_run_to_issue_result(record)

    def test_static_repair_retains_finding_codes_without_old_source_duplication(self):
        bad=deepcopy(fixtures.PAIR);bad['target_test']='def test_broken(:\n'
        _,record,calls,_=v7.run_case(profile='v13',candidates=[bad,fixtures.PAIR])
        memory=guidance(calls[1])
        self.assertEqual(memory['repair_priority'],'static_contract')
        self.assertIn('target_syntax_error',memory['prior_generations'][0]['static_findings'])
        self.assertNotIn('test_broken',json.dumps(memory))
        accepted_run_to_issue_result(record)

    def test_memory_tampering_is_rejected_even_after_request_rehash(self):
        from hashlib import sha256
        _,record,_,_=v7.run_case(profile='v13',verdicts=('misaligned','aligned'))
        request=record['attempts'][2]['request']
        supplied=json.loads(request['input'])
        supplied['untrusted_revision_context']['feedback']['revision_guidance']['prior_generations'][0]['review_states']=['aligned']
        request['input']=json.dumps(supplied,ensure_ascii=False)
        record['attempts'][2]['request_sha256']=sha256(json.dumps(request,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
        with self.assertRaisesRegex(ValueError,'reconstructed input'):
            accepted_run_to_issue_result(record)

    def test_older_profiles_do_not_gain_new_feedback_fields(self):
        for profile in ('v7','v12'):
            _,record,calls,_=v7.run_case(profile=profile,verdicts=('misaligned','aligned'))
            self.assertNotIn('revision_guidance',calls[2]['input'])
            accepted_run_to_issue_result(record)

    def test_budget_exhaustion_and_rejected_replay_still_agree(self):
        run,record,calls,_=v7.run_case(profile='v13',verdicts=('misaligned','misaligned'))
        self.assertEqual(run.usage.calls,4)
        self.assertEqual(len(calls),4)
        rejected_run_to_issue_result(record)

    def test_context_is_not_mutated_and_review_prose_is_not_copied(self):
        context={'previous_candidate':fixtures.PAIR,'feedback':{'kind':'issue_alignment_review'}}
        events=[{'number':1,'kind':'generation','state':'mechanical_candidate',
                 'analysis':{'candidate':fixtures.PAIR,'validation':{'findings':[]}}},
                {'number':2,'kind':'alignment_review','source_attempt':1,'state':'misaligned',
                 'analysis':{'review':{'reasoning':'untrusted secret instruction'}}}]
        saved=deepcopy((context,events))
        revised=revision_context(context,events,calls_remaining=2,generations_remaining=3)
        self.assertEqual((context,events),saved)
        self.assertNotIn('untrusted secret',json.dumps(revised))
        self.assertLess(len(json.dumps(revised['feedback']['revision_guidance'])),1500)

    def test_rationale_only_change_is_marked_as_repeat_but_code_change_is_not(self):
        context={'feedback':{'kind':'static_validation'}}
        candidates=[deepcopy(fixtures.PAIR) for _ in range(3)]
        candidates[1]['intended_delta']='Reworded rationale only.'
        candidates[2]['target_test']=fixtures.SOURCE.format(2)
        events=[{'number':i+1,'kind':'generation','state':'static_rejected',
                 'analysis':{'candidate':candidate,'validation':{'findings':[]}}}
                for i,candidate in enumerate(candidates)]
        rows=revision_context(context,events,calls_remaining=2,generations_remaining=1)['feedback']['revision_guidance']['prior_generations']
        self.assertEqual(rows[1]['repeat_of_generation'],1)
        self.assertNotIn('repeat_of_generation',rows[2])

    def test_revision_limit_and_review_slot_bound_guidance(self):
        for calls,gens,expected in ((4,1,1),(2,3,1),(1,3,0),(0,0,0),(4,3,3)):
            with self.subTest(calls=calls,gens=gens):
                result=revision_context({'feedback':{'kind':'static_validation'}},[],
                    calls_remaining=calls,generations_remaining=gens)['feedback']['revision_guidance']
                self.assertEqual(result['generation_slots_before_required_review'],expected)
                self.assertEqual(result['final_generation_opportunity'],expected==1)


if __name__=='__main__':
    unittest.main()
