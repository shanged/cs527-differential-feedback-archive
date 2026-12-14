import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'scripts'))
import prepare_fresh_swt100 as batch


class FreshHundredTests(unittest.TestCase):
    def test_nearby_release_priority(self):
        self.assertLess(batch.release_distance('2.9',{'2.10'}),batch.release_distance('2.27',{'2.10'}))
        self.assertEqual(batch.release_distance('1.3',{'1.3'}),(0,0,0))
    def test_selection_excludes_previous_twenty_and_all_previous_model_cases(self):
        declaration,rows,_,twenty=batch.inputs()
        candidates={i for queue in declaration['candidate_queues'].values() for i in queue}
        self.assertFalse(candidates & set(declaration['excluded_issue_ids']))
        self.assertFalse(candidates & {i['instance_id'] for i in twenty['issues']})
        self.assertEqual(sum(declaration['repository_targets'].values()),100)
        for repo,queue in declaration['candidate_queues'].items():
            self.assertGreaterEqual(len(queue),declaration['repository_targets'][repo])
            seen_fallback=False
            for ident in queue:
                same=rows[ident]['version'] in declaration['tested_versions'][repo]
                if not same:seen_fallback=True
                if same:self.assertFalse(seen_fallback,'Tested versions must come before fallback releases')
        self.assertTrue(all(rows[i]['version'] in {'1.3','1.4'} for i in declaration['candidate_queues']['scikit-learn/scikit-learn']))

    def test_candidate_order_is_deterministic(self):
        first=batch.inputs()[0];second=batch.inputs()[0]
        self.assertEqual(first,second)

    def test_native_project_never_reuses_another_issue_build(self):
        with patch.object(batch,'command') as command:
            self.assertIsNone(batch.cached_image('scikit-learn__scikit-learn-1',{'repo':'scikit-learn/scikit-learn'},[]))
            command.assert_not_called()

    def test_pure_python_donor_requires_both_version_and_setup_commit(self):
        row=dict(repo='sympy/sympy',version='1.5',environment_setup_commit='a'*40)
        for other in [dict(row,version='1.4'),dict(row,environment_setup_commit='b'*40)]:
            with patch.object(batch,'inspect_local_image') as inspect:
                self.assertIsNone(batch.cached_image('sympy__sympy-1',row,[{'row':other,'image_id':'sha256:'+'c'*64}]))
                inspect.assert_not_called()
