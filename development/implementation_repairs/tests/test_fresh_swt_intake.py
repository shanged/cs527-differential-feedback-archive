import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts'))
import prepare_fresh_swt_pool as intake
import qualify_fresh_swt_pool as qualification
import finish_fresh_cached_sympy as cached


class FreshIntakeTests(unittest.TestCase):
    def test_cached_environments_require_equal_version_and_setup_commit(self):
        row = dict(repo='sympy/sympy', base_commit='a'*40, version='1.5', environment_setup_commit='b'*40)
        for donor in (dict(row, version='1.4'), dict(row, environment_setup_commit='c'*40)):
            with self.assertRaisesRegex(RuntimeError, 'identical version/setup commit'):
                cached.build('sympy__sympy-123', row, [(donor, 'sha256:'+'d'*64)])
    def test_twenty_issue_allocation_preserves_the_previous_mix(self):
        counts = {'sympy/sympy': 62, 'sphinx-doc/sphinx': 10, 'matplotlib/matplotlib': 9,
                  'pydata/xarray': 5, 'scikit-learn/scikit-learn': 4, 'mwaskom/seaborn': 4,
                  'pytest-dev/pytest': 3, 'pallets/flask': 2, 'psf/requests': 1}
        result = qualification.targets({'repository_targets': counts})
        self.assertEqual(sum(result.values()), 20)
        self.assertEqual(result['sympy/sympy'], 12)
        self.assertEqual(result['matplotlib/matplotlib'], 2)
        self.assertEqual(result['sphinx-doc/sphinx'], 2)
        self.assertEqual(result['pytest-dev/pytest'], 1)
        self.assertEqual(result['pallets/flask'], 0)

    def test_declared_inputs_cannot_be_silently_replaced(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'selection.json'
            intake.save_once(path, {'seed': 1, 'issues': ['a']})
            intake.save_once(path, {'seed': 1, 'issues': ['a']})
            with self.assertRaises(RuntimeError):
                intake.save_once(path, {'seed': 1, 'issues': ['b']})
            self.assertEqual(json.loads(path.read_bytes())['issues'], ['a'])


if __name__ == '__main__':
    unittest.main()
