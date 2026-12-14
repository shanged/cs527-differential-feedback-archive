"""Builtin-fixture setup repair and matched execution environment contracts."""
from copy import deepcopy
import json
import unittest

import test_v5_repair as fixtures
import test_v7_review as v7
from differential_feedback.fixture_bindings import unresolved_fixture_bindings
from differential_feedback.models import Outcome, PairObservation, TestExecution
from differential_feedback.reviewed_workflow import _quality
from differential_feedback.run_records import accepted_run_to_issue_result


class V29FixtureTests(unittest.TestCase):
    def test_missing_fixture_is_an_unresolved_global_not_a_semantic_failure(self):
        source='def test_username():\n    child = tmp_path / "test_inner.py"\n    assert child\n'
        self.assertEqual(unresolved_fixture_bindings(source),(('test_username','tmp_path'),))
        for name in ('tmp_path_factory','tmpdir','tmpdir_factory','monkeypatch','capsys','capfd','caplog','request'):
            self.assertEqual(unresolved_fixture_bindings(f'def test_use():\n    assert {name}\n'),(('test_use',name),))

    def test_arguments_locals_globals_imports_closures_and_attributes_are_not_missing(self):
        for source in ['def test_x(tmp_path):\n    assert tmp_path\n',
                'def test_x():\n    tmp_path = object()\n    assert tmp_path\n',
                'tmp_path = object()\ndef test_x():\n    assert tmp_path\n',
                'from pathlib import Path as tmp_path\ndef test_x():\n    assert tmp_path\n',
                'def test_x(tmp_path):\n    def helper():\n        return tmp_path\n    assert helper()\n',
                'def test_x():\n    assert obj.tmp_path\n',
                'def test_x():\n    assert (lambda tmp_path: tmp_path)(1)\n',
                'def test_x():\n    def unused():\n        return tmp_path\n    assert True\n',
                'def test_x():\n    values = (tmp_path for value in range(2))\n    assert values\n',
                'def test_x(tmp_path):\n    assert [tmp_path for value in range(2)]\n',
                'def define():\n    global tmp_path\n    tmp_path = object()\ndef test_x():\n    define()\n    assert tmp_path\n']:
            self.assertFalse(unresolved_fixture_bindings(source),source)

    def test_embedded_programs_and_non_fixture_names_are_not_reinterpreted(self):
        source='def test_x():\n    child = "def test_inner():\\n    assert tmp_path\\n"\n    assert run(child)\n'
        self.assertFalse(unresolved_fixture_bindings(source))
        self.assertFalse(unresolved_fixture_bindings('def test_x():\n    assert unknown_user_name\n'))
        self.assertFalse(unresolved_fixture_bindings('def unused():\n    return tmp_path\ndef test_x():\n    assert True\n'))

    def test_dynamic_namespace_and_unsupported_sources_do_not_assert_false_certainty(self):
        for source in ['from helper import *\ndef test_x():\n    assert tmp_path\n',
                'globals().update(mapping)\ndef test_x():\n    assert tmp_path\n',
                'def broken(:', 'x'*20001, None]:
            self.assertFalse(unresolved_fixture_bindings(source))

    def test_pair_and_baseline_share_the_new_preflight_without_changing_legacy_policy(self):
        raw=json.loads(fixtures.response('differential',profile='v29')['output'][0]['content'][0]['text'])
        raw['target_test']=raw['target_test'].replace('    trigger = 0','    path = tmp_path / "case"\n    trigger = 0')
        from differential_feedback.ini_control import construct_ini_pair
        candidate,codes=construct_ini_pair(raw);self.assertFalse(codes)
        self.assertTrue(_quality(candidate,'differential','v28',raw).valid)
        checked=_quality(candidate,'differential','v29',raw)
        self.assertFalse(checked.valid)
        self.assertEqual({f.code for f in checked.findings},{'fixture_binding_missing'})
        baseline={'target_test':raw['target_test'],'expected_buggy_behavior':'fails'}
        self.assertFalse(_quality(baseline,'baseline','v29').valid)
        self.assertTrue(_quality(baseline,'baseline','v28').valid)

    def test_static_setup_repair_preserves_the_slots_for_another_trigger_and_fresh_review(self):
        good=json.loads(fixtures.response('differential',profile='v29')['output'][0]['content'][0]['text'])
        bad=deepcopy(good);bad['target_test']=bad['target_test'].replace('    trigger = 0','    path = tmp_path / "case"\n    trigger = 0')
        def execute(candidate,number):
            # Scripted execution isolates the scheduler consequence. It is not
            # evidence that a real issue is reproduced by these fixture tests.
            target=TestExecution('target',Outcome.PASSED if number==2 else Outcome.FAILED,
                0 if number==2 else 1,stderr='boundary mismatch' if number!=2 else '')
            return PairObservation(fixtures.ISSUE.instance_id,number,target,TestExecution('control',Outcome.PASSED,0))
        run,record,calls,executed=v7.run_case(profile='v29',candidates=[bad,good],execute_override=execute)
        self.assertEqual(run.status,'accepted_on_buggy_revision')
        self.assertEqual(executed,[2,3])
        self.assertEqual([e['kind'] for e in record['attempts']],['generation']*3+['alignment_review'])
        self.assertIn('fixture_binding_missing',calls[1]['input'])
        accepted_run_to_issue_result(record)

    def test_cli_collection_batch_and_frozen_platform_contract(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self,profile='v29')
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self,profile='v29',repair_first_review=True)
        import test_run_study as batch
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self,profile='v29')
        from differential_feedback.study_inputs import build_v4_input_bundle
        bundle=build_v4_input_bundle(fixtures.ROOT,{'study_id':'fixture_preflight','validation_profile':'v29',
            'instance_ids':['pytest-dev__pytest-8365']})
        self.assertIn('src/differential_feedback/fixture_bindings.py',bundle['implementation_sha256'])
        for arm in ('pair','target'):
            for phase in ('generation','revision'):
                self.assertIn('pinned Linux image',bundle['request_files'][f'prompts/{arm}_{phase}_issue_only_v29.txt'])
        self.assertEqual((fixtures.ROOT/'prompts/issue_alignment_review_v28.txt').read_bytes(),
                         (fixtures.ROOT/'prompts/issue_alignment_review_v29.txt').read_bytes())


if __name__=='__main__':unittest.main()
