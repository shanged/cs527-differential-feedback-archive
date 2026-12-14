"""Finish fresh SymPy setup using matching cached dependency environments.

No generation, no network inside builds, no official-tag impersonation. Only
pure-Python SymPy cases with equal version AND environment_setup_commit may
reuse a dependency image. Exact new source and references are requalified by
the frozen preparer. Previous accepted environments/scores are not replaced.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import qualify_fresh_swt_pool as batch


def run(argv, log, timeout=180):
    result = subprocess.run(argv, capture_output=True, timeout=timeout, check=False)
    log.write_bytes(result.stdout + b'\n' + result.stderr)
    if result.returncode:
        raise RuntimeError(f'Cached source build failed; see {log}')
    return result.stdout


def build(ident, row, donors):
    if row['repo'] != 'sympy/sympy' or not re.fullmatch(r'[0-9a-f]{40}', row['base_commit']):
        raise ValueError('Only bound pure-Python SymPy cases are supported')
    matches = [(d, image) for d, image in donors if d.get('version') == row.get('version')
               and d.get('environment_setup_commit') == row.get('environment_setup_commit')
               and isinstance(row.get('environment_setup_commit'), str)
               and re.fullmatch(r'[0-9a-f]{40}', row['environment_setup_commit'])]
    if not matches:
        raise RuntimeError('No cached environment with identical version/setup commit')
    donor, image_id = matches[0]
    directory = batch.OUT / 'cached-source-images' / ident
    directory.mkdir(parents=True, exist_ok=True)
    source = directory / 'preparation-source.py'
    if source.exists() and source.read_bytes() != Path(__file__).read_bytes():
        raise RuntimeError('Supplemental preparation source changed')
    source.write_bytes(Path(__file__).read_bytes())
    inspected = json.loads(run(['docker', 'image', 'inspect', image_id], directory / 'donor-inspect.json'))[0]
    tags = inspected.get('RepoTags') or []
    if inspected['Id'] != image_id or not tags:
        raise ValueError('Donor lacks a bound local tag')
    parent_tag = sorted(tags)[0]
    if not re.fullmatch(r'[A-Za-z0-9_./:@-]+', parent_tag):
        raise ValueError('Unsafe donor tag')
    # This is the existing cached-base build policy, not a lowered pull reserve.
    # There are no image pulls; the full framework/dependency layers are reused.
    if shutil.disk_usage(ROOT).free < 10_000_000_000:
        raise RuntimeError('Insufficient room even for bounded cached-source layers')
    commit = row['base_commit']
    dockerfile = directory / 'Dockerfile'
    dockerfile.write_text(
        f'FROM {parent_tag}\nUSER root\n'
        f'RUN git -C /testbed cat-file -e {commit}^{{commit}} '
        f'&& git -C /testbed reset --hard {commit}\n', encoding='utf-8')
    tag = f'cs527-fresh-source:{ident.replace("__", "-")}-{commit[:12]}-{image_id[7:19]}'
    iid = directory / 'image-id.txt'
    run(['docker', 'build', '--network=none', '--pull=false', '--iidfile', str(iid),
         '-t', tag, '-f', str(dockerfile), str(directory)], directory / 'build.log')
    after = json.loads(run(['docker', 'image', 'inspect', parent_tag], directory / 'donor-inspect-after.json'))[0]
    if after['Id'] != image_id:
        raise RuntimeError('Donor tag changed during build')
    new_id = iid.read_text().strip()
    if not re.fullmatch(r'sha256:[0-9a-f]{64}', new_id):
        raise ValueError('Invalid derived image ID')
    receipt = dict(instance_id=ident, image_id=new_id, base_commit=commit,
                   donor_instance_id=donor['instance_id'], donor_image_id=image_id,
                   version=row['version'], environment_setup_commit=row['environment_setup_commit'],
                   dockerfile_sha256=sha256(dockerfile.read_bytes()).hexdigest(),
                   preparation_source_sha256=sha256(source.read_bytes()).hexdigest(),
                   method='Offline exact-source checkout from an equal-version/equal-setup-commit cached dependency image.',
                   api_calls=0)
    receipt_path = directory / 'provenance.json'
    batch.save_once(receipt_path, receipt)
    return dict(image_id=new_id, tag=tag, base_image_id=image_id, base_tag=parent_tag,
                source_checkout_commit=commit,
                cached_source_provenance=receipt_path.relative_to(batch.OUT).as_posix(),
                cached_source_provenance_sha256=sha256(receipt_path.read_bytes()).hexdigest())


def main():
    if (ROOT / "runs/storage-recovery/cancel-fresh-20261129/CANCELLED.json").exists():
        raise SystemExit("Fresh 20/100 batches were cancelled by the user; use the original 100-issue study.")
    module, selection, rows = batch.setup()
    old = json.loads((ROOT.parent / 'research/issue2test/issue_to_test_generation/results/swt_lite_instances.json').read_bytes())
    all_rows = {r['instance_id']: r for r in old}; all_rows.update(rows)
    state = batch.summarize(selection)
    donors = [(all_rows[i['instance_id']], i['image_id']) for i in state['issues'] if i['repo'] == 'sympy/sympy']
    parent = json.loads((ROOT / 'runs/final-evaluation/lite_mixed_100/frozen-inputs.json').read_bytes())
    donors += [(all_rows[i['public_issue']['instance_id']], i['image_id']) for i in parent['issues']
               if i['public_issue']['repo'] == 'sympy/sympy']
    lock = batch.OUT / 'preparation.lock'
    handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    original_image_for = module.image_for
    try:
        for _ in range(20):
            state = batch.summarize(selection)
            if state['environment_ready']:
                break
            if set(state['next_candidates']) != {'sympy/sympy'}:
                raise RuntimeError('Supplement only finishes the remaining SymPy quota')
            ident = state['next_candidates']['sympy/sympy']; row = rows[ident]
            print(json.dumps({'phase': 'cached_source_build', 'issue': ident, 'qualified': state['qualified']}), flush=True)
            override = build(ident, row, donors)
            def image_for(instance, repo, commit=None):
                if (instance, repo, commit) != (ident, row['repo'], row['base_commit']):
                    raise ValueError('Cached source override is bound to one issue/revision')
                return override, None
            module.image_for = image_for
            report = module.prepare(ident, selection, rows)
            if report['status'] == 'eligible':
                donors.append((row, report['image_id']))
    finally:
        module.image_for = original_image_for
        os.close(handle); lock.unlink()
        state = batch.summarize(selection)
        print(json.dumps({'qualified': state['qualified'], 'environment_ready': state['environment_ready'], 'api_calls': 0}), flush=True)


if __name__ == '__main__':
    main()
