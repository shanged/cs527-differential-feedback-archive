"""Explicit adapters for existing Python benchmark images; never compile a project.

Compiled libraries may reuse bounded, unchanged runtime artifacts from the same
immutable image. Changed source modules must import from the patched checkout.
Repositories needing a different database/native test harness are not admitted.
"""
from hashlib import sha256
import json
import re

from . import container_executor as executor
from .container_transport import run_fixed_python_container
from .fixed_source_guard import FIXED_SOURCE_PLUGIN
from .xml_runtime import XML_PLUGIN_EXTENSION
from .sympy_executor import run_sympy_member
from .sympy_reference import REFERENCE_BOOTSTRAP,reference_check

SPECS={
 'sympy/sympy':('sympy',('sympy/',),('sympy',),False),
 'psf/requests':('requests',('requests/','src/requests/'),('requests','src'),False),
 'pallets/flask':('flask',('src/flask/','flask/'),('src','flask'),False),
 'pydata/xarray':('xarray',('xarray/',),('xarray',),False),
 'mwaskom/seaborn':('seaborn',('seaborn/',),('seaborn',),False),
 'pylint-dev/pylint':('pylint',('pylint/',),('pylint',),False),
 'sphinx-doc/sphinx':('sphinx',('sphinx/',),('sphinx',),False),
 'matplotlib/matplotlib':('matplotlib',('lib/matplotlib/','lib/mpl_toolkits/'),('lib',),True),
 'scikit-learn/scikit-learn':('sklearn',('sklearn/',),('sklearn',),True),
 'pytest-dev/pytest':('pytest',('src/_pytest/','src/pytest/','src/pytest.py'),('src',),False),
}


def config(repo):
    if repo not in SPECS:raise ValueError('repository needs an unsupported adapter')
    module,prefixes,roots,native=SPECS[repo]
    return {'repo':repo,'module':module,'prefixes':list(prefixes),'roots':list(roots),'native':native}


def supported_patch(repo,patch):
    cfg=config(repo)
    if not isinstance(patch,str) or not 0<len(patch.encode())<=20000:return False
    paths=[]
    for line in patch.splitlines():
        if line.startswith(('new file mode','deleted file mode','rename from','rename to')):return False
        if not line.startswith('diff --git '):continue
        match=re.fullmatch(r'diff --git a/([A-Za-z0-9_./]+\.py) b/\1',line)
        if not match:return False
        path=match[1]
        if '..' in path.split('/') or not any(path.startswith(p) for p in cfg['prefixes']) \
                or any(p in {'test','tests','testing'} for p in path.split('/')):return False
        paths.append(path)
    return bool(paths)


# Injected only by trusted adapter code. No source supplied by a model is used
# to construct a shell command, select artifacts or choose the project roots.
RUNTIME_COPY=r'''
def extract_project_archive(bundle,destination):
    # Matplotlib tracks SVG aliases as relative symlinks. Materialize only
    # these bounded, same-directory assets; never create a filesystem link.
    members=bundle.getmembers();index={m.name.rstrip('/'):m for m in members}
    if len(index)!=len(members):raise ValueError('duplicate_archive_path')
    aliases=[];ordinary=[]
    for member in members:
        parts=Path(member.name).parts
        if not parts or member.name.startswith('/') or '..' in parts or '\\' in member.name:
            raise ValueError('unsafe_archive_path')
        if member.isfile() or member.isdir():ordinary.append(member);continue
        target=member.linkname
        if not member.issym() or not member.name.startswith('lib/matplotlib/mpl-data/images/') \
                or not member.name.endswith('.svg') or not re.fullmatch(r'[A-Za-z0-9_-]+\.svg',target):
            raise ValueError('unsafe_archive_link')
        original=index.get(str(Path(member.name).parent/target).replace('\\','/'))
        if original is None or not original.isfile() or original.size>2000000:
            raise ValueError('unsafe_archive_alias_target')
        aliases.append((member,original))
    if len(aliases)>512 or sum(m.size for m in ordinary)>80000000:raise ValueError('archive_bounds')
    bundle.extractall(destination,members=ordinary)
    for member,original in aliases:
        target=destination/member.name;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(bundle.extractfile(original).read())

def copy_runtime(source,destination,roots,native,pytest_version=False):
    import shutil
    count=total=0
    if pytest_version:
        relative=Path('src/_pytest/_version.py');original=source/relative;target=destination/relative
        if original.is_file() and not original.is_symlink() and original.stat().st_size<=10000 and not target.exists():
            target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(original,target)
    if not native:return
    if roots==['lib']:
        relative=Path('lib/matplotlib/_version.py');original=source/relative;target=destination/relative
        if original.is_file() and not original.is_symlink() and original.stat().st_size<=10000 and not target.exists():
            target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(original,target)
    for prefix in roots:
        start=source/prefix
        if not start.is_dir() or start.is_symlink():continue
        for path in sorted(start.rglob('*')):
            if not re.fullmatch(r'.*\.(?:so(?:\.[0-9.]+)?|pyd|dylib)',path.name):continue
            if not path.is_file() or path.is_symlink() or any(p.is_symlink() for p in path.parents):
                raise ValueError('unsupported_native_artifact')
            relative=path.relative_to(source);target=destination/relative
            if target.exists():continue
            size=path.stat().st_size;count+=1;total+=size
            if count>512 or size>32000000 or total>160000000:raise ValueError('native_artifact_bounds')
            # Docker's temporary filesystem cannot map copied native binaries.
            # Reuse only verified regular files on the immutable, read-only
            # image filesystem. Python production modules still come from the
            # fixed archive, and production native-code changes are forbidden.
            target.parent.mkdir(parents=True,exist_ok=True);target.symlink_to(path)
            if hashlib.sha256(path.read_bytes()).digest()!=hashlib.sha256(target.read_bytes()).digest():
                raise ValueError('native_artifact_copy_changed')

def archive_paths(commit,roots,reference=False):
    result=subprocess.run(['git','-c','safe.directory=/testbed','ls-tree','--name-only',commit],cwd='/testbed',capture_output=True,timeout=10)
    if result.returncode:raise ValueError('archive_tree_failed')
    available=set(result.stdout.decode().splitlines())
    wanted=list(roots)+['setup.py','setup.cfg','pyproject.toml','pytest.ini','conftest.py','versioneer.py']
    if reference:wanted+=['tests','testing']
    paths=sorted(set(wanted)&available)
    if not paths:raise ValueError('empty_project_archive')
    return paths
'''


def bootstrap(repo):
    cfg=config(repo);script=executor._BOOTSTRAP
    start=script.index('                for member in bundle.getmembers():')
    end=script.index('            archive.unlink()',start)
    script=script[:start]+'                extract_project_archive(bundle,testbed)\n'+script[end:]
    start=script.index('            # The editable pytest install generates')
    end=script.index('            patch_bytes = patch.encode',start)
    script=script[:start]+"            copy_runtime(Path('/testbed'),testbed,"+repr(cfg['roots'])+','+repr(cfg['native'])+','+repr(repo=='pytest-dev/pytest')+")\n"+script[end:]
    script=script.replace('["git", "archive", "--format=tar", commit]',
        '["git", "-c", "safe.directory=/testbed", "archive", "--format=tar", commit, *archive_paths(commit,'+repr(cfg['roots'])+')]')
    old=r'src/(?:_pytest|pytest)/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.py'
    pattern='(?:'+'|'.join(re.escape(p) for p in cfg['prefixes'])+r')(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.py'
    if script.count(old)!=1:raise RuntimeError('project patch pattern marker changed')
    script=script.replace(old,pattern)
    script=script.replace('relative.with_suffix("").parts[1:]',
        'relative.with_suffix("").parts[1:] if relative.parts[0] in {"src","lib"} else relative.with_suffix("").parts')
    script=script.replace('[pytest.__file__] + ','')
    start=script.index('            pytest_entrypoints = ');end=script.index('            if probe.returncode != 0',start)
    script=script[:start]+'            expected_paths = [path for _, path in patched_modules]\n'+script[end:]
    script=script.replace('                    or len(pytest_entrypoints) != 1 \\\n','')
    script=script.replace('str(testbed / "src") + os.pathsep + str(testbed)',
        'os.pathsep.join([str(testbed / "src"),str(testbed / "lib"),str(testbed)])')
    script=script.replace('        env = os.environ.copy()', '        env = os.environ.copy()\n        env["MPLBACKEND"] = "Agg"')
    script=script.replace('def emit(kind, **fields):',RUNTIME_COPY+'\ndef emit(kind, **fields):',1)
    compile(script,'<benchmark-bootstrap>','exec')
    return script


def run_member(repo,plan,source,commit,name='target',*,fixed_patch=None,fixed_patch_sha256=None):
    cfg=config(repo)
    if repo=='sympy/sympy':return run_sympy_member(plan,source,commit,name,fixed_patch=fixed_patch,fixed_patch_sha256=fixed_patch_sha256)
    if repo=='pytest-dev/pytest':
        if fixed_patch is None:return executor.run_member_in_container(plan,source,commit,name,evidence_profile='v13')
        return executor.run_fixed_target_in_container(plan,source,commit,fixed_patch,fixed_patch_sha256,evidence_profile='v13')
    if name not in {'target','control'} or not isinstance(source,str) or not 0<len(source)<=20000 \
            or not re.fullmatch(r'[0-9a-f]{40}',commit):raise ValueError('invalid project execution fields')
    payload={'source':source,'expected_commit':commit,'timeout_seconds':max(1,int(plan.limits.timeout_seconds)-10),
        'evidence_profile':'v13','trace_plugin':executor._REPAIR_PLUGIN+XML_PLUGIN_EXTENSION}
    if fixed_patch is not None:
        if not supported_patch(repo,fixed_patch) or sha256(fixed_patch.encode()).hexdigest()!=fixed_patch_sha256:
            raise ValueError('fixed patch outside bound adapter')
        payload.update(fixed_patch=fixed_patch,fixed_patch_sha256=fixed_patch_sha256,fixed_guard_plugin=FIXED_SOURCE_PLUGIN)
    elif fixed_patch_sha256 is not None:raise ValueError('patch hash without patch')
    encoded=json.dumps(payload).encode()
    if len(encoded)>100000:raise ValueError('project payload bounds')
    return executor._run_member_payload(plan,encoded,name,evidence_profile='v13',guard_fixed=fixed_patch is not None,
        trusted_bootstrap=bootstrap(repo))


def reference_script(repo):
    cfg=config(repo);script=REFERENCE_BOOTSTRAP
    start=script.index('            assert all((m.isfile() or m.isdir())')
    end=script.index('        archive.unlink()',start)
    script=script[:start]+'            extract_project_archive(tf,root)\n'+script[end:]
    script=script.replace("d=json.loads(sys.stdin.buffer.read(100001))",'d=json.loads(sys.stdin.buffer.read(100001))\n'+RUNTIME_COPY)
    script=script.replace("['git','-c','safe.directory=/testbed','archive',d['commit']]",
        "['git','-c','safe.directory=/testbed','archive',d['commit'],*archive_paths(d['commit'],"+repr(cfg['roots'])+",True)]")
    script=script.replace('        archive.unlink()',"        archive.unlink()\n        copy_runtime(Path('/testbed'),root,"+repr(cfg['roots'])+','+repr(cfg['native'])+','+repr(repo=='pytest-dev/pytest')+')')
    script=script.replace("p.startswith('sympy/')","not p.startswith('/')")
    script=script.replace("not p.startswith('/') and p.endswith('.py')", "not p.startswith('/')")
    script=script.replace('for filename in test_files:',"for filename in [p for p in test_files if p.endswith('.py')]:")
    script=script.replace("if requested.startswith('sympy/'):","if '/' in requested.split('::')[0] or requested.split('::')[0].endswith('.py'):")
    script=script.replace("env=os.environ.copy();env['PYTHONPATH']=str(root);", "env=os.environ.copy();env['MPLBACKEND']='Agg';env['PYTHONPATH']=os.pathsep.join([str(root/'src'),str(root/'lib'),str(root)]);")
    script=script.replace("env['PYTEST_DISABLE_PLUGIN_AUTOLOAD']='1'","env.pop('PYTEST_DISABLE_PLUGIN_AUTOLOAD',None)")
    start=script.index("        code='import sympy,pathlib;");end=script.index("        with output.open",start)
    code="import importlib,pathlib; m=importlib.import_module("+repr(cfg['module'])+"); p=pathlib.Path(m.__file__).resolve(); assert pathlib.Path("
    # Python 3.9 has is_relative_to. A module originating in the installed buggy
    # checkout cannot be used as reference evidence for the patched archive.
    script=script[:start]+'        code='+repr(code)+"+repr(str(root))+"+repr(") in p.parents; import pytest,sys; sys.exit(pytest.main(sys.argv[1:]))")+'\n'+script[end:]
    compile(script,'<benchmark-reference>','exec')
    return script


def check_reference(repo,plan,row,*,fixed):
    if repo=='sympy/sympy':return reference_check(plan,row,fixed=fixed)
    cfg=config(repo);nodes=row['FAIL_TO_PASS'];nodes=json.loads(nodes) if isinstance(nodes,str) else nodes
    if not isinstance(nodes,list) or not 1<=len(nodes)<=64:return {'ready':False,'reason':'reference_nodes','fixed':fixed}
    for node in nodes:
        if not isinstance(node,str) or len(node)>2048 or node.startswith(('-','/')) or '..' in node.split('::')[0].split('/'):
            return {'ready':False,'reason':'reference_nodes','fixed':fixed}
    data={'commit':row['base_commit'],'nodes':nodes,'fixed':fixed}
    for key,field in [('test_patch','test_patch'),('production_patch','patch')]:
        value=row[field]
        if not isinstance(value,str) or not 0<len(value.encode())<=30000:return {'ready':False,'reason':'reference_patch_bounds','fixed':fixed}
        data[key]=value;data[key+'_sha256']=sha256(value.encode()).hexdigest()
    payload=json.dumps(data).encode()
    if len(payload)>100000:return {'ready':False,'reason':'reference_payload_bounds','fixed':fixed}
    result=run_fixed_python_container(plan,reference_script(repo),payload).process
    if result.returncode or result.timed_out or result.output_exceeded:return {'ready':False,'reason':'reference_transport','fixed':fixed}
    try:return json.loads(result.stdout)
    except ValueError:return {'ready':False,'reason':'reference_output','fixed':fixed}
