"""Paired trigger construction, embedded source fidelity and strict acceptance."""
import ast
from copy import deepcopy
from hashlib import sha256
import json
import os
import subprocess
import sys
import unittest

import test_v5_repair as fixtures
import test_v7_review as v7
from differential_feedback.binding_control import construct_binding_pair
from differential_feedback.reviewed_workflow import _quality
from differential_feedback.run_records import accepted_run_to_issue_result
from differential_feedback.study_inputs import build_v4_input_bundle


SOURCE='def test_boundary():\n    trigger = 0\n    value = f(trigger)\n    assert value == 1\n'


def proposal(source=SOURCE,binding='trigger',kind='int',value='1'):
    return {'target_test':source,'control_edit':{'binding':binding,'literal_type':kind,'value':value},
        'intended_delta':'Only the issue-triggering input changes.',
        'expected_buggy_behavior':{'target':'fails','control':'passes'}}


class V24BindingControlTests(unittest.TestCase):
    def test_control_changes_one_binding_and_preserves_target_and_proposal(self):
        raw=proposal();original=deepcopy(raw);pair,codes=construct_binding_pair(raw)
        self.assertFalse(codes);self.assertEqual(raw,original)
        self.assertEqual(pair['target_test'],SOURCE)
        self.assertEqual(pair['control_test'],SOURCE.replace('trigger = 0','trigger = 1'))
        self.assertTrue(_quality(pair,'differential','v24',raw).valid)

    def test_embedded_condition_edit_needs_no_escaped_source_anchor(self):
        inner='import pytest\ncondition = "skip"\n@pytest.mark.skipif(condition, reason="reported condition")\ndef test_inner():\n    assert True\n'
        for literal in (repr(inner),'"""'+inner+'"""'):
            source='def test_boundary():\n    source = '+literal+'\n    value = run(source)\n    assert value == 1\n'
            raw=proposal(source,'source/condition','str','skip ');pair,codes=construct_binding_pair(raw)
            self.assertFalse(codes)
            target_program=ast.parse(pair['target_test']).body[0].body[0].value.value
            control_program=ast.parse(pair['control_test']).body[0].body[0].value.value
            self.assertEqual(target_program,inner)
            self.assertEqual(control_program,inner.replace('condition = "skip"',"condition = 'skip '"))
            self.assertEqual(pair['target_test'].count('\n'),pair['control_test'].count('\n'))
            self.assertTrue(_quality(pair,'differential','v24',raw).valid)

    def test_nested_containers_bytes_and_qualifier_disambiguation(self):
        child='trigger = 0\ndef test_child():\n    assert trigger == 0\n'
        middle='source = '+repr(child)+'\n'
        source='def test_boundary():\n    source = '+repr(middle.encode())+'\n    trigger = 0\n    value = run(source)\n    assert value == 1\n'
        pair,codes=construct_binding_pair(proposal(source,'trigger'))
        self.assertEqual(codes,('control_binding_ambiguous',));self.assertEqual(pair['target_test'],pair['control_test'])
        pair,codes=construct_binding_pair(proposal(source,'source/source/trigger'))
        self.assertFalse(codes)
        outer=ast.parse(pair['control_test']).body[0].body[0].value.value
        self.assertIsInstance(outer,bytes)
        inner=ast.parse(outer.decode()).body[0].value.value
        self.assertIn('trigger = 1',inner)

    def test_unicode_byte_offsets_and_universal_newlines_are_correct(self):
        for newline in ('\n','\r\n','\r'):
            source=('def test_boundary():\n    説明 = "日本語"; trigger = 0\n    value = f(trigger)\n    assert value == 1\n').replace('\n',newline)
            pair,codes=construct_binding_pair(proposal(source))
            self.assertFalse(codes)
            self.assertEqual(pair['control_test'],source.replace('trigger = 0','trigger = 1'))

    def test_typed_values_are_data_and_all_supported_types_are_bounded(self):
        for kind,value,expected in [('str','quote"\\newline\n', 'quote"\\newline\n'),('bytes_hex','00ff',b'\x00\xff'),
                ('int','-12',-12),('float','1.25e2',125.0),('bool','true',True),('none','null',None)]:
            pair,codes=construct_binding_pair(proposal(kind=kind,value=value))
            self.assertFalse(codes,(kind,codes))
            actual=ast.literal_eval(ast.parse(pair['control_test']).body[0].body[0].value)
            self.assertIs(type(actual),type(expected));self.assertEqual(actual,expected)
        for kind,value in [('int','__import__("os").system("echo bad")'),('int','true'),('float','NaN'),
                ('float','1e999'),('bytes_hex','z1'),('bytes_hex','0'),('bool','True'),('none','None'),
                ('str','x'*513),('int','9'*30),('function','x')]:
            pair,codes=construct_binding_pair(proposal(kind=kind,value=value))
            self.assertEqual(codes,('control_binding_literal_invalid',),(kind,value[:20]))
            self.assertEqual(pair['control_test'],SOURCE)

    def test_missing_rebound_ambiguous_and_nonliteral_assignments_fail_closed(self):
        for source,binding,code in [(SOURCE,'missing','missing'),(SOURCE,'trigger.value','selector_invalid'),
                (SOURCE.replace('trigger = 0','trigger = factory()'),'trigger','missing'),
                (SOURCE.replace('trigger = 0','trigger = 0\n    trigger = 2'),'trigger','ambiguous'),
                (SOURCE.replace('trigger = 0','left = trigger = 0'),'trigger','missing')]:
            pair,codes=construct_binding_pair(proposal(source,binding))
            self.assertEqual(codes,('control_binding_'+code,));self.assertEqual(pair['target_test'],pair['control_test'])
        self.assertEqual(construct_binding_pair(proposal(value='0'))[1],('control_binding_no_change',))

    def test_whole_child_program_cannot_be_replaced_as_one_input(self):
        source='def test_boundary():\n    source = "trigger = 0\\n"\n    value = run(source)\n    assert value == 1\n'
        pair,codes=construct_binding_pair(proposal(source,'source','str','assert False'))
        self.assertEqual(codes,('control_binding_missing',))
        self.assertEqual(pair['target_test'],pair['control_test'])

    def test_oversized_complex_and_deep_source_stop_without_execution(self):
        for source,code in [(SOURCE+'#'*20000,'target_oversized'),('def broken(:','source_unsupported'),
                ('trigger=0\n'+'x=0\n'*1000,'source_unsupported')]:
            pair,codes=construct_binding_pair(proposal(source))
            self.assertEqual(codes,('control_binding_'+code,))
            self.assertEqual(pair['target_test'],pair['control_test'])
        source='trigger=0\n'
        for _ in range(6):source='source='+repr(source)+'\n'
        self.assertEqual(construct_binding_pair(proposal(source))[1],('control_binding_source_unsupported',))
        pair,codes=construct_binding_pair(proposal('raise RuntimeError("never execute")\n'+SOURCE))
        self.assertFalse(codes);self.assertIn('raise RuntimeError',pair['control_test'])

    def test_constructed_pair_is_exactly_reproducible_in_fresh_processes(self):
        inner='condition = "skip"\ndef test_inner():\n    assert True\n'
        raw=proposal('def test_boundary():\n    source = '+repr(inner)+'\n    value=run(source)\n    assert value==1\n','source/condition','str','skip ')
        expected=construct_binding_pair(raw)[0]
        env=os.environ.copy();env['PYTHONPATH']=str(fixtures.ROOT/'src');env.pop('OPENAI_API_KEY',None)
        script='import json,sys;from differential_feedback.binding_control import construct_binding_pair;p,c=construct_binding_pair(json.load(sys.stdin));assert not c;print(json.dumps(p,sort_keys=True))'
        for _ in range(2):
            result=subprocess.run([sys.executable,'-c',script],input=json.dumps(raw),capture_output=True,
                text=True,env=env,check=True,timeout=20)
            self.assertEqual(json.loads(result.stdout),expected)

    def test_oracle_bindings_remain_rejected_and_body_changes_are_unrepresentable(self):
        source=SOURCE.replace('trigger = 0','expected = 0').replace('f(trigger)','f(0)').replace('value == 1','value == expected')
        raw=proposal(source,'expected');pair,codes=construct_binding_pair(raw)
        self.assertFalse(codes)
        self.assertFalse(_quality(pair,'differential','v24',raw).valid)
        for malformed in (proposal()|{'control_edit':{'before':'raise','after':'return 1'}},
                          proposal()|{'control_edit':{'binding':'trigger','literal_type':'int','value':1}}):
            with self.assertRaises(ValueError):construct_binding_pair(malformed)

    def test_invalid_selector_repairs_and_retains_raw_proposal(self):
        raw=proposal(binding='wrong');good=proposal()
        run,record,calls,executed=v7.run_case(profile='v24',candidates=[raw,good])
        self.assertEqual(executed,[2]);self.assertEqual(run.status,'accepted_on_buggy_revision')
        feedback=json.loads(calls[1]['input'])['untrusted_revision_context']['feedback']['binding_control_repair']
        self.assertEqual(feedback['previous_control_edit'],raw['control_edit'])
        self.assertIn({'binding':'trigger','target_type':'int'},feedback['available_bindings'])
        self.assertEqual(feedback['target_sha256'],sha256(SOURCE.encode()).hexdigest())
        self.assertNotIn('binding_control_repair',calls[-1]['input'])
        accepted_run_to_issue_result(record)

    def test_both_failed_pair_is_not_accepted_and_fresh_review_is_required(self):
        from differential_feedback.models import TestExecution,Outcome,PairObservation
        def execute(_,number):
            return PairObservation(fixtures.ISSUE.instance_id,number,TestExecution('target',Outcome.FAILED,1,stderr='boundary mismatch'),
                TestExecution('control',Outcome.FAILED,1,stderr='boundary mismatch'))
        run,record,_,_=v7.run_case(profile='v24',candidates=[proposal()],execute_override=execute)
        self.assertNotEqual(run.status,'accepted_on_buggy_revision')
        with self.assertRaises(ValueError):accepted_run_to_issue_result(record)

    def test_replay_rejects_changed_binding_value_or_materialized_control(self):
        for tamper in ('proposal','control'):
            _,record,_,_=v7.run_case(profile='v24')
            if tamper=='proposal':record['attempts'][0]['analysis']['pair_edit_proposal']['control_edit']['value']='2'
            else:record['attempts'][0]['analysis']['candidate']['control_test']+='# altered\n'
            with self.assertRaises(ValueError):accepted_run_to_issue_result(record)

    def test_cli_collection_batch_and_frozen_schema(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self,profile='v24')
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self,profile='v24',repair_first_review=True)
        import test_run_study as batch
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self,profile='v24')
        bundle=build_v4_input_bundle(fixtures.ROOT,{'study_id':'binding','validation_profile':'v24','instance_ids':['pytest-dev__pytest-7373']})
        self.assertIn('schemas/pair_binding_candidate.schema.json',bundle['request_files'])
        self.assertNotIn('schemas/pair_edit_candidate.schema.json',bundle['request_files'])
        self.assertIn('src/differential_feedback/binding_control.py',bundle['implementation_sha256'])
        for phase in ('generation','revision'):
            self.assertEqual((fixtures.ROOT/f'prompts/target_{phase}_issue_only_v23.txt').read_bytes(),
                             (fixtures.ROOT/f'prompts/target_{phase}_issue_only_v24.txt').read_bytes())


if __name__=='__main__':unittest.main()
