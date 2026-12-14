"""Pinned fixed-revision inputs, kept outside the generation path.

Gold patch text is read only after generation has ended. It must never be
included in model prompts, revision feedback, or buggy-image execution.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re

from .approved_issues import ApprovedIssue
from .candidate import parse_candidate_object, parse_target_candidate_object
from .dataset import MAX_METADATA_BYTES
from .metrics import IssueResult
from .openai_generation import FIRST_RUN_INPUT_USD_PER_MILLION, FIRST_RUN_OUTPUT_USD_PER_MILLION
from .run_records import accepted_run_to_issue_result
from .spend_ledger import SpendLedger


PILOT_INSTANCE_ID = "pytest-dev__pytest-7432"
PILOT_BASE_COMMIT = "e6e300e729dd33956e5448d8be9a0b1540b4e53a"
PILOT_PATCH_SHA256 = "fe1bcec846085b964928724c5e75591b1e0280ef37dd9cdb7faf31a89cfcf062"
FIXED_PATCH_SHA256 = {
    PILOT_INSTANCE_ID: PILOT_PATCH_SHA256,
    "pytest-dev__pytest-7373": "1bba788edb0fbb9bdc5dbfe0b0bc0010211897a71d4a495b357ce73f4fef67ab",
    "pytest-dev__pytest-5413": "34f5b421e92cf10334e75169f11e7f4a6e20cec510e6b679d26eb455e093e53f",
    "pytest-dev__pytest-7168": "6461134e72ddd5997decb656090500402441f32d12bc9f583a9bce0e2f3e806b",
    "pytest-dev__pytest-5221": "be5549ceff2ee5643ad3743e8919241e16ebf9549c79c68cd56a0ee3aaaf666b",
}
FIXED_SOURCE_BINDINGS = {
    PILOT_INSTANCE_ID: (
        PILOT_BASE_COMMIT,
        "sha256:8c3e3a3b9bc22d51c79424211e1e4e659d753b2f5eb6e434abf1a334dd7ef252",
    ),
    "pytest-dev__pytest-7373": (
        "7b77fc086aab8b3a8ebc890200371884555eea1e",
        "sha256:0e5b13193f2da19007126d1828b7da0de608aea304caaee24c5014276451a8e0",
    ),
    "pytest-dev__pytest-5413": (
        "450d2646233c670654744d3d24330b69895bb9d2",
        "sha256:98eafe74dbb80c8b1f92ba44d2c9fbee5c16f763167193a8af91645ea06d1d71",
    ),
    "pytest-dev__pytest-7168": (
        "4787fd64a4ca0dba5528b5651bddd254102fe9f3",
        "sha256:366912c016c578c45662a842d305fbd94ab8e7b5ccc6328fab388d4e7dda66d8",
    ),
    "pytest-dev__pytest-5221": (
        "4a2fdce62b73944030cff9b3e52862868ca9584d",
        "sha256:c190b1e0539cef0e292e5c6e6219734f298d1bdee17189e497c5b116d8c0ca7f",
    ),
}
# The spend journal authenticates request metadata and usage, not response text.
# Audit and add each accepted run explicitly before using a benchmark gold fix.
PILOT_RUN_SHA256_ALLOWLIST = frozenset({
    "06796c6ed787d0b0b111086389af0ca27e841ff1b20f1117fd3d3ef1e488bc46",
    "86f9b56c615a25d6eece6fdf46a38641bc7f70653d3be2224d86d0baf308bb23",
})
_HASH = re.compile(r"[0-9a-f]{64}\Z")


@dataclass(frozen=True)
class FrozenFixedInput:
    result: IssueResult
    source_run_sha256: str
    target_sha256: str
    target_source: str


def verify_fixed_binding(approved: ApprovedIssue) -> str:
    """Reject registry drift before reading any gold data or starting Docker."""
    expected = FIXED_SOURCE_BINDINGS.get(approved.instance_id)
    patch_hash = FIXED_PATCH_SHA256.get(approved.instance_id)
    if expected is not None and patch_hash is not None:
        if (approved.base_commit, approved.image_id) != expected \
                or (approved.fixed_patch_sha256 is not None
                    and approved.fixed_patch_sha256 != patch_hash):
            raise ValueError("approved issue differs from the audited fixed source binding")
        return patch_hash
    if approved.fixed_patch_sha256 is None or not _HASH.fullmatch(approved.fixed_patch_sha256):
        raise ValueError("issue has no audited fixed patch binding")
    return approved.fixed_patch_sha256


def load_fixed_patch(metadata_path: Path, approved: ApprovedIssue) -> str:
    """Read only an exact pinned gold fix after generation, never the gold test."""
    expected_hash = verify_fixed_binding(approved)
    if metadata_path.stat().st_size > MAX_METADATA_BYTES:
        raise ValueError("benchmark metadata exceeds the size limit")
    rows = json.loads(metadata_path.read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        raise ValueError("benchmark metadata must be an array")
    matches = [row for row in rows if isinstance(row, dict)
               and row.get("instance_id") == approved.instance_id]
    if len(matches) != 1:
        raise ValueError("fixed issue must appear exactly once")
    row = matches[0]
    patch = row.get("patch")
    if row.get("repo") != approved.repo or row.get("base_commit") != approved.base_commit \
            or not isinstance(patch, str) or len(patch.encode("utf-8")) > 20_000 \
            or hashlib.sha256(patch.encode("utf-8")).hexdigest() != expected_hash:
        raise ValueError("gold patch or base revision differs from the pinned fixture")
    return patch


def read_frozen_digest(run_path: Path) -> str | None:
    """Read run-one's exact accepted-artifact digest, if this is a new run."""
    digest_path = run_path.with_suffix(".sha256")
    if not digest_path.is_file():
        return None
    if digest_path.stat().st_size > 66:
        raise ValueError("frozen run digest is oversized")
    digest = digest_path.read_text(encoding="ascii").strip()
    if not _HASH.fullmatch(digest):
        raise ValueError("frozen run digest is malformed")
    return digest


def freeze_accepted_target(source_bytes: bytes, ledger: SpendLedger, *,
                           expected_issue_id: str = PILOT_INSTANCE_ID,
                           expected_base_commit: str | None = None,
                           expected_image_id: str | None = None,
                           frozen_sha256: str | None = None) -> FrozenFixedInput:
    """Re-audit a paid, buggy-accepted run before any fixed execution.

    New runs need an exact digest saved by the run-one CLI at creation time.
    The two historical pilot artifacts retain their explicit hash allowlist.
    """
    if len(source_bytes) > 1_000_000:
        raise ValueError("run artifact exceeds the size limit")
    source_hash = hashlib.sha256(source_bytes).hexdigest()
    legacy_pilot = expected_issue_id == PILOT_INSTANCE_ID \
        and source_hash in PILOT_RUN_SHA256_ALLOWLIST
    if not legacy_pilot and frozen_sha256 != source_hash:
        raise ValueError("run artifact is not a frozen accepted run")
    data = json.loads(source_bytes)
    if not isinstance(data, dict):
        raise ValueError("run artifact must be a JSON object")
    if not legacy_pilot and (data.get("base_commit") != expected_base_commit
                             or data.get("image_id") != expected_image_id):
        raise ValueError("run image or base revision differs from approved binding")
    result = accepted_run_to_issue_result(data)
    if result.instance_id != expected_issue_id:
        raise ValueError("run issue differs from the pinned fixed issue")
    for attempt in data["attempts"]:
        analysis = attempt["analysis"]
        usage = analysis["usage"]
        cost = (usage["input_tokens"] * FIRST_RUN_INPUT_USD_PER_MILLION
                + usage["output_tokens"] * FIRST_RUN_OUTPUT_USD_PER_MILLION) / 1_000_000
        request_hash = attempt.get("request_sha256")
        if not isinstance(request_hash, str) or not _HASH.fullmatch(request_hash) \
                or not ledger.has_settled_response(result.instance_id, request_hash,
                                                   analysis.get("response_id"), cost):
            raise ValueError("run attempt has no matching settled request in the spend ledger")
    candidate_data = data["attempts"][-1]["analysis"]["candidate"]
    if result.configuration == "baseline":
        candidate = parse_target_candidate_object(candidate_data)
    else:
        candidate = parse_candidate_object(candidate_data)
    source = candidate.target_test
    return FrozenFixedInput(
        result=result,
        source_run_sha256=source_hash,
        target_sha256=hashlib.sha256(source.encode("utf-8")).hexdigest(),
        target_source=source,
    )
