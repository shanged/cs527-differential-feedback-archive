"""Read-only readiness audit of the fresh development batch; no Docker or API calls."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

if sys.flags.optimize:
    raise RuntimeError('Run the readiness audit without -O so verification checks remain enabled.')

ROOT = Path(__file__).resolve().parents[1]
INTAKE = ROOT / 'runs/benchmark-intake/fresh_swt_20261129'
DIRECTORY = INTAKE / 'development20_v2'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def audit():
    pool = json.loads((INTAKE / 'selection.json').read_bytes())
    selection = json.loads((INTAKE / 'development20-selection.json').read_bytes())
    state = json.loads((DIRECTORY / 'readiness.json').read_bytes())
    assert digest(INTAKE / 'selection.json') == selection['parent_selection_sha256']
    assert digest(INTAKE / 'canonical-candidates.json') == pool['canonical_candidates_sha256']
    assert digest(INTAKE / 'development20-selection.json') == state['selection_sha256']
    implementation = json.loads((DIRECTORY / 'implementation.json').read_bytes())
    for relative, expected in implementation['implementation_sha256'].items():
        assert digest(ROOT / relative) == expected, relative
        assert digest(DIRECTORY / 'frozen-source' / relative) == expected, relative
    rows = {r['instance_id']: r for r in json.loads((INTAKE / 'canonical-candidates.json').read_bytes())}
    parent = json.loads((ROOT / 'runs/final-evaluation/lite_mixed_100/frozen-inputs.json').read_bytes())
    donor_rows = {r['instance_id']: r for r in json.loads(
        (ROOT.parent / 'research/issue2test/issue_to_test_generation/results/swt_lite_instances.json').read_bytes())}
    donor_rows.update(rows)
    donor_images = {i['public_issue']['instance_id']: i['image_id'] for i in parent['issues']}
    donor_images.update({i['instance_id']: i['image_id'] for i in state['issues']})
    excluded = set(pool['used_issue_ids']) | set(pool['additional_local_catalogue_exclusions'])
    counts = Counter(); seen = set()
    for issue in state['issues']:
        ident = issue['instance_id']; assert ident not in seen and ident not in excluded
        seen.add(ident); counts[issue['repo']] += 1
        report_path = DIRECTORY / 'environments' / (ident + '.json')
        report = json.loads(report_path.read_bytes()); row = rows[ident]
        assert digest(report_path) == issue['report_sha256']
        assert report['adapter_sha256'] == implementation['adapter_sha256']
        assert report['selection_sha256'] == state['selection_sha256']
        assert report['status'] == 'eligible'
        assert report['base_commit'] == row['base_commit'] == issue['base_commit']
        assert report['image_id'] == issue['image_id']
        assert report['production_patch_sha256'] == sha256(row['patch'].encode()).hexdigest()
        assert report['buggy_smoke']['outcome'] == report['fixed_smoke']['outcome'] == 'passed'
        assert report['buggy_reference']['ready'] and report['fixed_reference']['ready']
        assert digest(DIRECTORY / 'contexts' / (ident + '.json')) == issue['context_sha256'] == report['context_sha256']
        if 'cached_source_provenance' in report:
            relative = f'cached-source-images/{ident}/provenance.json'
            assert report['cached_source_provenance'] == relative
            receipt_path = DIRECTORY / relative
            assert digest(receipt_path) == report['cached_source_provenance_sha256']
            receipt = json.loads(receipt_path.read_bytes())
            donor = donor_rows[receipt['donor_instance_id']]
            assert row['repo'] == donor['repo'] == 'sympy/sympy'
            assert row['version'] == donor['version'] == receipt['version']
            assert row['environment_setup_commit'] == donor['environment_setup_commit'] == receipt['environment_setup_commit']
            assert receipt['donor_image_id'] == donor_images[donor['instance_id']] == report['base_image_id']
            assert receipt['image_id'] == issue['image_id'] and receipt['base_commit'] == row['base_commit']
            assert digest(receipt_path.parent / 'Dockerfile') == receipt['dockerfile_sha256']
            assert digest(receipt_path.parent / 'preparation-source.py') == receipt['preparation_source_sha256']
            assert digest(ROOT / 'scripts/finish_fresh_cached_sympy.py') == receipt['preparation_source_sha256']
    assert len(seen) == state['qualified']
    expected = {r: n for r, n in selection['repository_targets'].items() if n}
    complete = len(seen) == 20 and dict(counts) == expected
    assert complete == state['environment_ready']
    return dict(audit_passed=True, environment_ready=complete, qualified=len(seen),
                by_repository=dict(counts), unused_against_local_catalogue=True,
                reference_and_source_checks_verified=True, new_api_calls=0,
                note='Readiness/record audit, not generated-test performance or independent semantic review.')


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
