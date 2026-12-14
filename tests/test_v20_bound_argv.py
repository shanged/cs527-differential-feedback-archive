from copy import deepcopy
import json
import unittest

from differential_feedback.candidate import parse_candidate_object
from differential_feedback.quality_policy import validate_pair_v11, validate_pair_v20
from differential_feedback.argv_bindings import normalize_bound_argv
from differential_feedback.run_records import accepted_run_to_issue_result
import test_v5_repair as fixtures
import test_v7_review as v7


SOURCE = '''import subprocess
import sys

def test_cli(tmp_path):
    path = tmp_path / 'test_inner.py'
    path.write_text('def test_inner():\\n    assert True\\n')
    args = [sys.executable, '-m', 'pytest', str(path)]
    result = subprocess.run(args, capture_output=True, text=True)
    assert result.returncode == 0
    assert 'marker' in result.stdout
'''


def pair(target=SOURCE, control=None):
    return parse_candidate_object({'target_test': target,
        'control_test': control or target.replace("'pytest', str(path)", "'pytest', '-o', 'junit_family=xunit1', str(path)"),
        'intended_delta': 'Change only the supported option group.',
        'expected_buggy_behavior': {'target': 'fails', 'control': 'passes'}})


class V20BoundArgvTests(unittest.TestCase):
    def test_single_use_binding_accepts_one_option_group_and_config_value(self):
        candidate = pair()
        self.assertFalse(validate_pair_v11(candidate).valid)
        self.assertTrue(validate_pair_v20(candidate).valid)
        target = candidate.control_test
        self.assertTrue(validate_pair_v20(pair(target, target.replace('xunit1', 'xunit2'))).valid)
        self.assertTrue(validate_pair_v20(pair(target, candidate.target_test)).valid)

    def test_alias_mutation_rebinding_delayed_and_reflective_uses_are_not_normalized(self):
        for extra in ('    alias = args\n', "    args.append('-q')\n", "    args += ['-q']\n",
                      '    args = list(args)\n', '    unrelated = 1\n',
                      "    locals()['args'].append('-q')\n"):
            left = SOURCE.replace('    result =', extra+'    result =')
            self.assertFalse(validate_pair_v20(pair(left)).valid, extra)
        left = SOURCE+'    args.append("-q")\n'
        self.assertFalse(validate_pair_v20(pair(left)).valid)

    def test_shadowed_modules_operations_multiple_edits_and_oracle_changes_reject(self):
        for source in (SOURCE.replace('import subprocess', 'import fake as subprocess'),
                       SOURCE.replace('def test_cli', 'subprocess.run = fake\n\ndef test_cli'),
                       SOURCE.replace('import sys', 'import sys\nfrom fake import subprocess')):
            self.assertFalse(validate_pair_v20(pair(source)).valid)
        original = pair()
        for control in (original.control_test.replace('== 0', '== 1'),
                        original.control_test.replace("'marker'", "'weaker'"),
                        original.control_test.replace('subprocess.run', 'subprocess.check_output'),
                        original.control_test.replace("'-m', 'pytest'", "'-m', 'pytest', '-q'"),
                        original.control_test.replace('args =', 'other =').replace('run(args', 'run(other')):
            self.assertFalse(validate_pair_v20(pair(control=control)).valid)

    def test_normalization_preserves_raw_trees_and_every_remaining_argument(self):
        import ast
        original = pair(); left=ast.parse(original.target_test);right=ast.parse(original.control_test)
        before = ast.dump(left),ast.dump(right)
        a,b=normalize_bound_argv(left,right)
        self.assertEqual(before,(ast.dump(left),ast.dump(right)))
        self.assertIn('junit_family=xunit1',ast.dump(b))
        self.assertIn('capture_output',ast.dump(a))
        self.assertIn("value='marker'",ast.dump(a))

    def test_all_three_archived_junit_bound_argv_rejections_are_now_executable_candidates(self):
        manifest=json.loads((fixtures.ROOT/'config/studies/v19_target_checkpoint.json').read_text())
        row=next(r for r in manifest['issues'] if r['instance_id'].endswith('5692'))
        run=json.loads((fixtures.ROOT/row['differential']['run_artifact']).read_text())
        self.assertEqual(len(run['attempts']),3)
        for event in run['attempts']:
            candidate=parse_candidate_object(event['analysis']['candidate'])
            self.assertFalse(validate_pair_v11(candidate).valid)
            self.assertTrue(validate_pair_v20(candidate).valid)

    def test_live_loop_and_artifact_replay_use_new_policy(self):
        raw={'target_test':SOURCE,'control_edit':{'before':"'pytest', str(path)",
            'after':"'pytest', '-o', 'junit_family=xunit1', str(path)"},
            'intended_delta':'One supported configuration group.',
            'expected_buggy_behavior':{'target':'fails','control':'passes'}}
        # Scripted review quotes come from this actual target, not fixture text.
        def reviewer(payload):
            response=v7.review_response(payload)
            return response
        _,record,_,executed=v7.run_case(profile='v20',candidates=[raw],reviewer_override=reviewer)
        self.assertEqual(executed,[1])
        accepted_run_to_issue_result(record)

    def test_cli_archive_collection_and_batch(self):
        for profile in ('v20','v21'):
            fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self,profile=profile)
            v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self,profile=profile,repair_first_review=True)
            import test_run_study as batch
            batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self,profile=profile)


if __name__=='__main__':unittest.main()
