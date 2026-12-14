from copy import deepcopy
from dataclasses import replace
import json
import unittest

from differential_feedback.alignment_review import (ALIGNMENT_SCHEMA, build_alignment_evidence,
    prepare_alignment_request, validate_alignment_verdict)
from differential_feedback.quote_options import quote_options, evidence_quote_options, constrained_review_schema
from differential_feedback.models import Outcome, TestExecution
from differential_feedback.run_records import accepted_run_to_issue_result
from differential_feedback.study_inputs import build_v4_input_bundle
import test_v5_repair as fixtures
import test_v7_review as v7
from test_v12_review_repair import scripted_reviews


def evidence():
    return build_alignment_evidence(fixtures.ISSUE,fixtures.PAIR['target_test'],
        TestExecution('target',Outcome.FAILED,1,stderr='AssertionError: boundary mismatch'),review_profile='v15')


class V15QuoteOptionsTests(unittest.TestCase):
    def test_api_schema_limits_enum_types_counts_and_size(self):
        from differential_feedback.openai_generation import _api_schema
        for values in ([],['x','x'],[1],[{}],['x'*1001],['x'+str(i) for i in range(33)]):
            with self.subTest(values=str(values)[:40]),self.assertRaises(ValueError):
                _api_schema({'type':'string','enum':values})
        with self.assertRaises(ValueError):_api_schema({'type':'object','enum':['x']})
        original={'type':'string','enum':['','bound']};converted=_api_schema(original)
        converted['enum'].append('changed')
        self.assertEqual(original['enum'],['','bound'])

    def test_options_are_exact_and_preserve_backticks_unicode_and_whitespace(self):
        source='Title\r\n  `tmpdir` and `根` fail.\nValue  with   spaces.\n'
        choices=quote_options(source,'issue')
        self.assertIn('`tmpdir` and `根` fail.',choices)
        self.assertIn('Value  with   spaces.',choices)
        self.assertTrue(all(value in source for value in choices))
        self.assertNotIn('tmpdir and 根 fail.',choices)

    def test_large_sources_have_bounded_deterministic_options_and_diagnostic_priority(self):
        source=('uninteresting line\n'*1200)+'FileNotFoundError: important failure\n'+('x'*10000)
        for kind in ('issue','test','failure'):
            choices=quote_options(source,kind)
            self.assertLessEqual(len(choices),25)
            self.assertTrue(all(len(value)<=80 and value in source for value in choices))
            self.assertEqual(choices,quote_options(source,kind))
        self.assertIn('FileNotFoundError: important failure',quote_options(source,'failure'))

    def test_schema_does_not_mutate_legacy_contract_and_full_evidence_remains(self):
        original=deepcopy(ALIGNMENT_SCHEMA);bound=evidence()
        schema=constrained_review_schema(ALIGNMENT_SCHEMA,bound)
        self.assertEqual(ALIGNMENT_SCHEMA,original)
        self.assertEqual(schema['properties']['verdict']['enum'],['aligned','misaligned','unclear'])
        request,_=prepare_alignment_request(fixtures.ISSUE,bound,fixtures.CONFIG,review_profile='v15')
        actual=json.loads(request['input'])['untrusted_revision_context']['alignment_evidence']
        self.assertEqual(actual['target_source'],bound['target_source'])
        self.assertEqual(actual['buggy_execution']['failure_text'],bound['buggy_execution']['failure_text'])
        self.assertNotIn('control_test',request['input'])

    def test_local_validation_rejects_source_bound_but_unoffered_quotes(self):
        bound=evidence();options=evidence_quote_options(bound)
        review={'verdict':'aligned','reasoning':'Evidence-bound scripted judgment.',
                'repair_guidance':'Preserve the intended requirement.',
                **{key:next(item for item in values if item.strip()) for key,values in options.items()}}
        self.assertFalse(validate_alignment_verdict(review,bound,review_profile='v15'))
        review['failure_quote']='boundary mismatch'
        self.assertFalse(validate_alignment_verdict(review,bound,review_profile='v14'))
        self.assertIn('failure_quote_not_in_quote_options',validate_alignment_verdict(review,bound,review_profile='v15'))

    def test_empty_quotes_cannot_qualify_aligned_even_when_offered(self):
        review={'verdict':'aligned','issue_quote':'','test_quote':'','failure_quote':'',
                'reasoning':'There is not enough supported evidence.','repair_guidance':'Inspect the operation first.'}
        findings=validate_alignment_verdict(review,evidence(),review_profile='v15')
        self.assertEqual(sum(code.endswith('_required_for_alignment') for code in findings),3)
        review['verdict']='unclear'
        self.assertFalse(validate_alignment_verdict(review,evidence(),review_profile='v15'))

    def test_changed_source_changes_quote_schema_and_request_hash(self):
        first=evidence()
        second=build_alignment_evidence(fixtures.ISSUE,fixtures.PAIR['target_test'].replace('value','result'),
            TestExecution('target',Outcome.FAILED,1,stderr='AssertionError: different failure'),review_profile='v15')
        a,pa=prepare_alignment_request(fixtures.ISSUE,first,fixtures.CONFIG,review_profile='v15')
        b,pb=prepare_alignment_request(fixtures.ISSUE,second,fixtures.CONFIG,review_profile='v15')
        self.assertNotEqual(pa['request_sha256'],pb['request_sha256'])
        self.assertNotEqual(a['text']['format']['schema'],b['text']['format']['schema'])

    def test_both_arms_and_contract_repair_replay_with_constrained_quotes(self):
        for arm in ('baseline','differential'):
            with self.subTest(arm=arm):
                run,record,calls,_=v7.run_case(arm,profile='v15',reviewer_override=scripted_reviews(['quote','valid']))
                self.assertEqual(run.usage.calls,3)
                self.assertIn('enum',calls[1]['text']['format']['schema']['properties']['issue_quote'])
                accepted_run_to_issue_result(record)

    def test_v14_requests_keep_unconstrained_legacy_schema(self):
        _,record,calls,_=v7.run_case(profile='v14')
        self.assertNotIn('enum',calls[1]['text']['format']['schema']['properties']['issue_quote'])
        accepted_run_to_issue_result(record)

    def test_cli_collection_archive_batch_and_source_gates(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self,profile='v15')
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self,profile='v15',repair_first_review=True)
        bundle=build_v4_input_bundle(fixtures.ROOT,{'study_id':'quotes','validation_profile':'v15','instance_ids':['pytest-dev__pytest-8365']})
        self.assertIn('src/differential_feedback/quote_options.py',bundle['implementation_sha256'])
        self.assertIn('src/differential_feedback/counterfactual_revision.py',bundle['implementation_sha256'])
        import test_run_study as batch
        import test_github_source_cohort as sources
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self,profile='v15')
        check=sources.GithubSourceCohortTests();check.setUp()
        try:check.test_v5_source_gate_binds_profile_and_rejects_prior_v5_run(profile='v15')
        finally:check.doCleanups()


if __name__=='__main__':unittest.main()
