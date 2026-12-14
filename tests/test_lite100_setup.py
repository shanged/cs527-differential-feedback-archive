"""Bounded expansion must remain model-blind and cannot silently raise spend."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import shutil
import sys
import tempfile
import tarfile
import unittest
from unittest.mock import patch

from differential_feedback.benchmark_adapters import SPECS,bootstrap,reference_script,supported_patch,RUNTIME_COPY,config
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import prepare_final_lite100 as prep
import run_final_lite100 as final


class Lite100Tests(unittest.TestCase):
    def test_both_arms_share_repository_api_guidance_and_revision_does_not_force_subprocess(self):
        prompts=final.prompts();prefix=prompts['target_generation'].split('\n\n',1)[0]
        self.assertIn('Python 3.7-compatible',prefix)
        self.assertIn('Use direct library APIs',prefix)
        self.assertTrue(all(value.startswith(prefix+'\n\n') for value in prompts.values()))
        self.assertNotIn('not outer locals. Write it to a temporary file',prompts['pair_revision'])
        self.assertIn('If a child pytest process is needed',prompts['pair_revision'])
        self.assertIn('BOTH tests may change',prompts['pair_revision'])

    def test_repository_reporting_includes_failures_and_rejects_missing_or_duplicate_arms(self):
        bundle={'issues':[{'public_issue':{'instance_id':'a','repo':'one'}},{'public_issue':{'instance_id':'b','repo':'two'}}]}
        rows=[{'instance_id':ident,'arm':arm,'success':ident=='a' and arm=='differential'}
            for ident in ('a','b') for arm in ('baseline','differential')]
        groups=final.repository_comparison(bundle,rows)
        self.assertEqual(groups['one']['paired_comparison']['paired_only'],1)
        self.assertEqual(groups['two']['issues'],1);self.assertEqual(groups['two']['paired_comparison']['neither'],1)
        with self.assertRaisesRegex(ValueError,'incomplete'):final.repository_comparison(bundle,rows[:-1])
        with self.assertRaisesRegex(ValueError,'duplicate'):final.repository_comparison(bundle,rows+[rows[0]])

    def test_sphinx_checkout_is_commit_bound_offline_and_keeps_base_image_provenance(self):
        original={'Id':'sha256:'+'a'*64,'Os':'linux','Architecture':'amd64',
            'RepoDigests':['swebench/sweb.eval.x86_64.sphinx-doc_1776_sphinx-10451@sha256:'+'b'*64]}
        restored={**original,'Id':'sha256:'+'c'*64};built=[]
        def command(args,**kwargs):
            if args[:3]==['docker','image','inspect']:
                if args[3].startswith('cs527-final-lite:'):
                    return subprocess.CompletedProcess(args,0,json.dumps(restored),'') if built else subprocess.CompletedProcess(args,1,'','missing')
                return subprocess.CompletedProcess(args,0,json.dumps(original),'')
            self.assertEqual(args[:2],['docker','build']);self.assertIn('--network=none',args)
            built.append(args);return subprocess.CompletedProcess(args,0,'built','')
        probe=type('Probe',(),{'process':type('Process',(),{'stdout':json.dumps({'version':'8.3.3','python':[3,11]})})()})()
        with tempfile.TemporaryDirectory() as folder,patch.object(prep,'DIRECTORY',Path(folder)), \
                patch.object(prep.subprocess,'run',side_effect=command),patch.object(prep,'run_fixed_python_container',return_value=probe):
            commit='d'*40
            selected,reason=prep.image_for('sphinx-doc__sphinx-10451','sphinx-doc/sphinx',commit)
            recipe=next(Path(folder).rglob('Dockerfile')).read_text()
            self.assertIn('reset --hard '+commit,recipe)
            self.assertIn('@sha256:'+'b'*64,recipe)
        self.assertIsNone(reason);self.assertEqual(selected['base_image_id'],original['Id'])
        self.assertEqual(selected['image_id'],restored['Id']);self.assertEqual(selected['source_checkout_commit'],commit)

    def test_matplotlib_svg_aliases_are_copied_without_creating_links(self):
        namespace={'hashlib':hashlib,'re':re,'subprocess':subprocess,'Path':Path};exec(RUNTIME_COPY,namespace)
        stream=io.BytesIO();base='lib/matplotlib/mpl-data/images/'
        with tarfile.open(fileobj=stream,mode='w') as archive:
            asset=tarfile.TarInfo(base+'back.svg');asset.size=6;archive.addfile(asset,io.BytesIO(b'<svg/>'))
            alias=tarfile.TarInfo(base+'back-symbolic.svg');alias.type=tarfile.SYMTYPE;alias.linkname='back.svg';archive.addfile(alias)
        stream.seek(0)
        with tempfile.TemporaryDirectory() as folder,tarfile.open(fileobj=stream) as archive:
            namespace['extract_project_archive'](archive,Path(folder))
            copied=Path(folder)/alias.name
            self.assertEqual(copied.read_bytes(),b'<svg/>');self.assertFalse(copied.is_symlink())

    def test_archive_aliases_reject_escape_cycles_code_and_hardlinks_before_extracting(self):
        namespace={'hashlib':hashlib,'re':re,'subprocess':subprocess,'Path':Path};exec(RUNTIME_COPY,namespace)
        base='lib/matplotlib/mpl-data/images/'
        for name,target,kind in [(base+'a.svg','../../escape.svg',tarfile.SYMTYPE),
                (base+'a.svg','a.svg',tarfile.SYMTYPE),('package/code.py','other.py',tarfile.SYMTYPE),
                (base+'a.svg','b.svg',tarfile.LNKTYPE)]:
            with self.subTest(name=name,target=target,kind=kind):
                stream=io.BytesIO()
                with tarfile.open(fileobj=stream,mode='w') as archive:
                    alias=tarfile.TarInfo(name);alias.type=kind;alias.linkname=target;archive.addfile(alias)
                stream.seek(0)
                with tempfile.TemporaryDirectory() as folder,tarfile.open(fileobj=stream) as archive:
                    with self.assertRaises(ValueError):namespace['extract_project_archive'](archive,Path(folder))
                    self.assertEqual(list(Path(folder).iterdir()),[])

    def test_old_python_is_skipped_before_framework_build_or_execution(self):
        image={'Id':'sha256:'+'a'*64,'Os':'linux','Architecture':'amd64','RepoDigests':[]}
        inspected=subprocess.CompletedProcess([],0,json.dumps(image),'')
        probe=type('Probe',(),{'process':type('Process',(),{'stdout':json.dumps({'version':'6.2.4','python':[3,6]})})()})()
        with patch.object(prep.subprocess,'run',return_value=inspected) as command, \
                patch.object(prep,'run_fixed_python_container',return_value=probe):
            selected,reason=prep.image_for('scikit-learn__scikit-learn-15535','scikit-learn/scikit-learn')
        self.assertIsNone(selected)
        self.assertIn('older_than_adapter_minimum',reason)
        self.assertEqual(command.call_count,1)

    def test_registered_adapters_compile_and_keep_import_binding(self):
        for repo in SPECS:
            with self.subTest(repo=repo):
                code=bootstrap(repo);reference=reference_script(repo)
                compile(code,'<adapter>','exec');compile(reference,'<reference>','exec')
                self.assertIn('fixed_import_mismatch',code)
                self.assertIn('Path(actual).resolve() != Path(expected).resolve()',code)
                self.assertIn('no:cacheprovider',reference)
        with self.assertRaises(ValueError):config('unregistered/repository')

    def test_cpp_test_and_outside_package_changes_are_not_admitted(self):
        def patch_text(path):return 'diff --git a/'+path+' b/'+path+'\n'
        self.assertTrue(supported_patch('scikit-learn/scikit-learn',patch_text('sklearn/linear_model/ridge.py')))
        for path in ['sklearn/something.cpp','sklearn/tests/test_x.py','other/code.py','sklearn/../../code.py']:
            self.assertFalse(supported_patch('scikit-learn/scikit-learn',patch_text(path)))
        self.assertFalse(supported_patch('pydata/xarray',patch_text('xarray/core/a.py')+'new file mode 100644\n'))

    def test_runtime_artifacts_are_exact_copies_and_oversized_files_fail_closed(self):
        namespace={'hashlib':hashlib,'re':re,'subprocess':subprocess,'Path':Path}
        exec(RUNTIME_COPY,namespace)
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=root/'base';destination=root/'fixed'
            (source/'sklearn').mkdir(parents=True);destination.mkdir()
            artifact=source/'sklearn/native.cpython.so';artifact.write_bytes(b'fixed immutable base artifact')
            # Windows may disallow creating symlinks without administrator
            # privileges. Exercise target selection with a copy stand-in;
            # Docker setup checks exercise real immutable-image links.
            with patch.object(Path,'symlink_to',autospec=True,side_effect=lambda target,original:shutil.copyfile(original,target)) as link:
                namespace['copy_runtime'](source,destination,['sklearn'],True)
                link.assert_called_once_with(destination/'sklearn'/artifact.name,artifact)
            self.assertEqual((destination/'sklearn'/artifact.name).read_bytes(),artifact.read_bytes())
            huge=source/'sklearn/huge.so'
            with huge.open('wb') as stream:stream.truncate(32000001)
            with self.assertRaisesRegex(ValueError,'native_artifact_bounds'):
                namespace['copy_runtime'](source,destination,['sklearn'],True)
            self.assertFalse((destination/'sklearn/huge.so').exists())

    def test_seeded_prefix_cannot_skip_a_pending_candidate(self):
        candidates=[{'instance_id':'a'},{'instance_id':'b'}]
        self.assertEqual(prep.prefix(candidates,{'b':{'status':'eligible'}}),([],[]))
        self.assertEqual(prep.prefix(candidates,{'a':{'status':'ineligible'},'b':{'status':'eligible'}}),(['b'],['a']))

    def test_pytest_reference_keeps_only_its_bounded_generated_version_artifact(self):
        namespace={'hashlib':hashlib,'re':re,'subprocess':subprocess,'Path':Path};exec(RUNTIME_COPY,namespace)
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/'base';destination=Path(folder)/'copy'
            version=source/'src/_pytest/_version.py';version.parent.mkdir(parents=True);version.write_text('version="4.6"\n')
            namespace['copy_runtime'](source,destination,['src'],False,True)
            self.assertEqual((destination/'src/_pytest/_version.py').read_bytes(),version.read_bytes())
            (destination/'src/_pytest/_version.py').write_text('tracked archive content')
            namespace['copy_runtime'](source,destination,['src'],False,True)
            self.assertEqual((destination/'src/_pytest/_version.py').read_text(),'tracked archive content')

    def test_existing_budget_does_not_authorize_ten_dollars(self):
        with tempfile.TemporaryDirectory() as folder:
            directory=Path(folder);(directory/'ready.json').write_text('{}')
            with patch.object(final,'DIRECTORY',directory),patch.object(final,'load_bundle',return_value={}), \
                    patch.object(final,'generate') as generate,patch.object(final,'_private_key') as key, \
                    patch.object(sys,'argv',['run_final_lite100.py','generate','--provider-limit-confirmed']), \
                    contextlib.redirect_stderr(io.StringIO()) as error:
                with self.assertRaises(SystemExit) as stopped:final.main()
                self.assertEqual(stopped.exception.code,2)
                self.assertIn('$10 worst-case',error.getvalue())
                generate.assert_not_called();key.assert_not_called()
        self.assertEqual(final.LIMITS.max_calls,4)
        self.assertEqual(final.LIMITS.max_cost_usd,.05)
        self.assertEqual(100*2*final.LIMITS.max_cost_usd,10)


if __name__=='__main__':unittest.main()
