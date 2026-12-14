"""Audited issue/image bindings for the narrow live pytest runner.

Editing the registry is an onboarding step, not an automatic discovery path.
The CLI independently checks the public benchmark record and the image's
source tree before a model request can be sent.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import re


_INSTANCE = re.compile(r"pytest-dev__pytest-[0-9]+\Z")
_COMMIT = re.compile(r"[0-9a-f]{40}\Z")
_IMAGE = re.compile(r"sha256:[0-9a-f]{64}\Z")
_PATCH_HASH = re.compile(r"[0-9a-f]{64}\Z")
MAX_REGISTRY_BYTES = 256_000


@dataclass(frozen=True)
class ApprovedIssue:
    instance_id: str
    repo: str
    base_commit: str
    image_id: str
    runner: str
    fixed_patch_sha256: str | None = None


def load_approved_issue(path: Path, instance_id: str) -> ApprovedIssue:
    """Load one exact, schema-checked binding; never accept mutable image tags."""
    if not isinstance(instance_id, str) or not _INSTANCE.fullmatch(instance_id):
        raise ValueError("unsupported issue ID for the pytest runner")
    if path.stat().st_size > MAX_REGISTRY_BYTES:
        raise ValueError("approved issue registry exceeds its size limit")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) != {"version", "issues"} \
            or type(data["version"]) is not int or data["version"] != 1 \
            or not isinstance(data["issues"], list) or not 1 <= len(data["issues"]) <= 500:
        raise ValueError("invalid approved issue registry format")
    seen: set[str] = set()
    selected: ApprovedIssue | None = None
    required = {"instance_id", "repo", "base_commit", "image_id", "runner"}
    for row in data["issues"]:
        if not isinstance(row, dict) or set(row) not in (required, required | {"fixed_patch_sha256"}) \
                or not all(isinstance(row[key], str) for key in required) \
                or not _INSTANCE.fullmatch(row["instance_id"]) \
                or row["repo"] != "pytest-dev/pytest" \
                or not _COMMIT.fullmatch(row["base_commit"]) \
                or not _IMAGE.fullmatch(row["image_id"]) \
                or row["runner"] != "pytest_standalone_v1" \
                or ("fixed_patch_sha256" in row and
                    (not isinstance(row["fixed_patch_sha256"], str)
                     or not _PATCH_HASH.fullmatch(row["fixed_patch_sha256"]))):
            raise ValueError("registry contains an unsupported or invalid issue binding")
        if row["instance_id"] in seen:
            raise ValueError("registry contains a duplicate issue ID")
        seen.add(row["instance_id"])
        if row["instance_id"] == instance_id:
            selected = ApprovedIssue(**row)
    if selected is None:
        raise ValueError("issue is not approved for live execution")
    return selected
