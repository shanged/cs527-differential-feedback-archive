"""Trusted, zero-API gold-test applicability checks for the SymPy holdout."""
from hashlib import sha256
import json

from .container_transport import run_fixed_python_container

REFERENCE_BOOTSTRAP=r'''
import ast,hashlib,json,os,re,subprocess,sys,tarfile,tempfile
from pathlib import Path
import xml.etree.ElementTree as ET
d=json.loads(sys.stdin.buffer.read(100001))
def git(args,**kw):
    return subprocess.run(['git','-c','safe.directory=/testbed',*args],cwd='/testbed',capture_output=True,timeout=25,**kw)
try:
    # Git 2.34.x security backports may ignore command-line safe.directory.
    # Match the generated-test runner: trust only this fixed checkout via the
    # disposable container's writable HOME, never a wildcard or host config.
    safe = subprocess.run(['git','config','--global','--add','safe.directory','/testbed'],
                          cwd='/testbed',capture_output=True,timeout=5)
    assert safe.returncode == 0, 'reference Git ownership configuration failed'
    assert all(hashlib.sha256(d[k].encode()).hexdigest()==d[k+'_sha256'] for k in ['test_patch','production_patch'])
    # Equality of the tracked source content is independently required, not a
    # mutable image tag or HEAD label. File-mode-only image changes are allowed.
    changed=git(['diff','--raw','--no-renames','--abbrev=40','-z',d['commit'],'HEAD','--'])
    assert changed.returncode==0 and len(changed.stdout)<=2000000
    parts=changed.stdout.split(b'\0') if changed.stdout else []
    if parts and parts[-1]==b'':parts.pop()
    assert len(parts)%2==0 and all(parts[i+1] and re.fullmatch(rb':(?:100644|100755) (?:100644|100755) ([0-9a-f]{40}) \1 M',parts[i]) for i in range(0,len(parts),2))
    assert git(['-c','core.filemode=false','diff','--quiet','HEAD','--']).returncode==0
    with tempfile.TemporaryDirectory(dir='/tmp') as temp:
        root=Path(temp)/'repo';root.mkdir()
        archive=Path(temp)/'source.tar'
        with archive.open('wb') as out:
            p=subprocess.run(['git','-c','safe.directory=/testbed','archive',d['commit']],cwd='/testbed',stdout=out,stderr=subprocess.PIPE,timeout=25)
        assert p.returncode==0 and archive.stat().st_size<=80000000
        with tarfile.open(archive) as tf:
            assert all((m.isfile() or m.isdir()) and not m.name.startswith('/') and '..' not in Path(m.name).parts for m in tf.getmembers())
            tf.extractall(root)
        archive.unlink()
        patches=[d['test_patch']]+([d['production_patch']] if d['fixed'] else [])
        for patch in patches:
            for opts in [['--check'],[]]:
                result=subprocess.run(['git','apply',*opts,'-'],cwd=root,input=patch.encode(),capture_output=True,timeout=15)
                assert result.returncode==0,result.stderr[-700:]
        test_files=[line.split(' b/',1)[1] for line in d['test_patch'].splitlines() if line.startswith('diff --git ') and ' b/' in line]
        assert test_files and all(p.startswith('sympy/') and p.endswith('.py') and '..' not in Path(p).parts for p in test_files)
        nodes=[]
        for requested in d['nodes']:
            if requested.startswith('sympy/'):
                nodes.append(requested);continue
            matches=[]
            for filename in test_files:
                tree=ast.parse((root/filename).read_text(encoding='utf-8'))
                matches += [filename+'::'+node.name for node in tree.body if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) and node.name==requested]
            assert len(matches)==1,'reference name must resolve uniquely in official test-patch files: '+requested
            nodes.extend(matches)
        env=os.environ.copy();env['PYTHONPATH']=str(root);env['PYTEST_DISABLE_PLUGIN_AUTOLOAD']='1'
        report=Path(temp)/'reference.xml';output=Path(temp)/'output.txt'
        code='import sympy,pathlib; assert pathlib.Path(sympy.__file__).resolve()==pathlib.Path('+repr(str(root/'sympy/__init__.py'))+'); import pytest,sys; sys.exit(pytest.main(sys.argv[1:]))'
        with output.open('wb') as out:
            run=subprocess.run([sys.executable,'-c',code,'-q','-p','no:cacheprovider','--junitxml='+str(report),*nodes],cwd=root,env=env,stdout=out,stderr=subprocess.STDOUT,timeout=65)
        assert output.stat().st_size<=1000000 and report.exists() and report.stat().st_size<=1000000
        cases=list(ET.fromstring(report.read_bytes()).iter('testcase'))
        failures=sum(c.find('failure') is not None for c in cases)
        errors=sum(c.find('error') is not None for c in cases)
        skipped=sum(c.find('skipped') is not None for c in cases)
        ready=(len(cases)>=len(d['nodes']) and errors==0 and skipped==0 and
            ((run.returncode==0 and failures==0) if d['fixed'] else (run.returncode==1 and failures==len(cases))))
        print(json.dumps({'ready':ready,'fixed':d['fixed'],'returncode':run.returncode,'tests':len(cases),
            'failures':failures,'errors':errors,'skipped':skipped,'resolved_nodes':nodes,'output_tail':output.read_text(errors='replace')[-2000:]}))
except Exception as exc:
    print(json.dumps({'ready':False,'fixed':d.get('fixed'),'reason':type(exc).__name__,'detail':str(exc)[-1200:]}))
'''


def reference_check(plan,row,*,fixed):
    nodes=row['FAIL_TO_PASS']
    if isinstance(nodes,str):nodes=json.loads(nodes)
    import re
    if not isinstance(nodes,list) or not 1<=len(nodes)<=64 or any(not isinstance(n,str) or not (n.startswith('sympy/') or re.fullmatch(r'test_[A-Za-z0-9_]+',n)) or '..' in n.split('/') or n.startswith('-') for n in nodes):
        return {'ready':False,'reason':'reference_node_bounds','fixed':fixed}
    data={'commit':row['base_commit'],'nodes':nodes,'fixed':fixed}
    for key,field in [('test_patch','test_patch'),('production_patch','patch')]:
        patch=row[field]
        if not isinstance(patch,str) or not 0<len(patch.encode())<=30000:return {'ready':False,'reason':'reference_patch_bounds','fixed':fixed}
        data[key]=patch;data[key+'_sha256']=sha256(patch.encode()).hexdigest()
    payload=json.dumps(data).encode()
    if len(payload)>100000:return {'ready':False,'reason':'reference_payload_bounds','fixed':fixed}
    transport=run_fixed_python_container(plan,REFERENCE_BOOTSTRAP,payload).process
    if transport.returncode or transport.timed_out or transport.output_exceeded:
        return {'ready':False,'reason':'reference_transport','fixed':fixed}
    try:return json.loads(transport.stdout)
    except ValueError:return {'ready':False,'reason':'invalid_reference_output','fixed':fixed}
