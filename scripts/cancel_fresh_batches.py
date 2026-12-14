"""Remove only cancelled fresh-batch Docker images; retain original study evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'runs/storage-recovery/cancel-fresh-20261129'
FRESH = ROOT / 'runs/benchmark-intake/fresh_swt_20261129'


def command(args, timeout=120):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout)


def read(path):
    return json.loads(path.read_bytes())


def save(name, value):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def plan():
    bundle = ROOT / 'runs/final-evaluation/lite_mixed_100/frozen-inputs.json'
    original = read(bundle)['issues']
    assert len(original) == 100
    protected = {item['image_id'] for item in original}
    original_ids = {item['public_issue']['instance_id'] for item in original}
    for ident in original_ids:
        report = read(ROOT / 'runs/final-evaluation/lite_mixed_100/environments' / (ident + '.json'))
        protected.update(report[k] for k in ('image_id', 'base_image_id') if report.get(k))
    fresh_ids = {r['instance_id'] for r in read(FRESH / 'canonical-candidates.json')} - original_ids
    tags = {'swebench/sweb.eval.x86_64.' + ident.replace('__', '_1776_') + ':latest' for ident in fresh_ids}
    fresh_images = set()
    for directory in (FRESH, ROOT / 'runs/benchmark-intake/fresh_swt100_20261129_v1'):
        for path in directory.rglob('*.json'):
            try:
                value = read(path)
            except (ValueError, OSError):
                continue
            # Only issue-bound own images, never donor/base IDs or frozen lists.
            if isinstance(value, dict) and value.get('instance_id') in fresh_ids:
                image = value.get('image_id')
                if isinstance(image, str) and image.startswith('sha256:'):
                    fresh_images.add(image)
    result = command(['docker', 'image', 'ls', '-aq', '--no-trunc'])
    result.check_returncode()
    image_ids = sorted(set(result.stdout.split()))
    inspected = command(['docker', 'image', 'inspect', *image_ids])
    inspected.check_returncode()
    images = json.loads(inspected.stdout)
    candidates = []
    for item in images:
        image = item['Id']
        image_tags = item.get('RepoTags') or []
        reasons = []
        if image in fresh_images:
            reasons.append('cancelled issue environment receipt')
        if any(tag in tags for tag in image_tags):
            reasons.append('official image for a fresh-pool issue')
        if any(tag.startswith(('cs527-fresh100:', 'cs527-fresh-source:')) for tag in image_tags):
            reasons.append('fresh source environment tag')
        if reasons and image not in protected:
            candidates.append(dict(image_id=image, tags=image_tags, size_bytes=item['Size'], reasons=reasons))
    present = {item['Id'] for item in images}
    missing = sorted({item['image_id'] for item in original} - present)
    if missing:
        raise RuntimeError('Original study images already unavailable: ' + str(missing))
    return dict(original_bundle_sha256=hashlib.sha256(bundle.read_bytes()).hexdigest(),
                protected_image_ids=sorted(protected), original_issue_count=100,
                candidates=candidates, action='Remove exact cancelled images without force; preserve original 100 and all records')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    current = plan()
    path = OUT / 'plan.json'
    if not args.execute:
        save('plan.json', current)
        print(json.dumps({'images_to_remove': len(current['candidates']), 'original_issues_protected': 100,
                          'image_sizes_gb_not_unique_storage': round(sum(i['size_bytes'] for i in current['candidates']) / 1e9, 2)}))
        return
    approved = read(path)
    if current != approved:
        raise RuntimeError('Inventory changed since the removal plan was generated')
    containers = command(['docker', 'ps', '-aq'])
    containers.check_returncode()
    ids = containers.stdout.split()
    if ids:
        details = command(['docker', 'container', 'inspect', *ids])
        details.check_returncode()
        used = {item['Image'] for item in json.loads(details.stdout)}
        if used & {i['image_id'] for i in current['candidates']}:
            raise RuntimeError('A container still references a cancelled image; no removal started')
    receipts = []
    for item in current['candidates']:
        # Remove every exact tag only after rechecking its immutable ID.
        for tag in item['tags']:
            probe = command(['docker', 'image', 'inspect', tag, '--format', '{{.Id}}'])
            if probe.returncode or probe.stdout.strip() != item['image_id']:
                raise RuntimeError('Image binding changed: ' + tag)
        targets = item['tags'] or [item['image_id']]
        result = command(['docker', 'image', 'rm', *targets])
        receipts.append(dict(image_id=item['image_id'], targets=targets,
                             returncode=result.returncode, output=(result.stdout + result.stderr)[-6000:]))
        save('removal-receipts.json', receipts)
        print(json.dumps({'removed': len(receipts), 'total': len(current['candidates']), 'returncode': result.returncode}), flush=True)
        if result.returncode:
            raise RuntimeError('Exact image removal failed; see receipt')
    available = command(['docker', 'image', 'ls', '-aq', '--no-trunc'])
    available.check_returncode()
    present = set(available.stdout.split())
    bundle = read(ROOT / 'runs/final-evaluation/lite_mixed_100/frozen-inputs.json')
    missing = sorted({i['image_id'] for i in bundle['issues']} - present)
    save('verification.json', dict(original_issue_count=100, missing_original_images=missing,
                                    cancelled_images_still_present=sorted({i['image_id'] for i in current['candidates']} & present)))
    if missing:
        raise RuntimeError('Original image verification failed')


if __name__ == '__main__':
    main()
