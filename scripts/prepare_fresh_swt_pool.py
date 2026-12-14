"""Pin official SWT membership, canonical SWE rows, and a fresh matched-repository queue.

No model calls. No generated outputs or success scores guide selection.
The optional Parquet reader lives in runs/tools/benchmark-intake.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
DIRECTORY = ROOT / 'runs/benchmark-intake/fresh_swt_20261129'
SOURCES = {
    'swt': ('eth-sri/SWT-bench_bm25_27k_zsb', '302753f21fcdaec820f91a7846db7019a9721117'),
    'swe': ('princeton-nlp/SWE-bench', 'e48e2bd1e9fecd5bbd641e9414ac59da9f2e69f6'),
}
SEED = 20261129


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save_once(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
    if path.exists():
        if path.read_bytes() != raw:
            raise RuntimeError(f'Existing intake changed; preserve it and choose a new intake: {path}')
        return
    tmp = path.with_suffix(path.suffix + '.pending')
    tmp.write_bytes(raw); tmp.replace(path)


def fetch():
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    for label, (repo, revision) in SOURCES.items():
        path = DIRECTORY / (label + '.parquet')
        if path.exists():
            continue
        url = f'https://huggingface.co/datasets/{repo}/resolve/{revision}/data/test-00000-of-00001.parquet'
        temporary = path.with_suffix('.pending')
        size = 0
        with urllib.request.urlopen(url, timeout=45) as response, temporary.open('wb') as handle:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > 250_000_000:
                    raise ValueError('Dataset exceeds bounded download size')
                handle.write(chunk)
        temporary.replace(path)
        print(json.dumps({'downloaded': label, 'bytes': size}), flush=True)


def used_issues():
    from differential_feedback.dataset import benchmark_metadata_paths
    known = set()
    for path in benchmark_metadata_paths(ROOT):
        known.update(r['instance_id'] for r in json.loads(path.read_bytes()))
    used = set()
    for path in (ROOT / 'runs').rglob('ledger.jsonl'):
        for line in path.read_bytes().splitlines():
            if line.strip():
                row = json.loads(line)
                if row.get('kind') == 'reserve':
                    used.add(row['issue_id'])
    parent = json.loads((ROOT / 'runs/final-evaluation/lite_mixed_100/frozen-inputs.json').read_bytes())
    used.update(i['public_issue']['instance_id'] for i in parent['issues'])
    selection = json.loads((ROOT / 'config/cohorts/final_lite_mixed_100.selection.json').read_bytes())
    used.update(selection['development_exclusions'])
    # Older local issue descriptions/setup failures have already been inspected.
    # Exclude the entire local metadata pool to obtain genuinely new issue IDs.
    return used, known, parent


def declare():
    import pyarrow.parquet as pq
    from differential_feedback.benchmark_adapters import supported_patch
    membership = pq.read_table(DIRECTORY / 'swt.parquet', columns=['instance_id', 'repo', 'base_commit']).to_pylist()
    canonical = pq.read_table(DIRECTORY / 'swe.parquet').to_pylist()
    rows = {r['instance_id']: r for r in canonical}
    if len(rows) != len(canonical) or len({r['instance_id'] for r in membership}) != len(membership):
        raise ValueError('Duplicate benchmark IDs')
    used, known, parent = used_issues()
    quotas = Counter(i['public_issue']['repo'] for i in parent['issues'])
    groups = {repo: [] for repo in quotas}
    exclusions = Counter(); retained = []
    keys = ('instance_id', 'repo', 'base_commit', 'problem_statement', 'patch', 'test_patch',
            'FAIL_TO_PASS', 'PASS_TO_PASS', 'version', 'environment_setup_commit', 'created_at')
    for member in membership:
        ident = member['instance_id']
        if ident not in rows:
            raise ValueError('SWT issue missing from canonical source')
        row = rows[ident]
        if any(row[k] != member[k] for k in ('repo', 'base_commit')):
            raise ValueError('SWT/canonical issue binding differs')
        if ident in used or ident in known:
            exclusions['previously_used_or_locally_catalogued'] += 1; continue
        if row['repo'] not in quotas:
            exclusions['repository_not_in_previous_cohort'] += 1; continue
        if not re.fullmatch(r'[A-Za-z0-9_-]+__[A-Za-z0-9_-]+-[0-9]+', ident):
            raise ValueError('Unsafe benchmark identifier')
        if not supported_patch(row['repo'], row['patch']):
            exclusions['outside_existing_patch_adapter'] += 1; continue
        clean = {k: row[k] for k in keys if k in row}
        retained.append(clean); groups[row['repo']].append(ident)
    rng = random.Random(SEED)
    for repo in sorted(groups):
        groups[repo].sort(); rng.shuffle(groups[repo])
    declaration = dict(version=1, seed=SEED, target_issues=100,
        policy='Same repository counts as the previous 100. First setup-qualified issues in each seeded repository queue. No generated outcomes or control applicability used.',
        sources={k: dict(dataset=v[0], revision=v[1], parquet_sha256=digest(DIRECTORY / (k + '.parquet'))) for k, v in SOURCES.items()},
        parent_inputs_sha256=digest(ROOT / 'runs/final-evaluation/lite_mixed_100/frozen-inputs.json'),
        used_issue_ids=sorted(used), additional_local_catalogue_exclusions=sorted(known - used),
        repository_targets=dict(quotas), candidate_counts={k: len(v) for k, v in groups.items()},
        candidate_queues=groups, exclusions=dict(exclusions), swt_population=len(membership),
        canonical_population=len(canonical), api_calls=0, status='declared_not_environment_qualified')
    save_once(DIRECTORY / 'canonical-candidates.json', sorted(retained, key=lambda r: r['instance_id']))
    declaration['canonical_candidates_sha256'] = digest(DIRECTORY / 'canonical-candidates.json')
    save_once(DIRECTORY / 'selection.json', declaration)
    print(json.dumps({k: declaration[k] for k in ('swt_population', 'canonical_population', 'repository_targets', 'candidate_counts', 'exclusions', 'status')}, indent=2))


def main():
    if (ROOT / "runs/storage-recovery/cancel-fresh-20261129/CANCELLED.json").exists():
        raise SystemExit("Fresh 20/100 batches were cancelled by the user; use the original 100-issue study.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=['fetch', 'declare'])
    args = parser.parse_args()
    (fetch if args.phase == 'fetch' else declare)()


if __name__ == '__main__':
    main()
