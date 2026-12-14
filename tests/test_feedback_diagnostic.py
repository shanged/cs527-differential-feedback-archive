import json
import unittest
from differential_feedback.feedback_diagnostic import revision_feedback, primary_success, validate_analysis


class FeedbackDiagnosticTests(unittest.TestCase):
    def event(self):
        return {'analysis': {'candidate': {'target_test': 'from pathlib import Path\n\ndef test_x():\n    trigger = "example"\n    assert Path(trigger).exists()\n',
                  'expected_buggy_behavior': 'issue failure'}},
                'validation': {'target_findings': [], 'control_findings': []},
                'target_execution': {'outcome': 'failed', 'exit_code': 1, 'stderr': 'target sentinel'},
                'control_execution': {'outcome': 'passed', 'exit_code': 0, 'stdout': 'CONTROL_SECRET_SENTINEL'}}

    def test_hidden_feedback_excludes_control_execution_everywhere(self):
        event = self.event()
        hidden = revision_feedback(event, 'pair_hidden', {})
        visible = revision_feedback(event, 'pair_visible', {})
        self.assertNotIn('CONTROL_SECRET_SENTINEL', json.dumps(hidden))
        self.assertIn('CONTROL_SECRET_SENTINEL', json.dumps(visible))
        visible.pop('control_execution')
        self.assertEqual(hidden, visible)

    def test_first_pair_requests_have_identical_context(self):
        event = self.event(); event.pop('control_execution')
        self.assertEqual(revision_feedback(event, 'pair_hidden', {}), revision_feedback(event, 'pair_visible', {}))

    def test_invalid_control_does_not_block_valid_target(self):
        event = self.event(); a = event['analysis']
        a['candidate'].update(control_test=a['candidate']['target_test'], intended_delta='invalid identical pair',
                              expected_buggy_behavior={'target': 'fail', 'control': 'pass'})
        a['validation'] = {'findings': [{'code': 'identical_pair', 'severity': 'error'}]}
        result = validate_analysis(a)
        self.assertTrue(result['target_valid']); self.assertFalse(result['control_valid'])

    def test_primary_endpoint_requires_both_resolved_revisions(self):
        fail = {'outcome': 'failed', 'exit_code': 1}; passed = {'outcome': 'passed', 'exit_code': 0}
        self.assertTrue(primary_success(fail, passed))
        for bad in (None, {'outcome': 'timeout', 'exit_code': 1}, {'outcome': 'error', 'exit_code': -1}, passed):
            self.assertFalse(primary_success(bad, passed))
        self.assertFalse(primary_success(fail, None))

    def test_feedback_is_detached_and_target_arm_has_no_control_fields(self):
        event = self.event(); f = revision_feedback(event, 'target_only', {'xdist': False})
        self.assertNotIn('control_static', f); self.assertNotIn('control_execution', f)
        f['previous_candidate']['target_test'] = 'changed'
        self.assertIn('def test_x', event['analysis']['candidate']['target_test'])
