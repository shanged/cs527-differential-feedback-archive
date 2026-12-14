"""Reject ambiguous or unsafe reports at the execution-outcome boundary."""
import unittest
from unittest.mock import patch
from pathlib import Path

from differential_feedback.junit import parse_junit_bytes
from differential_feedback.models import Outcome
from differential_feedback.container_executor import run_member_in_container
from differential_feedback.container_plan import ContainerPlan
from test_container_executor import transport


class JUnitIntegrityTests(unittest.TestCase):
    def test_v13_input_lock_detects_parser_and_process_transport_drift(self):
        from differential_feedback import study_inputs
        root=Path(__file__).resolve().parents[1]
        plan={'study_id':'integrity_lock','validation_profile':'v13',
              'instance_ids':['pytest-dev__pytest-7432']}
        original=study_inputs.build_v4_input_bundle(root,plan)
        read=study_inputs._direct_bytes
        for changed in ('src/differential_feedback/junit.py',
                        'src/differential_feedback/bounded_process.py'):
            def drift(root, relative, limit):
                raw=read(root,relative,limit)
                return raw+b'\n# simulated implementation drift\n' if relative==changed else raw
            with self.subTest(changed=changed), patch.object(study_inputs,'_direct_bytes',side_effect=drift):
                updated=study_inputs.build_v4_input_bundle(root,plan)
                self.assertNotEqual(original['implementation_sha256'][changed],
                                    updated['implementation_sha256'][changed])

    def test_dtd_is_rejected_after_encoding_detection(self):
        reports = [
            '<!DOCTYPE testsuite [<!ENTITY x "small">]><testsuite tests="1"><testcase name="&x;"/></testsuite>',
            '<!DOCTYPE testsuite SYSTEM "file:///never-read"><testsuite tests="1"><testcase/></testsuite>',
            '<!DOCTYPE testsuite><testsuite tests="1"><testcase/></testsuite>',
        ]
        for encoding in ('utf-8', 'utf-16', 'utf-16-le', 'utf-16-be'):
            for report in reports:
                with self.subTest(encoding=encoding, report=report[:40]):
                    with self.assertRaisesRegex(ValueError, 'DTD'):
                        parse_junit_bytes(report.encode(encoding))

    def test_valid_unicode_reports_still_parse(self):
        for encoding in ('utf-8', 'utf-16', 'utf-16-le', 'utf-16-be'):
            with self.subTest(encoding=encoding):
                report='<testsuite tests="1"><testcase name="根"/></testsuite>'.encode(encoding)
                self.assertIs(parse_junit_bytes(report).outcome, Outcome.PASSED)

    def test_unknown_encoding_is_a_validation_error(self):
        report=b'<?xml version="1.0" encoding="unknown-junit-encoding"?><testsuite tests="1"><testcase/></testsuite>'
        with self.assertRaisesRegex(ValueError, 'encoding'):
            parse_junit_bytes(report)

    def test_counter_integer_conversion_is_bounded(self):
        for report in (
            '<testsuite tests="'+('0'*10000)+'1"><testcase/></testsuite>',
            '<testsuites tests="'+('0'*10000)+'1"><testsuite tests="1"><testcase/></testsuite></testsuites>',
        ):
            with self.subTest(wrapper=report.startswith('<testsuites')), self.assertRaisesRegex(ValueError, 'length'):
                parse_junit_bytes(report.encode())

    def test_negative_suite_counters_cannot_cancel(self):
        report=b'<testsuites><testsuite tests="2" failures="-1"><testcase/></testsuite><testsuite tests="-1" failures="1"/></testsuites>'
        with self.assertRaisesRegex(ValueError, 'negative'):
            parse_junit_bytes(report)

    def test_suite_counter_mismatch_cannot_cancel(self):
        report=b'<testsuites><testsuite tests="0" failures="1"><testcase><failure/></testcase></testsuite><testsuite tests="1"/></testsuites>'
        with self.assertRaisesRegex(ValueError, 'counters'):
            parse_junit_bytes(report)

    def test_wrapper_counters_must_agree_when_present(self):
        for counters in ('tests="2"', 'failures="1"', 'errors="-1"', 'skipped="1"', 'tests="invalid"'):
            with self.subTest(counters=counters), self.assertRaises(ValueError):
                parse_junit_bytes(f'<testsuites {counters}><testsuite tests="1"><testcase/></testsuite></testsuites>'.encode())

    def test_empty_suite_and_optional_consistent_wrapper_counters_are_supported(self):
        report=b'<testsuites tests="1" failures="1"><testsuite tests="0"/><testsuite tests="1" failures="1"><testcase><failure>message</failure></testcase></testsuite></testsuites>'
        self.assertIs(parse_junit_bytes(report).outcome, Outcome.FAILED)

    def test_unrecognized_root_and_hidden_report_elements_are_rejected(self):
        reports=[
            '<other><testsuite tests="1"><testcase/></testsuite></other>',
            '<testsuites><testsuite tests="1"><testcase/><testsuite tests="1"><testcase/></testsuite></testsuite></testsuites>',
            '<testsuites><testsuite tests="1"><testcase/></testsuite><testsuites><testsuite tests="1"><testcase/></testsuite></testsuites></testsuites>',
            '<testsuite tests="1"><testcase/><system-out><testcase/></system-out></testsuite>',
            '<testsuite tests="1"><testcase><system-out><failure/></system-out></testcase></testsuite>',
        ]
        for report in reports:
            with self.subTest(report=report), self.assertRaises(ValueError):
                parse_junit_bytes(report.encode())

    def test_literal_xml_in_output_is_not_a_hidden_result(self):
        report=b'<testsuite tests="1"><testcase><system-out>&lt;failure&gt;ordinary output&lt;/failure&gt;</system-out></testcase></testsuite>'
        self.assertIs(parse_junit_bytes(report).outcome, Outcome.PASSED)

    @patch('differential_feedback.container_executor.run_fixed_python_container')
    def test_invalid_report_becomes_execution_error_instead_of_pass(self, run):
        reports=[
            '<!DOCTYPE testsuite><testsuite tests="1"><testcase/></testsuite>',
            '<testsuites><testsuite tests="2" failures="-1"><testcase/></testsuite><testsuite tests="-1" failures="1"/></testsuites>',
            '<?xml version="1.0" encoding="unknown-junit-encoding"?><testsuite tests="1"><testcase/></testsuite>',
        ]
        for report in reports:
            for profile in ('v1','v2','v5','v13'):
                with self.subTest(profile=profile,report=report[:35]):
                    run.return_value=transport({'kind':'result','exit_code':0,'junit_xml':report,
                        'pytest_error_phases':[], 'xml_observations':[]})
                    result=run_member_in_container(ContainerPlan('sha256:'+'a'*64),
                        'def test_one():\n    assert True\n','a'*40,'target',evidence_profile=profile)
                    self.assertIs(result.outcome,Outcome.ERROR)
                    self.assertEqual(result.stderr.split(':', 1)[0], 'invalid container result')


if __name__ == '__main__':
    unittest.main()
