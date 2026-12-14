"""Bounded root metadata must preserve test semantics and evidence separation."""

from copy import deepcopy
from dataclasses import asdict
import json
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from differential_feedback.alignment_review import (build_alignment_evidence, prepare_alignment_request,
    validate_alignment_verdict, ALIGNMENT_INSTRUCTIONS_V13)
from differential_feedback.container_executor import (_BOOTSTRAP, _REPAIR_PLUGIN, run_member_in_container,
    run_fixed_target_in_container)
from differential_feedback.container_plan import ContainerPlan
from differential_feedback.models import Outcome, TestExecution
from differential_feedback.reviewed_workflow import _mechanical_execution
from differential_feedback.review_calibration import build_calibration_materials, _json_bytes
from differential_feedback.run_records import accepted_run_to_issue_result
from differential_feedback.xml_runtime import (XML_MARKER, XML_PLUGIN_EXTENSION, append_xml_observations,
    split_xml_observations, make_xml_bootstrap, validate_xml_observations)
from test_container_executor import transport, PASSED_XML as PASS_XML
import test_v5_repair as fixtures
import test_v7_review as v7
from test_v12_review_repair import scripted_reviews
from differential_feedback.approved_issues import ApprovedIssue


EVENT={'source_line':2,'root_tag':'testsuites','root_attribute_names':[], 'child_tags':['testsuite'],
       'root_tag_truncated':False,'attributes_truncated':False,'children_truncated':False}


class V13XmlRuntimeTests(unittest.TestCase):
    def _smoke_module(self):
        spec=importlib.util.spec_from_file_location('xml_smoke',fixtures.ROOT/'scripts/smoke_xml_oracles.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        return module
    def _plugin(self):
        namespace={}
        exec(compile(_REPAIR_PLUGIN+XML_PLUGIN_EXTENSION,'trusted-observation-plugin','exec'),namespace)
        return namespace

    def test_candidate_call_is_observed_and_returned_root_identity_is_preserved(self):
        original=ET.ElementTree.getroot
        namespace=self._plugin()
        root=ET.fromstring('<testsuites><testsuite hostname="private-value"/></testsuites>')
        tree=ET.ElementTree(root)
        with tempfile.TemporaryDirectory(dir=fixtures.ROOT/'tests') as folder:
            report=Path(folder)/'xml.json'
            with patch.dict(os.environ,{'DIFF_FEEDBACK_CANDIDATE_PATH':'trusted-fixture.py',
                                        'DIFF_FEEDBACK_XML_PATH':str(report)}):
                namespace['pytest_configure'](None)
                try:
                    context={'tree':tree}
                    exec(compile('observed = tree.getroot()','trusted-fixture.py','exec'),context)
                    self.assertIs(context['observed'],root)
                    self.assertEqual(namespace['_xml_observations'][0]['root_tag'],'testsuites')
                    root.tag='changed-after-observation'
                    self.assertEqual(namespace['_xml_observations'][0]['root_tag'],'testsuites')
                finally:
                    namespace['pytest_unconfigure'](None)
            self.assertIs(ET.ElementTree.getroot,original)
            raw=report.read_text()
            self.assertNotIn('private-value',raw)
            self.assertEqual(json.loads(raw)[0]['child_tags'],['testsuite'])

    def test_non_candidate_calls_are_excluded_and_original_exceptions_propagate(self):
        namespace=self._plugin()
        with patch.dict(os.environ,{'DIFF_FEEDBACK_CANDIDATE_PATH':'different-file.py'}):
            namespace['pytest_configure'](None)
            try:
                tree=ET.ElementTree(ET.Element('root'))
                self.assertIs(tree.getroot(),tree.getroot())
                self.assertEqual(namespace['_xml_observations'],[])
                with self.assertRaises(TypeError):tree.getroot(unexpected=True)
                with self.assertRaises(ET.ParseError):ET.fromstring('<broken')
            finally:namespace['pytest_unconfigure'](None)

    def test_original_class_hook_is_restored_even_if_module_alias_changes(self):
        original_class=ET.ElementTree;original_method=original_class.getroot
        namespace=self._plugin();namespace['pytest_configure'](None)
        try:
            with patch.object(ET,'ElementTree',lambda: None):
                namespace['pytest_unconfigure'](None)
            self.assertIs(original_class.getroot,original_method)
        finally:original_class.getroot=original_method

    def test_snapshot_errors_do_not_replace_root_or_outcome(self):
        namespace=self._plugin()
        namespace['pytest_configure'](None)
        try:
            root=ET.Element('root');root.tag=object()
            with patch.dict(os.environ,{'DIFF_FEEDBACK_CANDIDATE_PATH':'trusted-fixture.py'}):
                context={'tree':ET.ElementTree(root)}
                exec(compile('observed=tree.getroot()','trusted-fixture.py','exec'),context)
                self.assertIs(context['observed'],root)
                self.assertEqual(namespace['_xml_observations'],[])
        finally:namespace['pytest_unconfigure'](None)

    def test_event_name_and_child_limits_are_bounded_and_truncation_is_explicit(self):
        namespace=self._plugin();namespace['pytest_configure'](None)
        try:
            root=ET.Element('根'*100,{f'attribute{i}':'unused value' for i in range(20)})
            for i in range(20):ET.SubElement(root,f'child{i}')
            with patch.dict(os.environ,{'DIFF_FEEDBACK_CANDIDATE_PATH':'trusted-fixture.py'}):
                context={'tree':ET.ElementTree(root)}
                exec(compile('for i in range(20): tree.getroot()','trusted-fixture.py','exec'),context)
            events=validate_xml_observations(namespace['_xml_observations'])
            self.assertEqual(len(events),4)
            self.assertLessEqual(len(events[0]['root_tag'].encode('utf-8')),80)
            self.assertEqual(len(events[0]['root_attribute_names']),6)
            self.assertEqual(len(events[0]['child_tags']),4)
            self.assertTrue(all(events[0][key] for key in ('root_tag_truncated','attributes_truncated','children_truncated')))
        finally:namespace['pytest_unconfigure'](None)

    def test_custom_element_mapping_and_string_callbacks_are_never_invoked(self):
        counts={'element':0,'mapping':0,'string':0}
        class CustomElement(ET.Element):
            def __getattribute__(self,name):
                if name=='tag':counts['element']+=1
                return super().__getattribute__(name)
        class CustomMapping(dict):
            def __iter__(self):
                counts['mapping']+=1
                return super().__iter__()
        class CustomString(str):
            def encode(self,*args,**kwargs):
                counts['string']+=1
                return super().encode(*args,**kwargs)
        custom_root=CustomElement('root')
        mapped=ET.Element('root');mapped.attrib=CustomMapping(hostname='value')
        named=ET.Element('root');named.tag=CustomString('custom')
        namespace=self._plugin();namespace['pytest_configure'](None)
        try:
            with patch.dict(os.environ,{'DIFF_FEEDBACK_CANDIDATE_PATH':'trusted-fixture.py'}):
                for root in (custom_root,mapped,named):
                    context={'tree':ET.ElementTree(root)}
                    exec(compile('result=tree.getroot()','trusted-fixture.py','exec'),context)
                    self.assertIs(context['result'],root)
            self.assertEqual(counts,{'element':0,'mapping':0,'string':0})
            self.assertEqual(namespace['_xml_observations'],[])
        finally:namespace['pytest_unconfigure'](None)

    def test_large_plain_names_produce_only_bounded_prefixes(self):
        namespace=self._plugin();namespace['pytest_configure'](None)
        try:
            with patch.dict(os.environ,{'DIFF_FEEDBACK_CANDIDATE_PATH':'trusted-fixture.py'}):
                context={'tree':ET.ElementTree(ET.Element('x'*1000000))}
                exec(compile('result=tree.getroot()','trusted-fixture.py','exec'),context)
            observation=namespace['_xml_observations'][0]
            self.assertEqual(observation['root_tag'],'x'*80)
            self.assertTrue(observation['root_tag_truncated'])
        finally:namespace['pytest_unconfigure'](None)

    def test_observation_carrier_round_trip_and_original_output_bound(self):
        output=append_xml_observations('original'*2000,[EVENT])
        clean,events=split_xml_observations(output)
        self.assertLessEqual(len(clean.encode('utf-8')),4002)
        self.assertEqual(events,[EVENT])
        self.assertLessEqual(len(output.encode('utf-8')),12000)
        self.assertEqual(split_xml_observations('no capture'),('no capture',[]))
        # Only the final host-appended marker is authoritative within the carrier.
        output=append_xml_observations('printed'+XML_MARKER+'untrusted candidate text',[EVENT])
        self.assertEqual(split_xml_observations(output)[1],[EVENT])

    def test_malformed_and_oversized_metadata_fail_closed(self):
        for change in ({'source_line':True},{'root_tag':3},{'root_tag':'x'*81},
                       {'attributes_truncated':1},{'child_tags':['x']*5},{'extra':'bad'}):
            value=deepcopy(EVENT);value.update(change)
            with self.assertRaises(ValueError):validate_xml_observations([value])
        with self.assertRaises(ValueError):validate_xml_observations([EVENT]*5)
        with self.assertRaises(ValueError):split_xml_observations(XML_MARKER+'invalid JSON')

    def test_bootstrap_derivation_and_trusted_plugin_compile(self):
        original=_BOOTSTRAP
        derived=make_xml_bootstrap(original)
        compile(derived,'trusted-xml-bootstrap','exec')
        compile(_REPAIR_PLUGIN+XML_PLUGIN_EXTENSION,'trusted-plugin','exec')
        self.assertEqual(_BOOTSTRAP,original)
        self.assertNotIn('xml-observations.json',original)
        self.assertIn('xml-observations.json',derived)
        self.assertLess(len(derived),20000)
        with self.assertRaises(ValueError):make_xml_bootstrap('unexpected trusted bootstrap')

    @patch('differential_feedback.container_executor.run_fixed_python_container')
    def test_transport_metadata_is_validated_and_legacy_payload_is_unchanged(self,run):
        message={'kind':'result','exit_code':0,'junit_xml':PASS_XML,'output_tail':'original output',
                 'nested_pytest_runs':[],'pytest_error_phases':[],'xml_observations':[EVENT]}
        run.return_value=transport(message)
        observed=run_member_in_container(ContainerPlan(fixtures.IMAGE),fixtures.SOURCE.format(0),'a'*40,'target',evidence_profile='v13')
        self.assertIs(observed.outcome,Outcome.PASSED)
        self.assertEqual(split_xml_observations(observed.runner_output_tail)[1],[EVENT])
        payload=json.loads(run.call_args.args[2]);self.assertIn('_xml_observed_getroot',payload['trace_plugin'])
        del message['xml_observations'];run.return_value=transport(message)
        bad=run_member_in_container(ContainerPlan(fixtures.IMAGE),fixtures.SOURCE.format(0),'a'*40,'target',evidence_profile='v13')
        self.assertIs(bad.outcome,Outcome.ERROR)
        legacy=run_member_in_container(ContainerPlan(fixtures.IMAGE),fixtures.SOURCE.format(0),'a'*40,'target',evidence_profile='v5')
        self.assertIs(legacy.outcome,Outcome.PASSED)
        self.assertEqual(run.call_args.args[1],_BOOTSTRAP)
        self.assertNotIn('_xml_observed_getroot',json.loads(run.call_args.args[2])['trace_plugin'])

    def test_metadata_is_separate_from_failure_quotes_and_mechanical_diagnosis(self):
        target=TestExecution('target',Outcome.FAILED,1,stderr='boundary mismatch',
            runner_output_tail=append_xml_observations('actual output',[EVENT]))
        evidence=build_alignment_evidence(fixtures.ISSUE,fixtures.PAIR['target_test'],target,review_profile='v13')
        self.assertEqual(evidence['buggy_execution']['xml_observations'],[EVENT])
        self.assertNotIn('testsuites',evidence['buggy_execution']['failure_text'])
        request,_=prepare_alignment_request(fixtures.ISSUE,evidence,fixtures.CONFIG,review_profile='v13')
        self.assertEqual(request['instructions'],ALIGNMENT_INSTRUCTIONS_V13)
        self.assertNotIn('control_test',request['input'])
        self.assertEqual(_mechanical_execution(target,'v13').runner_output_tail,'actual output')
        review={'verdict':'aligned','issue_quote':fixtures.ISSUE.problem_statement,'test_quote':'assert value == 1',
                'failure_quote':'testsuites','reasoning':'A scripted evidence-bound test.', 'repair_guidance':'Preserve the intended operation.'}
        self.assertIn('failure_quote_not_bound_to_evidence',validate_alignment_verdict(review,evidence))
        evidence['buggy_execution']['xml_observations'][0]['source_line']=9999
        with self.assertRaises(ValueError):prepare_alignment_request(fixtures.ISSUE,evidence,fixtures.CONFIG,review_profile='v13')

    def test_review_recovery_inherits_same_execution_evidence(self):
        for arm in ('baseline','differential'):
            run,record,calls,executed=v7.run_case(arm,profile='v13',reviewer_override=scripted_reviews(['quote','valid']))
            self.assertEqual(run.usage.calls,3);self.assertEqual(executed,[1])
            accepted_run_to_issue_result(record)
            from hashlib import sha256
            materials=build_calibration_materials([(sha256(_json_bytes(record)).hexdigest(),record)],'a'*64)
            self.assertEqual(materials['index']['generation_calls_without_review'],0)
            self.assertIn(b'xml_observations',next(iter(materials['packets'].values())))

    def test_nonempty_metadata_is_bound_to_review_repair_and_blinded_packets(self):
        candidate=dict(fixtures.PAIR)
        for member in ('target_test','control_test'):
            candidate[member]=candidate[member].replace('    value =','    root = tree.getroot()\n    value =')
        def execute(_,number):
            from differential_feedback.models import PairObservation
            target=TestExecution('target',Outcome.FAILED,1,stderr='boundary mismatch',
                runner_output_tail=append_xml_observations('actual target',[EVENT]))
            control=TestExecution('control',Outcome.PASSED,0,
                runner_output_tail=append_xml_observations('actual control',[dict(EVENT,root_tag='testsuite',root_attribute_names=['control_only'])]))
            return PairObservation(fixtures.ISSUE.instance_id,number,target,control)
        _,record,calls,_=v7.run_case(profile='v13',candidates=[candidate],execute_override=execute,
            reviewer_override=scripted_reviews(['quote','valid']))
        accepted_run_to_issue_result(record)
        for call in calls[1:]:
            self.assertIn('testsuites',call['input']);self.assertNotIn('control_only',call['input'])
        changed=deepcopy(record)
        changed['attempts'][0]['observation']['target']['runner_output_tail']=append_xml_observations('actual target',[])
        with self.assertRaises(ValueError):accepted_run_to_issue_result(changed)
        from differential_feedback.review_packets import build_review_packets
        packets=build_review_packets(record,fixtures.ISSUE,'a'*64)
        self.assertIn('testsuites',packets['target']);self.assertNotIn('control_only',packets['target'])
        self.assertIn('control_only',packets['control'])

    @patch('differential_feedback.container_executor.run_fixed_python_container')
    def test_fixed_observation_mode_is_explicit_and_source_guard_is_always_enabled(self,run):
        from hashlib import sha256
        patch_text='diff --git a/src/_pytest/example.py b/src/_pytest/example.py\n'
        run.return_value=transport({'kind':'result','exit_code':0,'junit_xml':PASS_XML,'output_tail':'output',
            'nested_pytest_runs':[],'pytest_error_phases':[],'xml_observations':[EVENT]})
        observed=run_fixed_target_in_container(ContainerPlan(fixtures.IMAGE),fixtures.SOURCE.format(0),'a'*40,
            patch_text,sha256(patch_text.encode()).hexdigest(),evidence_profile='v13')
        self.assertIs(observed.outcome,Outcome.PASSED)
        self.assertEqual(split_xml_observations(observed.runner_output_tail)[1],[EVENT])
        legacy=run_fixed_target_in_container(ContainerPlan(fixtures.IMAGE),fixtures.SOURCE.format(0),'a'*40,
            patch_text,sha256(patch_text.encode()).hexdigest())
        self.assertEqual(legacy.runner_output_tail,'')
        from differential_feedback.fixed_source_guard import make_fixed_guard_bootstrap
        self.assertEqual(run.call_args.args[1],make_fixed_guard_bootstrap(_BOOTSTRAP))
        self.assertNotIn('trace_plugin',json.loads(run.call_args.args[2]))

    def test_cli_and_archives_bind_observer(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self,profile='v13')
        fixtures.V5RepairTests.test_v5_input_archive_binds_prompts_implementation_and_profile(self,profile='v13')
        from differential_feedback.study_inputs import build_v4_input_bundle
        bundle=build_v4_input_bundle(fixtures.ROOT,{'study_id':'v13_mock','validation_profile':'v13','instance_ids':['pytest-dev__pytest-7432']})
        self.assertIn('src/differential_feedback/xml_runtime.py',bundle['implementation_sha256'])

    def test_full_study_collection_and_finalization(self):
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self,profile='v13',repair_first_review=True)

    @patch('differential_feedback.container_executor.run_fixed_python_container')
    def test_oversized_encoded_candidate_records_an_error_without_docker(self,run):
        source='#'+'\x01'*19999
        result=run_member_in_container(ContainerPlan(fixtures.IMAGE),source,'a'*40,'target',evidence_profile='v13')
        self.assertIs(result.outcome,Outcome.ERROR)
        self.assertIn('payload exceeds',result.stderr)
        run.assert_not_called()

    def test_batch_and_prospective_source_gates(self):
        import test_run_study as batch
        import test_github_source_cohort as sources
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self,profile='v13')
        source_test=sources.GithubSourceCohortTests();source_test.setUp()
        try:source_test.test_v5_source_gate_binds_profile_and_rejects_prior_v5_run(profile='v13')
        finally:source_test.doCleanups()

    def test_smoke_preview_sends_no_requests_and_writes_nothing(self):
        module=self._smoke_module()
        with patch.object(module,'run_member_in_container',side_effect=AssertionError('preview executes')), \
                patch.object(module,'publish',side_effect=AssertionError('preview writes')):
            preview=module.smoke()
        self.assertEqual(preview['new_container_executions'],0)
        self.assertEqual(preview['api_requests_sent'],0)

    def test_smoke_cache_replays_records_and_refuses_changed_evidence(self):
        module=self._smoke_module()
        with tempfile.TemporaryDirectory(dir=fixtures.ROOT/'tests') as folder:
            root=Path(folder).resolve();(root/'runs').mkdir()
            for relative in module.IMPLEMENTATION_FILES:
                path=root/relative;path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes((fixtures.ROOT/relative).read_bytes())
            source='def test_case():\n    tree.getroot()\n'
            observed=dict(EVENT,root_tag='testsuite',root_attribute_names=['hostname'],child_tags=[])
            legacy=TestExecution('target',Outcome.PASSED,0)
            modern=TestExecution('target',Outcome.PASSED,0,
                runner_output_tail=append_xml_observations('',[observed]))
            approved=ApprovedIssue('pytest-dev__pytest-5692','pytest-dev/pytest','a'*40,fixtures.IMAGE,'pytest_standalone_v1')
            with patch.object(module,'ROOT',root),patch.object(module,'CASES',(('fixture',source,'passed','testsuite',['hostname']),)), \
                    patch.object(module,'load_approved_issue',return_value=approved), \
                    patch.object(module,'run_member_in_container',side_effect=[legacy,modern]) as run:
                first=module.smoke(execute=True)
                self.assertTrue(first['checks_passed']);self.assertEqual(first['new_container_executions'],2)
                run.reset_mock();run.side_effect=AssertionError('cached smoke reexecutes')
                second=module.smoke(execute=True)
                self.assertTrue(second['checks_passed']);self.assertEqual(second['new_container_executions'],0)
                run.assert_not_called()
                path=Path(first['output_directory'])/'fixture-v13.json'
                record=json.loads(path.read_text());record['execution']['stderr']='changed'
                path.write_bytes(module.encoded(record))
                with self.assertRaisesRegex(ValueError,'output differs'):module.smoke(execute=True)
                self.assertFalse((Path(first['output_directory'])/'smoke.lock').exists())
