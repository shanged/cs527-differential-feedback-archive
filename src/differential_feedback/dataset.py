from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path


MAX_METADATA_BYTES = 10_000_000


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
