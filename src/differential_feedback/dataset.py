from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
import re


MAX_METADATA_BYTES = 10_000_000


def benchmark_metadata_path(root: Path, instance_id: str) -> Path:
    """Resolve explicit hash-pinned supplemental metadata; preserve legacy rows.

    Only direct files in config/benchmark_metadata are admitted. Supplemental
    entries may not shadow legacy instances. Public callers still project the
    same four fields; official fixes stay behind the existing fixed-only API.
    """
    root = root.resolve(strict=True)
    legacy = root.parent / 'research/issue2test/issue_to_test_generation/results/swt_lite_instances.json'
    directory = root / 'config/benchmark_metadata'
    catalog = directory / 'index.json'
    if not catalog.exists() and not catalog.is_symlink():
        return legacy
    if (root / 'config').is_symlink() or directory.is_symlink() or catalog.is_symlink() or not catalog.is_file() or catalog.stat().st_size > 100000:
        raise ValueError('benchmark metadata catalog is linked or oversized')
    data = json.loads(catalog.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or set(data) != {'version', 'entries'} or type(data['version']) is not int \
            or data['version'] != 1 or not isinstance(data['entries'], list) or len(data['entries']) > 500:
        raise ValueError('invalid benchmark metadata catalog')
    entries = {}
    for entry in data['entries']:
        if not isinstance(entry, dict) or set(entry) != {'instance_id', 'metadata_file', 'sha256'} \
                or any(not isinstance(entry[k], str) for k in entry) \
                or not re.fullmatch(r'pytest-dev__pytest-[1-9][0-9]{0,9}', entry['instance_id']) \
                or not re.fullmatch(r'[a-z][a-z0-9_]{0,79}\.json', entry['metadata_file']) \
                or entry['metadata_file'] == 'index.json' \
                or not re.fullmatch(r'[0-9a-f]{64}', entry['sha256']) or entry['instance_id'] in entries:
            raise ValueError('invalid or duplicate benchmark metadata entry')
        entries[entry['instance_id']] = entry
    if instance_id not in entries:
        return legacy
    if legacy.is_symlink() or not legacy.is_file() or legacy.stat().st_size > MAX_METADATA_BYTES:
        raise ValueError('legacy metadata is unavailable, linked or oversized')
    old = json.loads(legacy.read_text(encoding='utf-8'))
    if not isinstance(old, list) or any(not isinstance(row, dict) for row in old):
        raise ValueError('invalid legacy benchmark metadata')
    if any(row.get('instance_id') == instance_id for row in old):
        raise ValueError('supplemental metadata cannot shadow a legacy instance')
    entry = entries[instance_id]; path = directory / entry['metadata_file']
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_METADATA_BYTES \
            or path.resolve(strict=True).parent != directory.resolve(strict=True):
        raise ValueError('supplemental metadata path is unavailable or unsafe')
    if sha256(path.read_bytes()).hexdigest() != entry['sha256']:
        raise ValueError('supplemental benchmark metadata differs from its frozen hash')
    public = load_public_issue_context(path, instance_id)
    if public.repo != 'pytest-dev/pytest' or not re.fullmatch(r'[0-9a-f]{40}', public.base_commit):
        raise ValueError('supplemental issue has an unsupported repository or commit')
    return path


def benchmark_metadata_paths(root: Path) -> tuple[Path, ...]:
    """Enumerate verified sources for public issue resolution, without merging files."""
    legacy = benchmark_metadata_path(root, '__catalog_validation__')
    catalog = root / 'config/benchmark_metadata/index.json'
    if not catalog.exists():
        return (legacy,)
    data = json.loads(catalog.read_text(encoding='utf-8'))
    paths = [legacy]
    for entry in data['entries']:
        path = benchmark_metadata_path(root, entry['instance_id'])
        if path not in paths:
            paths.append(path)
    return tuple(paths)


@dataclass(frozen=True)
class PublicIssueContext:
    """Fields permitted in generation context; no gold fix or test patch."""

    instance_id: str
    repo: str
    base_commit: str
    problem_statement: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


def load_public_issue_context(metadata_path: Path, instance_id: str) -> PublicIssueContext:
    """Project only allowlisted issue fields from benchmark metadata."""

    if metadata_path.stat().st_size > MAX_METADATA_BYTES:
        raise ValueError("Benchmark metadata exceeds the configured size limit")
    entries = json.loads(metadata_path.read_text(encoding="utf-8"))
    if not isinstance(entries, list):
        raise ValueError("Benchmark metadata must be a JSON array")
    matches = [item for item in entries if isinstance(item, dict) and item.get("instance_id") == instance_id]
    if len(matches) != 1:
        raise ValueError(f"Expected one record for {instance_id!r}; found {len(matches)}")
    item = matches[0]
    allowed = ("instance_id", "repo", "base_commit", "problem_statement")
    if any(not isinstance(item.get(key), str) or not item[key].strip() for key in allowed):
        raise ValueError("Selected issue has missing or invalid public fields")
    return PublicIssueContext(**{key: item[key] for key in allowed})
