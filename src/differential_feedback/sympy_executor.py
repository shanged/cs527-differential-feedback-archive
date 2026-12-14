"""Opt-in SymPy source adapter; historical pytest execution stays unchanged.

Only trusted callers supply the official hash-bound production patch. Generated
tests never choose the bootstrap, source roots, image binding or patch.
"""
from hashlib import sha256
import json
import re

from . import container_executor as executor
from .fixed_source_guard import FIXED_SOURCE_PLUGIN
from .xml_runtime import XML_PLUGIN_EXTENSION


def sympy_bootstrap():
    script=executor._BOOTSTRAP
    start=script.index('            # The editable pytest install generates')
    end=script.index('            patch_bytes = patch.encode',start)
    script=script[:start]+script[end:]
    old=r'src/(?:_pytest|pytest)/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.py'
    new=r'sympy/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.py'
    if script.count(old)!=1:raise RuntimeError('SymPy patch-path bootstrap marker changed')
    script=script.replace(old,new)
    script=script.replace('relative.with_suffix("").parts[1:]','relative.with_suffix("").parts')
    script=script.replace('[pytest.__file__] + ','')
    start=script.index('            pytest_entrypoints = ')
    end=script.index('            if probe.returncode != 0',start)
    script=script[:start]+'            expected_paths = [path for _, path in patched_modules]\n'+script[end:]
    script=script.replace('                    or len(pytest_entrypoints) != 1 \\\n','')
    # Project code is pure Python. No untracked libraries or installed source
    # are copied into the fixed checkout. All touched modules must import there.
    compile(script,'<sympy-bootstrap>','exec')
    return script


def run_sympy_member(plan,source,commit,name='target',*,fixed_patch=None,fixed_patch_sha256=None):
    if name not in {'target','control'} or not isinstance(source,str) or not 0<len(source)<=20000:
        raise ValueError('invalid SymPy test member')
    if not isinstance(commit,str) or not re.fullmatch(r'[0-9a-f]{40}',commit):raise ValueError('invalid commit')
    payload={'source':source,'expected_commit':commit,'timeout_seconds':max(1,int(plan.limits.timeout_seconds)-10),
        'evidence_profile':'v13','trace_plugin':executor._REPAIR_PLUGIN+XML_PLUGIN_EXTENSION}
    if fixed_patch is not None:
        if not isinstance(fixed_patch,str) or not 0<len(fixed_patch.encode())<=20000 \
                or sha256(fixed_patch.encode()).hexdigest()!=fixed_patch_sha256:
            raise ValueError('fixed SymPy patch binding differs')
        payload.update(fixed_patch=fixed_patch,fixed_patch_sha256=fixed_patch_sha256,fixed_guard_plugin=FIXED_SOURCE_PLUGIN)
    elif fixed_patch_sha256 is not None:raise ValueError('hash without patch')
    encoded=json.dumps(payload,ensure_ascii=False).encode('utf-8')
    if len(encoded)>100000:raise ValueError('SymPy transport bounds')
    return executor._run_member_payload(plan,encoded,name,evidence_profile='v13',guard_fixed=fixed_patch is not None,
        trusted_bootstrap=sympy_bootstrap())
