"""Qualify a fresh 20-issue development batch using existing repository adapters.

Zero model calls. Eligibility depends on setup/reference/source checks only.
The original preparation code is loaded in a private namespace and all output
routing is replaced before any preparer action; old experiments are read-only.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'development/implementation_repairs/src'))
sys.path.insert(1, str(ROOT / 'src'))
sys.path.insert(2, str(ROOT / 'scripts'))
from differential_feedback import IMPLEMENTATION_PROFILE
from prepare_fresh_swt_pool import DIRECTORY, save_once, digest

OUT = DIRECTORY / 'development20_v2'
SELECTION = DIRECTORY / 'development20-selection.json'


def targets(parent, total=20):
    counts = parent['repository_targets']
    allocation = {r: total * n // sum(counts.values()) for r, n in counts.items()}
    remaining = total - sum(allocation.values())
    order = sorted(counts, key=lambda r: (-(total * counts[r] % sum(counts.values())), r))
    for repo in order[:remaining]:
        allocation[repo] += 1
    return allocation


def setup():
    parent = json.loads((DIRECTORY / 'selection.json').read_bytes())
    if digest(DIRECTORY / 'canonical-candidates.json') != parent['canonical_candidates_sha256']:
        raise RuntimeError('Canonical candidate metadata changed')
    rows = {r['instance_id']: r for r in json.loads((DIRECTORY / 'canonical-candidates.json').read_bytes())}
    allocation = targets(parent)
    selection = dict(version=1, study_id='fresh_swt_development20', target_eligible_issues=20,
                     parent_selection_sha256=digest(DIRECTORY / 'selection.json'),
                     metadata_sha256=parent['canonical_candidates_sha256'], seed=parent['seed'],
                     repository_targets=allocation, retained_issues=[],
                     candidate_queues={r: q for r, q in parent['candidate_queues'].items() if allocation[r]},
                     policy='Hamilton proportional allocation of the previous repository mix to 20 issues; first setup-qualified issue in each seeded repository queue. No generated outcomes used.',
                     qualification='Development cohort; not an unseen final evaluation after future tuning.',
                     implementation_profile=IMPLEMENTATION_PROFILE, api_calls=0)
    save_once(SELECTION, selection)
    OUT.mkdir(parents=True, exist_ok=True)
    spec = importlib.util.spec_from_file_location('_fresh_swt_preparer', ROOT / 'scripts/prepare_final_lite100.py')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    module.DIRECTORY = OUT; module.SELECTION = SELECTION
    source_files = sorted((ROOT / 'src/differential_feedback').glob('*.py'))
    source_files += sorted((ROOT / 'development/implementation_repairs/src/differential_feedback').glob('*.py'))
    source_files += [ROOT / 'scripts/prepare_final_lite100.py', Path(__file__), ROOT / 'scripts/prepare_fresh_swt_pool.py']
    hashes = {p.relative_to(ROOT).as_posix(): digest(p) for p in source_files}
    stamp = sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
    module.adapter_digest = lambda: stamp
    save_once(OUT / 'implementation.json', dict(implementation_sha256=hashes, adapter_sha256=stamp))
    for rel, expected in hashes.items():
        destination = OUT / 'frozen-source' / rel
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists() and digest(destination) != expected:
            raise RuntimeError('Archived preparation source changed')
        if not destination.exists():
            destination.write_bytes((ROOT / rel).read_bytes())
    return module, selection, rows


def summarize(selection):
    chosen = []; excluded = []; counts = Counter(); pending = {}
    for repo, queue in selection['candidate_queues'].items():
        target = selection['repository_targets'][repo]
        for ident in queue:
            if counts[repo] >= target:
                break
            path = OUT / 'environments' / (ident + '.json')
            if not path.exists():
                pending[repo] = ident; break
            report = json.loads(path.read_bytes())
            if report['selection_sha256'] != digest(SELECTION):
                raise RuntimeError('Environment selection binding changed')
            if report['status'] == 'eligible':
                chosen.append(dict(instance_id=ident, repo=repo, image_id=report['image_id'],
                                   base_commit=report['base_commit'], report_sha256=digest(path),
                                   context_sha256=report['context_sha256']))
                counts[repo] += 1
            elif report['status'] == 'ineligible':
                excluded.append(dict(instance_id=ident, repo=repo, reason=report.get('reason')))
            else:
                raise RuntimeError('Unfinished environment report')
    summary = dict(target_issues=20, qualified=len(chosen), by_repository=dict(counts),
                   repository_targets=selection['repository_targets'], issues=chosen, exclusions=excluded,
                   next_candidates=pending, environment_ready=len(chosen) == 20,
                   api_calls=0, selection_sha256=digest(SELECTION),
                   stopping_policy='No paid evaluation started; preparation only.')
    path = OUT / 'readiness.json'
    tmp = path.with_suffix('.pending'); tmp.write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8'); tmp.replace(path)
    return summary


def main():
    if (ROOT / "runs/storage-recovery/cancel-fresh-20261129/CANCELLED.json").exists():
        raise SystemExit("Fresh 20/100 batches were cancelled by the user; use the original 100-issue study.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--provision', action='store_true')
    parser.add_argument('--max-new-candidates', type=int, default=80)
    args = parser.parse_args()
    if not 1 <= args.max_new_candidates <= 200:
        parser.error('candidate bound must be between 1 and 200')
    module, selection, rows = setup()
    if not args.provision:
        print(json.dumps(summarize(selection), indent=2)); return
    lock = OUT / 'preparation.lock'
    handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    prepared = 0
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            while prepared < args.max_new_candidates:
                state = summarize(selection)
                if state['environment_ready'] or not state['next_candidates']:
                    break
                batch = list(state['next_candidates'].values())[:min(2, args.max_new_candidates - prepared)]
                for ident in batch:
                    print(json.dumps({'phase': 'qualify_environment', 'issue': ident, 'qualified': state['qualified']}), flush=True)
                futures = [pool.submit(module.prepare, ident, selection, rows) for ident in batch]
                for future in futures:
                    future.result()
                    prepared += 1
                print(json.dumps({'phase': 'progress', 'qualified': summarize(selection)['qualified'], 'checked_this_invocation': prepared}), flush=True)
    finally:
        os.close(handle); lock.unlink()
        state = summarize(selection)
        print(json.dumps({'phase': 'readiness', 'qualified': state['qualified'], 'environment_ready': state['environment_ready'],
                          'excluded': len(state['exclusions']), 'api_calls': 0}), flush=True)


if __name__ == '__main__':
    main()
