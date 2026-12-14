from copy import deepcopy
import json
import unittest

from differential_feedback.alignment_review import (build_alignment_evidence,prepare_alignment_request,
    analyze_alignment_response,analysis_review_findings)
from differential_feedback.review_references import reference_catalog,resolve_references,reference_findings
from differential_feedback.models import Outcome,TestExecution
from differential_feedback.run_records import accepted_run_to_issue_result
from differential_feedback.study_inputs import build_v4_input_bundle
import test_v5_repair as fixtures
import test_v7_review as v7
from test_v12_review_repair import scripted_reviews


def evidence():
    return build_alignment_evidence(fixtures.ISSUE,fixtures.PAIR['target_test'],
        TestExecution('target',Outcome.FAILED,1,stderr='AssertionError: boundary mismatch'),review_profile='v16')


class V16ReviewReferenceTests(unittest.TestCase):
    def test_schema_is_legacy_and_generation_prompts_are_byte_identical_to_v13(self):
        a,_=prepare_alignment_request(fixtures.ISSUE,evidence(),fixtures.CONFIG,review_profile='v13')
        b,_=prepare_alignment_request(fixtures.ISSUE,evidence(),fixtures.CONFIG,review_profile='v16')
        self.assertEqual(a['text']['format']['schema'],b['text']['format']['schema'])
        for arm in ('pair','target'):
            for phase in ('generation','revision'):
                old=fixtures.ROOT/f'prompts/{arm}_{phase}_issue_only_v13.txt'
                new=fixtures.ROOT/f'prompts/{arm}_{phase}_issue_only_v16.txt'
                self.assertEqual(old.read_bytes(),new.read_bytes())

    def test_reference_roundtrip_resolves_exact_source_and_keeps_raw_ids(self):
        bound=evidence();payload,_=prepare_alignment_request(fixtures.ISSUE,bound,fixtures.CONFIG,review_profile='v16')
        response=v7.review_response(payload)
        analysis=analyze_alignment_response(response,fixtures.CONFIG,bound,fixtures.PAIR,review_profile='v16')
        self.assertIsNone(analysis['error'])
        self.assertTrue(analysis['review_reference_ids']['issue_quote'].startswith('I'))
        self.assertIn(analysis['review']['failure_quote'],bound['buggy_execution']['failure_text'])
        self.assertFalse(analysis_review_findings(analysis,bound,review_profile='v16'))

    def test_cross_field_ids_unknown_ids_and_mutated_resolution_are_rejected(self):
        bound=evidence();catalog=reference_catalog(bound)
        raw={'verdict':'aligned','reasoning':'A scripted source-bound assessment.',
             'repair_guidance':'Preserve the intended requirement.',
             **{field:next(key for key,value in values.items() if value) for field,values in catalog.items()}}
        resolved,ids=resolve_references(raw,bound)
        analysis={'review':resolved,'review_reference_ids':ids}
        self.assertFalse(reference_findings(analysis,bound))
        for wrong in ('T01','I999','copied issue text','I01 altered'):
            changed=deepcopy(analysis);changed['review_reference_ids']['issue_quote']=wrong
            self.assertIn('issue_quote_reference_invalid',reference_findings(changed,bound))
        analysis['review']['test_quote']='altered source'
        self.assertIn('test_quote_reference_invalid',reference_findings(analysis,bound))

    def test_none_can_support_unclear_but_never_aligned(self):
        raw={'verdict':'unclear','reasoning':'Insufficient evidence to decide.',
             'repair_guidance':'Inspect the actual operation.',
             'issue_quote':'none','test_quote':'none','failure_quote':'none'}
        resolved,ids=resolve_references(raw,evidence());analysis={'review':resolved,'review_reference_ids':ids}
        self.assertFalse(analysis_review_findings(analysis,evidence(),review_profile='v16'))
        analysis['review']['verdict']='aligned'
        self.assertTrue(analysis_review_findings(analysis,evidence(),review_profile='v16'))

    def test_both_arms_contract_repair_and_blinding(self):
        for arm in ('baseline','differential'):
            run,record,calls,executed=v7.run_case(arm,profile='v16',reviewer_override=scripted_reviews(['quote','valid']))
            self.assertEqual(run.usage.calls,3);self.assertEqual(executed,[1])
            accepted_run_to_issue_result(record)
            for call in calls[1:]:
                self.assertNotIn('control_test',call['input'])
                self.assertIn('review_quote_catalog',call['input'])

    def test_v16_keeps_v13_revision_memory_without_v14_changes(self):
        _,record,calls,_=v7.run_case(profile='v16',verdicts=('misaligned','aligned'))
        feedback=json.loads(calls[2]['input'])['untrusted_revision_context']['feedback']
        self.assertEqual(feedback['revision_guidance']['version'],1)
        self.assertNotIn('current_contrast',feedback);self.assertNotIn('last_execution_witness',feedback)
        accepted_run_to_issue_result(record)

    def test_reference_metadata_tampering_is_rejected_by_replay(self):
        _,record,_,_=v7.run_case(profile='v16')
        record['attempts'][1]['analysis']['review_reference_ids']['test_quote']='T999'
        with self.assertRaises(ValueError):accepted_run_to_issue_result(record)

    def test_cli_archive_collection_batch_and_source_gates(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self,profile='v16')
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self,profile='v16',repair_first_review=True)
        bundle=build_v4_input_bundle(fixtures.ROOT,{'study_id':'refs','validation_profile':'v16','instance_ids':['pytest-dev__pytest-8365']})
        self.assertIn('src/differential_feedback/review_references.py',bundle['implementation_sha256'])
        import test_run_study as batch
        import test_github_source_cohort as sources
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self,profile='v16')
        check=sources.GithubSourceCohortTests();check.setUp()
        try:check.test_v5_source_gate_binds_profile_and_rejects_prior_v5_run(profile='v16')
        finally:check.doCleanups()


if __name__=='__main__':unittest.main()
