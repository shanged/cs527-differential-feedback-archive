"""Regressions from the post-run implementation diagnostic; no model calls."""
import unittest
from unittest.mock import patch

from differential_feedback.candidate import (
    PairCandidate, TargetCandidate, _source_similarity,
    validate_candidate, validate_target_candidate,
)
from differential_feedback.joint_revision import construction_diagnostic, construct_joint_pair
from differential_feedback.container_executor import run_member_in_container
from differential_feedback.container_plan import ContainerPlan
from differential_feedback.models import Outcome
from test_container_executor import transport, IMAGE_ID, COMMIT
import test_v7_review as v7


SOURCE = '''import numpy as np
import pandas as pd
from sklearn.utils.multiclass import unique_labels


def test_nullable_dtype():
    nullable_dtype = "Int64"
    y_true = pd.Series([1, 0, 0, 1, 0, 1, 1, 0, 1], dtype=nullable_dtype)
    y_predicted = pd.Series([0, 0, 1, 1, 0, 1, 1, 1, 1], dtype="int64")
    labels = unique_labels(y_true, y_predicted)
    assert np.array_equal(labels, np.array([0, 1]))
'''


class ImplementationRepairTests(unittest.TestCase):
    def test_single_literal_edit_survives_repetitive_suffix(self):
        proposal = dict(target_test=SOURCE,
                        control_edit=dict(binding='nullable_dtype', literal_type='str', value='int64'),
                        intended_delta='Nullable dtype versus ordinary dtype, identical binary labels.',
                        expected_buggy_behavior=dict(target='raises', control='returns binary labels'))
        pair, codes = construct_joint_pair(proposal)
        self.assertEqual(codes, ())
        self.assertGreater(_source_similarity(pair['target_test'], pair['control_test']), .98)
        self.assertIsNone(construction_diagnostic(proposal))

    def test_similarity_edges_do_not_overlap_or_accept_large_rewrite(self):
        self.assertEqual(_source_similarity('aaaa', 'aaaa'), 1)
        self.assertEqual(_source_similarity('aaaa', 'a'), .4)
        self.assertEqual(_source_similarity('', ''), 1)
        self.assertEqual(_source_similarity('abc', 'xyz'), 0)
        self.assertLess(_source_similarity('prefix' + 'a'*500 + 'suffix',
                                          'prefix' + 'z'*500 + 'suffix'), .1)

    def test_outer_parametrization_is_rejected_in_both_arms(self):
        for decorator in ('pytest.mark.parametrize', 'marks.parametrize'):
            source = ('import pytest\nfrom pytest import mark as marks\n'
                      f'@{decorator}("value", [1, 2])\n'
                      'def test_case(value):\n    assert value\n')
            target = validate_target_candidate(TargetCandidate(source, 'fails'))
            pair = validate_candidate(PairCandidate(source, source.replace('[1, 2]', '[2, 3]'),
                                                   'different input', 'fails', 'passes'))
            self.assertFalse(target.valid)
            self.assertIn('target_parametrized_test', [f.code for f in target.findings])
            self.assertIn('control_parametrized_test', [f.code for f in pair.findings])

    def test_construction_diagnostic_distinguishes_bad_selector(self):
        proposal = dict(target_test=SOURCE,
                        control_edit=dict(binding='invented', literal_type='str', value='int64'),
                        intended_delta='dtype', expected_buggy_behavior=dict(target='fails', control='passes'))
        self.assertIn('selector', construction_diagnostic(proposal)['reason'])
        self.assertTrue(construct_joint_pair(proposal)[1])

    def test_failed_construction_reason_reaches_the_next_model_request(self):
        source = 'import math\n\ndef test_case():\n    trigger = True\n    assert math.isfinite(trigger)\n'
        good = dict(target_test=source,
                    control_edit=dict(binding='trigger', literal_type='bool', value='false'),
                    intended_delta='boolean input', expected_buggy_behavior=dict(target='fails', control='passes'))
        bad = {**good, 'control_edit': {**good['control_edit'], 'binding': 'invented'}}
        _, _, calls, _ = v7.run_case(profile='v37', candidates=[bad, good])
        import json
        revised = [json.loads(call['input'])['untrusted_revision_context'] for call in calls
                   if 'untrusted_revision_context' in json.loads(call['input'])]
        detail = revised[0]['feedback']['control_construction_diagnostic']
        self.assertIn('selector', detail['reason'])
        self.assertIn('current_control_sites', detail['guidance'])

    @patch('differential_feedback.container_executor.run_fixed_python_container')
    def test_multiple_cases_preserve_junit_rejection_reason(self, run):
        xml = '<testsuite tests="2"><testcase name="a"/><testcase name="b"/></testsuite>'
        run.return_value = transport(dict(kind='result', exit_code=0, junit_xml=xml))
        result = run_member_in_container(ContainerPlan(IMAGE_ID),
                                         'def test_one():\n    assert True\n', COMMIT, 'target')
        self.assertEqual(result.outcome, Outcome.ERROR)
        self.assertIn('Expected exactly one test', result.stderr)
