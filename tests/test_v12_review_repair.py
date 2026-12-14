"""Known invalid review quotes must not discard an otherwise frozen candidate."""

from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
import unittest

from differential_feedback.alignment_review import (ALIGNMENT_INSTRUCTIONS_V12,
    build_alignment_evidence, prepare_alignment_request, validate_alignment_verdict)
from differential_feedback.budget import BudgetLimits
from differential_feedback.models import Outcome, TestExecution
from differential_feedback.oracle_cues import source_oracle_cues
from differential_feedback.review_calibration import build_calibration_materials, _json_bytes
from differential_feedback.run_records import accepted_run_to_issue_result, rejected_run_to_issue_result
from differential_feedback.execution_coverage import execution_coverage
import test_v5_repair as fixtures
import test_v7_review as v7


def scripted_reviews(kinds):
    counter = 0
    def reviewer(payload):
        nonlocal counter
        kind = kinds[min(counter, len(kinds) - 1)]
        counter += 1
        response = v7.review_response(payload, 'misaligned' if kind == 'misaligned' else 'aligned',
                                      bad_quote=kind == 'quote', index=counter)
        if kind == 'json':
            response['output'][0]['content'][0]['text'] = '{invalid'
        elif kind == 'fields':
            response['output'][0]['content'][0]['text'] = '{}'
        elif kind == 'incomplete':
            response['status'] = 'incomplete'
        elif kind == 'refusal':
            response['output'][0]['content'] = [{'type':'refusal','refusal':'Scripted refusal'}]
        elif kind == 'usage_unknown':
            response['usage'] = None
        elif kind == 'timeout':
            raise TimeoutError('scripted transport uncertainty')
        return response
    return reviewer


class V12ReviewRepairTests(unittest.TestCase):
    def test_corrected_review_reuses_exact_evidence_and_does_not_execute_again(self):
        for arm in ('baseline','differential'):
            run,record,calls,executions = v7.run_case(arm,profile='v12',
                reviewer_override=scripted_reviews(['quote','valid']))
            self.assertEqual(run.status,'accepted_on_buggy_revision')
            self.assertEqual(run.usage.calls,3)
            self.assertEqual(executions,[1])
            accepted_run_to_issue_result(record)
            first=json.loads(calls[1]['input'])['untrusted_revision_context']
            repair=json.loads(calls[2]['input'])['untrusted_revision_context']
            self.assertEqual(first['alignment_evidence'],repair['alignment_evidence'])
            self.assertEqual(repair['review_contract_repair']['validation_findings'],['failure_quote_not_bound_to_evidence'])
            self.assertNotIn('review_contract_repair',first)
            self.assertNotIn('control_test',calls[2]['input'])
            self.assertNotIn('invented failure evidence',calls[2]['input'])
            self.assertEqual(record['attempts'][1]['state'],'alignment_review_invalid')
            self.assertEqual(record['attempts'][2]['source_attempt'],1)

    def test_completed_json_and_field_errors_can_be_repaired_once(self):
        for kind in ('json','fields'):
            run,record,_,executed = v7.run_case(profile='v12',reviewer_override=scripted_reviews([kind,'valid']))
            self.assertEqual(run.status,'accepted_on_buggy_revision')
            self.assertEqual(executed,[1])
            accepted_run_to_issue_result(record)

    def test_repeated_invalid_output_stops_without_spending_a_fourth_call(self):
        run,record,calls,_=v7.run_case(profile='v12',reviewer_override=scripted_reviews(['quote']))
        self.assertEqual(run.status,'alignment_review_invalid')
        self.assertEqual(len(calls),3)
        rejected_run_to_issue_result(record)

    def test_repaired_verdict_can_remain_misaligned_and_does_not_auto_accept(self):
        run,record,calls,_=v7.run_case(profile='v12',reviewer_override=scripted_reviews(['quote','misaligned']))
        self.assertEqual(run.status,'alignment_review_budget_exhausted')
        self.assertEqual(len(calls),3)
        rejected_run_to_issue_result(record)

    def test_repair_cannot_exceed_existing_call_budget(self):
        limits=BudgetLimits(2,60000,16000,.05)
        run,record,calls,_=v7.run_case(profile='v12',limits=limits,reviewer_override=scripted_reviews(['quote']))
        self.assertEqual(run.status,'alignment_review_budget_exhausted')
        self.assertEqual(len(calls),2)
        rejected_run_to_issue_result(record)

    def test_repair_respects_remaining_output_token_allowance(self):
        limits=BudgetLimits(4,60000,4300,.05)
        run,record,calls,_=v7.run_case(profile='v12',limits=limits,reviewer_override=scripted_reviews(['quote']))
        self.assertEqual(run.status,'alignment_review_budget_exhausted')
        self.assertEqual(len(calls),2)
        rejected_run_to_issue_result(record)

    def test_recovery_uses_last_available_slot_after_a_static_revision(self):
        invalid=dict(fixtures.PAIR,target_test='def test_bad():\n    assert False\n')
        run,record,_,executed=v7.run_case(profile='v12',candidates=[invalid,fixtures.PAIR],
            reviewer_override=scripted_reviews(['quote','valid']))
        self.assertEqual(run.status,'accepted_on_buggy_revision')
        self.assertEqual(run.usage.calls,4)
        self.assertEqual(executed,[2])
        self.assertEqual(record['attempts'][-1]['source_attempt'],2)
        accepted_run_to_issue_result(record)

    def test_incomplete_refused_unknown_usage_and_transport_failure_are_not_retried(self):
        for kind in ('incomplete','refusal','usage_unknown'):
            run,record,calls,_=v7.run_case(profile='v12',reviewer_override=scripted_reviews([kind,'valid']))
            self.assertEqual(len(calls),2)
            self.assertNotEqual(run.status,'accepted_on_buggy_revision')
            if kind != 'usage_unknown':
                rejected_run_to_issue_result(record)
        with self.assertRaises(TimeoutError):
            v7.run_case(profile='v12',reviewer_override=scripted_reviews(['timeout','valid']))

    def test_legacy_invalid_review_still_stops_after_two_calls(self):
        run,record,calls,_=v7.run_case(profile='v11',reviewer_override=scripted_reviews(['quote','valid']))
        self.assertEqual(run.status,'alignment_review_invalid')
        self.assertEqual(len(calls),2)
        rejected_run_to_issue_result(record)

    def test_replay_rejects_changed_repairs_sources_and_missing_required_repair(self):
        _,record,_,_=v7.run_case(profile='v12',reviewer_override=scripted_reviews(['quote','valid']))
        for mutate in ('source','evidence','feedback'):
            changed=deepcopy(record)
            if mutate=='source':
                changed['attempts'][2]['source_attempt']=2
            elif mutate=='evidence':
                changed['attempts'][2]['evidence_sha256']='0'*64
            else:
                changed['attempts'][2]['request']['input']+='tampered'
            with self.assertRaises(ValueError):
                accepted_run_to_issue_result(changed)
        _,old,_,_=v7.run_case(profile='v11',reviewer_override=scripted_reviews(['quote']))
        # A new-profile artifact cannot simply stop where the legacy profile did.
        old['validation_profile']='v12'
        with self.assertRaises(ValueError):
            rejected_run_to_issue_result(old)
        truncated=deepcopy(record)
        truncated['attempts']=truncated['attempts'][:2]
        truncated['status']='alignment_review_invalid'
        truncated['usage']={'calls':2,'input_tokens':200,'output_tokens':400,'cost_usd':.00053}
        with self.assertRaisesRegex(ValueError,'required review'):
            rejected_run_to_issue_result(truncated)
        _,invalid,_,_=v7.run_case(profile='v12',reviewer_override=scripted_reviews(['quote']))
        extra=deepcopy(invalid['attempts'][-1]);extra['number']=4
        invalid['attempts'].append(extra)
        with self.assertRaisesRegex(ValueError,'after termination'):
            rejected_run_to_issue_result(invalid)

    def test_multiple_reviews_do_not_produce_negative_calibration_coverage(self):
        _,record,_,_=v7.run_case(profile='v12',reviewer_override=scripted_reviews(['quote','valid']))
        digest=sha256(_json_bytes(record)).hexdigest()
        materials=build_calibration_materials([(digest,record)],'a'*64)
        self.assertEqual(materials['index']['generation_calls'],1)
        self.assertEqual(materials['index']['review_calls'],2)
        self.assertEqual(materials['index']['generation_calls_without_review'],0)
        self.assertEqual(len(materials['packets']),2)
        coverage=execution_coverage(record)
        self.assertEqual(coverage['generation_calls'],1)
        self.assertEqual(coverage['review_calls'],2)
        self.assertEqual(coverage['executed_targets'],1)

    def test_xml_root_cues_are_advisory_and_alias_aware(self):
        for prefix, expression in (('import xml.etree.ElementTree as ET','ET.parse(path).getroot()'),
                                   ('from xml.etree.ElementTree import parse as load_xml','load_xml(path).getroot()'),
                                   ('import xml.etree.ElementTree','xml.etree.ElementTree.parse(path).getroot()')):
            source=prefix+'\ndef test_report():\n    suite = '+expression+'\n    assert suite.attrib["hostname"]\n'
            cues=source_oracle_cues(source)
            self.assertEqual(cues[0]['bindings'],['suite'])
            self.assertIn('not runtime evidence',cues[0]['interpretation'])
            self.assertIn('variable name',cues[0]['review_question'])
        self.assertEqual(source_oracle_cues('x = unrelated.parse(path).getroot()'),[])
        self.assertEqual(source_oracle_cues('invalid ! python'),[])

    def test_cues_are_bounded_and_bound_to_source_in_review_requests(self):
        source='import xml.etree.ElementTree as ET\n'+'\n'.join(f'root{i} = ET.parse(path).getroot()' for i in range(20))
        self.assertEqual(len(source_oracle_cues(source)),8)
        target=TestExecution('target',Outcome.FAILED,1,stderr='boundary mismatch')
        evidence=build_alignment_evidence(fixtures.ISSUE,source,target,review_profile='v12')
        request,_=prepare_alignment_request(fixtures.ISSUE,evidence,fixtures.CONFIG,review_profile='v12')
        self.assertEqual(request['instructions'],ALIGNMENT_INSTRUCTIONS_V12)
        evidence['source_oracle_cues'][0]['bindings']=['fabricated']
        with self.assertRaisesRegex(ValueError,'cues differ'):
            prepare_alignment_request(fixtures.ISSUE,evidence,fixtures.CONFIG,review_profile='v12')

    def test_calibration_shares_source_cues_without_revealing_repair_verdicts(self):
        prefix='import xml.etree.ElementTree as ET\n'
        target=prefix+fixtures.PAIR['target_test'].replace('    value =',
            '    suite = ET.parse(path).getroot()\n    value =')
        control=prefix+fixtures.PAIR['control_test'].replace('    value =',
            '    suite = ET.parse(path).getroot()\n    value =')
        _,record,_,_=v7.run_case(profile='v12',candidates=[dict(fixtures.PAIR,target_test=target,control_test=control)],
            reviewer_override=scripted_reviews(['quote','valid']))
        materials=build_calibration_materials([(sha256(_json_bytes(record)).hexdigest(),record)],'b'*64)
        self.assertEqual(len(materials['packets']),2)
        for body in materials['packets'].values():
            text=body.decode('utf-8')
            self.assertIn('parsed_xml_root',text)
            self.assertNotIn('review_contract_repair',text)
            self.assertNotIn('alignment_review_invalid',text)

    def test_repair_feedback_accepts_only_bounded_local_codes(self):
        evidence=build_alignment_evidence(fixtures.ISSUE,fixtures.PAIR['target_test'],
            TestExecution('target',Outcome.FAILED,1,stderr='boundary mismatch'),review_profile='v12')
        for codes in ([],['arbitrary model instruction'],['review_json_invalid']*2,{'bad':'shape'}):
            with self.assertRaises(ValueError):
                prepare_alignment_request(fixtures.ISSUE,evidence,fixtures.CONFIG,review_profile='v12',repair_findings=codes)

    def test_v12_cli_both_arms(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self,profile='v12')

    def test_v12_archives_bind_source_cues_and_repair_contract(self):
        from differential_feedback.study_inputs import build_v4_input_bundle
        fixtures.V5RepairTests.test_v5_input_archive_binds_prompts_implementation_and_profile(self,profile='v12')
        bundle=build_v4_input_bundle(fixtures.ROOT,{'study_id':'v12_mock','validation_profile':'v12',
            'instance_ids':['pytest-dev__pytest-7432']})
        self.assertIn('src/differential_feedback/oracle_cues.py',bundle['implementation_sha256'])

    def test_v12_study_collection_finalization_and_calibration(self):
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(
            self,profile='v12',repair_first_review=True)

    def test_v12_batch_and_prospective_source_gate(self):
        import test_run_study as batch
        import test_github_source_cohort as sources
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self,profile='v12')
        source_test=sources.GithubSourceCohortTests()
        source_test.setUp()
        try:
            source_test.test_v5_source_gate_binds_profile_and_rejects_prior_v5_run(profile='v12')
        finally:
            source_test.doCleanups()
