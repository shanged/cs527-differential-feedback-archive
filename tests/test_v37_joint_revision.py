"""Main proposal loop: joint setup repair, fresh pair execution and replay."""
from copy import deepcopy
import json
import unittest

import test_v5_repair as fixtures
import test_v7_review as v7
from test_control_sites import proposal
from differential_feedback.joint_revision import canonical_proposal, construct_joint_pair
from differential_feedback.reviewed_workflow import _quality
from differential_feedback.run_records import accepted_run_to_issue_result
from differential_feedback.models import Outcome, PairObservation, TestExecution
from differential_feedback.study_inputs import build_v4_input_bundle


DIRECT = '''import math
import pytest
def test_input():
    trigger = True
    value = math.isfinite(trigger)
    assert value
'''

SOURCE = '''def test_input(tmp_path):
    (tmp_path / "__init__.py").write_text("assert False\\n")
    observed = any(tmp_path.iterdir())
    assert observed
'''


class JointRevisionTests(unittest.TestCase):
    def test_direct_pair_keeps_oracle_and_does_not_require_subprocess(self):
        p = proposal(DIRECT, 'trigger', 'False', 'bool')
        c, codes = construct_joint_pair(p)
        self.assertEqual(codes, ())
        self.assertIn('trigger = False', c['control_test'])
        self.assertTrue(_quality(c, 'differential', 'v37', p).valid)
        self.assertFalse(_quality(c, 'differential', 'v36', canonical_proposal(p)).valid)
        bad = proposal(DIRECT, 'invented', 'false', 'bool')
        c, codes = construct_joint_pair(bad)
        self.assertEqual(codes, ('joint_control_edit_unsupported',))
        self.assertFalse(_quality(c, 'differential', 'v37', bad).valid)

    def test_exact_path_alias_and_canonical_source_binding(self):
        p = proposal(SOURCE, '@path:__init__.py', 'module.py', 'path_component')
        canonical = canonical_proposal(p)
        self.assertTrue(canonical['control_edit']['binding'].startswith('@literal:'))
        c, codes = construct_joint_pair(p)
        self.assertEqual(codes, ())
        self.assertEqual(c['control_test'], SOURCE.replace('"__init__.py"', "'module.py'"))
        self.assertTrue(_quality(c, 'differential', 'v37', canonical).valid)
        for source in (SOURCE.replace('    observed', '    (tmp_path / "__init__.py").write_text("x")\n    observed'),
                       SOURCE.replace('tmp_path /', 'unknown_path /')):
            bad = proposal(source, '@path:__init__.py', 'module.py', 'path_component')
            self.assertTrue(construct_joint_pair(bad)[1])

    def test_both_failed_causes_joint_repair_and_auditable_fresh_execution(self):
        old = proposal(DIRECT, 'trigger', 'False', 'bool')
        new = proposal(DIRECT.replace('math.isfinite(trigger)', 'math.isfinite(int(trigger))'), 'trigger', 'false', 'bool')
        seen = []
        def execute(candidate, number):
            seen.append(candidate)
            target = TestExecution('target', Outcome.FAILED, 1, stderr='AssertionError: boundary mismatch', duration_seconds=.1)
            control = TestExecution('control', Outcome.FAILED if len(seen)==1 else Outcome.PASSED,
                                    1 if len(seen)==1 else 0, stderr='shared prerequisite mismatch' if len(seen)==1 else '', duration_seconds=.1)
            return PairObservation(fixtures.ISSUE.instance_id, number, target, control)
        # Reuse the mature fixture sender/reviewer; V37 is explicitly joint.
        run, record, calls, _ = v7.run_case(profile='v37', candidates=[old, new], execute_override=execute)
        self.assertEqual(run.status, 'accepted_on_buggy_revision')
        self.assertEqual(len(seen), 2)
        self.assertNotEqual(seen[0].target_test, seen[1].target_test)
        self.assertNotEqual(seen[0].control_test, seen[1].control_test)
        revision = next(json.loads(c['input'])['untrusted_revision_context'] for c in calls
                        if 'joint_revision_contract' in c['input'])
        self.assertIn('Both members may change', revision['feedback']['joint_revision_contract'])
        self.assertIn('current_control_sites', revision['feedback'])
        accepted_run_to_issue_result(record)
        tampered = deepcopy(record)
        tampered['attempts'][0]['analysis']['candidate']['target_test'] += '\n'
        with self.assertRaises(ValueError):
            accepted_run_to_issue_result(tampered)

    def test_study_freezes_new_constructor_and_schema(self):
        bundle = build_v4_input_bundle(fixtures.ROOT, {'study_id':'joint_revision_test',
            'validation_profile':'v37', 'instance_ids':['pytest-dev__pytest-7432']})
        self.assertIn('schemas/pair_joint_candidate.schema.json', bundle['request_files'])
        serialized = json.dumps(bundle)
        self.assertIn('src/differential_feedback/joint_revision.py', serialized)
        self.assertIn('src/differential_feedback/control_sites.py', serialized)

    def test_path_pair_receives_control_review_and_saved_run_audit(self):
        p = proposal(SOURCE, '@path:__init__.py', 'module.py', 'path_component')
        run, record, calls, _ = v7.run_case(profile='v37', candidates=[p])
        self.assertEqual(run.status, 'accepted_on_buggy_revision')
        reviewed = json.loads(calls[-1]['input'])['untrusted_revision_context']['alignment_evidence']
        self.assertIn('paired_contrast', reviewed)
        accepted_run_to_issue_result(record)

    def test_static_edit_failure_is_repairable_in_main_loop(self):
        bad = proposal(DIRECT, 'does_not_exist', 'false', 'bool')
        good = proposal(DIRECT, 'trigger', 'false', 'bool')
        run, record, calls, executed = v7.run_case(profile='v37', candidates=[bad, good])
        self.assertEqual(run.status, 'accepted_on_buggy_revision')
        self.assertEqual(record['attempts'][0]['state'], 'static_rejected')
        self.assertEqual(len(executed), 1)
        self.assertIn('joint_revision_contract', calls[1]['input'])
        accepted_run_to_issue_result(record)

    def test_cli_and_complete_collection(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self, profile='v37')
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(
            self, profile='v37', repair_first_review=True)


if __name__ == '__main__':
    unittest.main()
