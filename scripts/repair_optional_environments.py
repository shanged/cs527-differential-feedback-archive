"""Build separate pinned SymPy dependency repairs and requalify them, without LLM calls.

Does not update any cohort, frozen input, previous environment or scored result.
Both arms must use the same repaired image in a future, separately frozen study.
"""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from differential_feedback.benchmark_adapters import run_member, check_reference
from differential_feedback.container_plan import ContainerPlan, inspect_local_image

OUT = ROOT / 'runs/environment-repairs/optional-dependencies-v1'
PARENT = ROOT / 'runs/final-evaluation/lite_mixed_100/environments'
METADATA = ROOT.parent / 'research/issue2test/issue_to_test_generation/results/swt_lite_instances.json'
PROFILES = {
    'sympy__sympy-16792': ('numpy==1.26.4', '''def test_dependency():
    import numpy as np
    from sympy import Matrix
    assert Matrix(np.array([[1, 2], [3, 4]])).shape == (2, 2)
'''),
    'sympy__sympy-21612': ('antlr4-python3-runtime==4.7.2', '''def test_dependency():
    from sympy import Symbol
    from sympy.parsing.latex import parse_latex
    assert parse_latex("x") == Symbol("x")
'''),
}


def save(path, value):
    path.write_text(json.dumps(value, indent=2, default=lambda v: v.value) + '\n', encoding='utf-8')


def command(argv, log, timeout=240):
    result = subprocess.run(argv, capture_output=True, timeout=timeout, check=False)
    if log.exists():
        archived = log.with_name(log.name + '.' + sha256(log.read_bytes()).hexdigest()[:16])
        if not archived.exists():
            archived.write_bytes(log.read_bytes())
    log.write_bytes(result.stdout + b'\n' + result.stderr)
    if result.returncode:
        raise RuntimeError(f'Command failed; see {log}')
    return result.stdout


def repair(ident, rows):
    requirement, smoke = PROFILES[ident]
    row = rows[ident]
    parent_path = PARENT / (ident + '.json')
    original = json.loads(parent_path.read_bytes())
    if (original.get('status') != 'eligible' or row['repo'] != 'sympy/sympy'
            or original['base_commit'] != row['base_commit']):
        raise ValueError('Repair requires a qualified, revision-bound SymPy parent')
    directory = OUT / ident
    directory.mkdir(parents=True, exist_ok=True)
    report_path = directory / 'verification.json'
    if report_path.exists():
        previous = json.loads(report_path.read_bytes())
        if (previous.get('status') != 'qualified' or previous.get('requirement') != requirement
                or previous.get('parent_report_sha256') != sha256(parent_path.read_bytes()).hexdigest()
                or previous.get('metadata_sha256') != sha256(METADATA.read_bytes()).hexdigest()
                or not (directory / 'repair-source.py').exists()
                or previous.get('implementation_sha256') != sha256((directory / 'repair-source.py').read_bytes()).hexdigest()
                or not inspect_local_image(previous['image_id']).get('ok')):
            raise RuntimeError('Existing repair is unavailable or changed; preserve it and use a new repair version')
        print(json.dumps({'issue': ident, 'status': 'already_qualified', 'image_id': previous['image_id']}), flush=True)
        return True
    archived_source = directory / 'repair-source.py'
    if archived_source.exists() and archived_source.read_bytes() != Path(__file__).read_bytes():
        raise RuntimeError('Interrupted repair used different code; preserve it and use a new repair version')
    archived_source.write_bytes(Path(__file__).read_bytes())
    wheels = directory / 'wheels'
    wheels.mkdir(exist_ok=True)
    if ident.endswith('16792'):
        args = ['download', '--only-binary=:all:', '--platform', 'manylinux2014_x86_64',
                '--python-version', '39', '--implementation', 'cp', '--abi', 'cp39',
                '--no-deps', '--dest', str(wheels), requirement]
    else:
        args = ['wheel', '--no-deps', '--wheel-dir', str(wheels), requirement]
    command([sys.executable, '-m', 'pip', *args], directory / 'download.log')
    artifacts = sorted(wheels.glob('*.whl'))
    if len(artifacts) != 1:
        raise ValueError('Expected exactly one dependency wheel')
    image = original['image_id']
    # BuildKit interprets a bare local sha256 ID as a registry repository.
    # Use the parent's existing local tag, verify its ID on both sides of
    # the build, and keep the immutable ID as the actual provenance binding.
    parent_tag = original['tag']
    inspected = command(['docker', 'image', 'inspect', parent_tag, '--format', '{{.Id}}'],
                        directory / 'parent-inspect.log').decode().strip()
    if inspected != image:
        raise ValueError('Parent tag no longer identifies the qualified immutable image')
    # Build has no network: all installation bytes are archived and hashed.
    dockerfile = directory / 'Dockerfile'
    dockerfile.write_text(
        f'FROM {parent_tag}\nUSER root\nCOPY wheels /tmp/repair-wheels\n'
        'RUN /opt/miniconda3/envs/testbed/bin/python -m pip install '
        '--no-index --no-deps /tmp/repair-wheels/*.whl\n', encoding='utf-8')
    iid = directory / 'image-id.txt'
    print(json.dumps({'phase': 'build', 'issue': ident}), flush=True)
    command(['docker', 'build', '--network=none', '--pull=false', '--iidfile', str(iid),
             '-f', str(dockerfile), str(directory)], directory / 'build.log')
    if command(['docker', 'image', 'inspect', parent_tag, '--format', '{{.Id}}'],
               directory / 'parent-inspect-after.log').decode().strip() != image:
        raise ValueError('Parent tag changed during build; repair not qualified')
    plan = ContainerPlan(iid.read_text().strip())
    patch = row['patch']; patch_hash = sha256(patch.encode()).hexdigest()
    observations = {}
    for fixed in (False, True):
        prefix = 'fixed' if fixed else 'buggy'
        kwargs = dict(fixed_patch=patch, fixed_patch_sha256=patch_hash) if fixed else {}
        binding = '/fixed_testbed/' if fixed else '/testbed/'
        source = (f'def test_source_binding():\n    import sympy\n'
                  f'    assert {binding!r} in sympy.__file__\n')
        observations[prefix + '_source_smoke'] = asdict(run_member('sympy/sympy', plan, source, row['base_commit'], **kwargs))
        observations[prefix + '_dependency_smoke'] = asdict(run_member('sympy/sympy', plan, smoke, row['base_commit'], **kwargs))
        observations[prefix + '_reference'] = check_reference('sympy/sympy', plan, row, fixed=fixed)
    ready = all(value.get('ready') is True if key.endswith('_reference')
                else value['outcome'].value == 'passed' for key, value in observations.items())
    report = dict(instance_id=ident, status='qualified' if ready else 'failed_qualification',
                  requirement=requirement, image_id=plan.image_id, parent_image_id=image,
                  parent_report_sha256=sha256(parent_path.read_bytes()).hexdigest(),
                  metadata_sha256=sha256(METADATA.read_bytes()).hexdigest(),
                  base_commit=row['base_commit'], production_patch_sha256=patch_hash,
                  implementation_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                  dockerfile_sha256=sha256(dockerfile.read_bytes()).hexdigest(),
                  wheel_sha256={p.name: sha256(p.read_bytes()).hexdigest() for p in artifacts},
                  observations=observations, api_calls=0, existing_scores_modified=False)
    save(report_path, report)
    print(json.dumps({'issue': ident, 'status': report['status'], 'image_id': plan.image_id}), flush=True)
    return ready


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build-and-verify', action='store_true')
    args = parser.parse_args()
    if not args.build_and_verify:
        print(json.dumps({'profiles': {i: p[0] for i, p in PROFILES.items()}, 'api_calls': 0}))
        return
    rows = {r['instance_id']: r for r in json.loads(METADATA.read_bytes())}
    results = [repair(ident, rows) for ident in PROFILES]
    if not all(results):
        raise SystemExit('At least one repaired environment did not qualify; do not use it in a study.')


if __name__ == '__main__':
    main()
