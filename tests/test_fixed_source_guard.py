from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json
import tempfile
import unittest

from differential_feedback.fixed_source_guard import FIXED_SOURCE_PLUGIN, make_fixed_guard_bootstrap
from differential_feedback.container_executor import _BOOTSTRAP, run_fixed_target_in_container
from differential_feedback.xml_runtime import make_xml_bootstrap
from differential_feedback.models import Outcome
import test_container_executor as fixtures


def plugin(marker):
    fake_pytest = SimpleNamespace(hookimpl=lambda **kwargs: lambda function: function)
    namespace = {'__name__': 'fixed_guard_unit_test'}
    with patch.dict('sys.modules', {'pytest': fake_pytest}):
        exec(FIXED_SOURCE_PLUGIN, namespace)
    namespace['_required'] = '/tmp/fixed/src:/tmp/fixed'
    namespace['_marker'] = str(marker)
    return namespace


class FixedSourceGuardTests(unittest.TestCase):
    def test_bootstrap_both_modes_compile_and_legacy_bytes_are_preserved(self):
        for base in (_BOOTSTRAP, make_xml_bootstrap(_BOOTSTRAP)):
            guarded = make_fixed_guard_bootstrap(base)
            compile(guarded, '<guarded-fixed>', 'exec')
            self.assertIn('fixed_nested_source_unbound', guarded)
            self.assertIn('fixed_source_guard_missing', guarded)
            self.assertNotIn('fixed_guard_plugin', base)
        with self.assertRaises(ValueError): make_fixed_guard_bootstrap('unrecognized bootstrap')

    def test_inherited_copied_and_extended_import_environment_is_preserved(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            ns = plugin(Path(folder)/'marker')
            expected = ns['_required']
            with patch.dict('os.environ', {'PYTHONPATH': expected}):
                ns['_check']((['python', '-m', 'pytest'],), {})
                ns['_check']((['python', '-c', 'import pytest'],), {'env': dict(ns['os'].environ)})
                ns['_check']((['python3.10', '-m', 'pytest'],), {'env': {'PYTHONPATH': expected+ns['os'].pathsep+'/extra'}})
            self.assertFalse((Path(folder)/'marker').exists())

    def test_stripped_overridden_and_shadowing_environments_are_rejected(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            marker = Path(folder)/'marker'; ns = plugin(marker)
            for env in ({'LOGNAME': 'domain/user'}, {}, {'PYTHONPATH': '/testbed/src'},
                        {'PYTHONPATH': '/shadow:'+ns['_required']},
                        {'PYTHONPATH': ns['_required']+'-other'}):
                with self.subTest(env=env), self.assertRaisesRegex(RuntimeError, 'fixed_source_binding_missing'):
                    ns['_check']((['python', '-m', 'pytest'],), {'env': env})
                self.assertEqual(marker.read_text(), 'unbound')

    def test_prepend_of_already_patched_roots_retains_binding(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            marker=Path(folder)/'marker';ns=plugin(marker);sep=ns['os'].pathsep
            ns['_required']=sep.join(('/tmp/guard','/tmp/fixed/src','/tmp/fixed'))
            for prefix in ('/tmp/fixed/src','/tmp/fixed',sep.join(('/tmp/fixed/src','/tmp/fixed'))):
                with self.subTest(prefix=prefix):
                    ns['_check']((['python','-m','pytest'],),{'env':{'PYTHONPATH':prefix+sep+ns['_required']},'cwd':'/tmp/child'})
            self.assertFalse(marker.exists())

    def test_prepend_allowance_rejects_shadow_empty_relative_and_missing_guard(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            marker=Path(folder)/'marker';ns=plugin(marker);sep=ns['os'].pathsep
            ns['_required']=sep.join(('/tmp/guard','/tmp/fixed/src','/tmp/fixed'))
            for path in (sep+ns['_required'],'relative'+sep+ns['_required'],
                         '/testbed/src'+sep+ns['_required'],'/tmp/fixed/src-other'+sep+ns['_required'],
                         '/tmp/fixed/src'+sep+'/tmp/shadow'+sep+ns['_required'],
                         sep.join(('/tmp/fixed/src','/tmp/fixed')), '/tmp/fixed/src'+sep+ns['_required']+'-other'):
                with self.subTest(path=path),self.assertRaisesRegex(RuntimeError,'fixed_source_binding_missing'):
                    ns['_check']((['python','-m','pytest'],),{'env':{'PYTHONPATH':path},'cwd':'/tmp/child'})

    def test_isolated_interpreters_shell_and_positional_env_are_checked(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            ns = plugin(Path(folder)/'marker'); env = {'PYTHONPATH': ns['_required']}
            for argv in (['python', '-I', '-m', 'pytest'], ['python', '-E', '-c', 'import pytest'],
                         ['python', '-IE', '-m', 'pytest'],
                         ['python', '-W', 'ignore', '-I', '-m', 'pytest']):
                with self.assertRaises(RuntimeError): ns['_check']((argv,), {'env': env})
            with self.assertRaises(RuntimeError):
                ns['_check']((['python', '-m', 'pytest'],), {'env': env, 'cwd': '/testbed/src'})
            with self.assertRaises(RuntimeError):
                ns['_check']((['pytest', 'test.py'],), {'shell': True, 'env': env})
            with self.assertRaises(RuntimeError):
                ns['_check']((['python', '-m', 'pytest'], -1, None, None, None, None, None, True, False, None, {}), {})
            ns['_check']((['git', 'rev-parse', 'HEAD'],), {'env': {}})

    def test_violation_blocks_spawn_and_marker_survives_caught_exception(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            marker = Path(folder)/'marker'; ns = plugin(marker); calls = []
            class FakePopen:
                def __init__(self, *args, **kwargs): calls.append((args, kwargs))
            ns['subprocess'] = SimpleNamespace(Popen=FakePopen)
            ns['pytest_configure'](None)
            wrapped = ns['subprocess'].Popen
            with self.assertRaises(RuntimeError): wrapped(['python', '-m', 'pytest'], env={})
            self.assertFalse(calls)
            self.assertEqual(marker.read_text(), 'unbound')
            ns['pytest_unconfigure'](None)
            self.assertIs(ns['subprocess'].Popen, FakePopen)

    @patch('differential_feedback.container_executor.run_fixed_python_container')
    def test_unbound_fixed_execution_is_infrastructure_not_a_fixed_failure(self, transport):
        from hashlib import sha256
        patch_text = 'diff --git a/a.py b/a.py\n'
        for reason in ('fixed_nested_source_unbound', 'fixed_source_guard_missing'):
            transport.return_value = fixtures.transport({'kind': 'infrastructure', 'reason': reason})
            result = run_fixed_target_in_container(fixtures.ContainerPlan(fixtures.IMAGE_ID),
                'def test_one():\n    assert True\n', fixtures.COMMIT, patch_text,
                sha256(patch_text.encode()).hexdigest())
            self.assertIs(result.outcome, Outcome.ERROR)
            self.assertIn(reason, result.stderr)
            sent = json.loads(transport.call_args.args[2])
            self.assertIn('fixed_guard_plugin', sent)


if __name__ == '__main__': unittest.main()
