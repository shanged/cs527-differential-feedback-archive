import json
import unittest
from copy import deepcopy
import io
import contextlib
from types import SimpleNamespace
from unittest.mock import patch

import test_v5_repair as fixtures
import test_v7_review as v7
from differential_feedback.candidate import TargetCandidate, validate_target_candidate
from differential_feedback.models import Outcome, TestExecution
from differential_feedback.runtime_diagnosis import candidate_error_diagnosis
from differential_feedback.alignment_review import prepare_alignment_request
from differential_feedback.sympy_reference import REFERENCE_BOOTSTRAP


class RepairContractTests(unittest.TestCase):
    def test_reference_ownership_configuration_failure_stays_closed(self):
        calls = []
        def fail(argv, **kwargs):
            calls.append(argv)
            return SimpleNamespace(returncode=1)
        output = io.StringIO()
        with patch('sys.stdin', SimpleNamespace(buffer=io.BytesIO(b'{"fixed":false}'))), \
                patch('subprocess.run', side_effect=fail), contextlib.redirect_stdout(output):
            exec(compile(REFERENCE_BOOTSTRAP, '<reference-check>', 'exec'), {})
        record = json.loads(output.getvalue())
        self.assertFalse(record['ready'])
        self.assertIn('ownership configuration failed', record['detail'])
        self.assertEqual(calls, [['git', 'config', '--global', '--add', 'safe.directory', '/testbed']])

    def test_review_schema_only_accepts_current_catalog_ids(self):
        for arm in ('baseline', 'differential'):
            _, _, calls, _ = v7.run_case(arm, profile='v37')
            review = next(c for c in calls if c['text']['format']['name'] == 'issue_alignment_review')
            schema = review['text']['format']['schema']
            catalog = json.loads(review['input'])['untrusted_revision_context']['review_quote_catalog']
            for field, choices in catalog.items():
                self.assertEqual(set(schema['properties'][field]['enum']), set(choices))
                self.assertIn('none', schema['properties'][field]['enum'])
                self.assertNotIn('invented999', schema['properties'][field]['enum'])
            self.assertEqual(schema['properties']['verdict']['enum'], ['aligned', 'misaligned', 'unclear'])

    def test_collection_import_feedback_uses_observed_names(self):
        for text, expected in [("ModuleNotFoundError: No module named 'sympy.core.atom'", 'sympy.core.atom'),
                               ("ImportError: cannot import name 'Atom' from 'sympy.core.atom'", 'sympy.core.atom.Atom')]:
            execution = TestExecution('target', Outcome.ERROR, 2, stderr=text, error_phase='collection')
            finding = candidate_error_diagnosis(execution)
            self.assertIn(expected, finding['next_action'])
            self.assertIn('do not skip', finding['next_action'])
        self.assertIsNone(candidate_error_diagnosis(TestExecution(
            'target', Outcome.ERROR, -1, stderr="ModuleNotFoundError: No module named 'numpy'")))

    def test_fixture_and_module_marks_are_rejected_but_inner_program_is_allowed(self):
        fixtures_source = ('import pytest\n@pytest.fixture(params=[1,2])\n'
                           'def value(request):\n    return request.param\n'
                           'def test_case(value):\n    assert value\n')
        marks_source = ('import pytest\npytestmark=pytest.mark.parametrize("value",[1,2])\n'
                        'def test_case(value):\n    assert value\n')
        for source in (fixtures_source, marks_source):
            checked = validate_target_candidate(TargetCandidate(source, 'fails'))
            self.assertIn('target_parametrized_test', [f.code for f in checked.findings])
        source = 'def test_outer():\n    child="@pytest.mark.parametrize(1,2)"\n    assert child\n'
        self.assertTrue(validate_target_candidate(TargetCandidate(source, 'fails')).valid)


if __name__ == '__main__':
    unittest.main()
