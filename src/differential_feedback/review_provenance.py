"""Hash-bound, self-declared reviewer provenance for a study worksheet."""

from __future__ import annotations

from hashlib import sha256
import json
import re


_SHA = re.compile(r"[0-9a-f]{64}\Z")


def _reviewer(review_bytes: bytes) -> str:
    if len(review_bytes) > 500_000:
        raise ValueError("review provenance source is oversized")
    rows = [json.loads(line) for line in review_bytes.decode("utf-8").splitlines()
            if line.strip()]
    if not rows or any(not isinstance(row, dict) for row in rows):
        raise ValueError("review provenance needs object rows")
    names = {row.get("reviewer") for row in rows}
    if len(names) != 1:
        raise ValueError("review provenance needs one reviewer across all rows")
    name = names.pop()
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 100:
        raise ValueError("review provenance needs a named reviewer")
    return name.strip()


def build_review_provenance(manifest_sha256: str, worksheet_bytes: bytes,
                            review_bytes: bytes, review_kind: str) -> dict:
    if not isinstance(manifest_sha256, str) or not _SHA.fullmatch(manifest_sha256) \
            or review_kind not in {"ai", "human"} or len(worksheet_bytes) > 500_000:
        raise ValueError("invalid review provenance input")
    return {"version": 1, "manifest_sha256": manifest_sha256,
            "worksheet_sha256": sha256(worksheet_bytes).hexdigest(),
            "review_jsonl_sha256": sha256(review_bytes).hexdigest(),
            "review_kind_declared": review_kind, "reviewer": _reviewer(review_bytes),
            "stage_order_evidence": "not_verified_by_software"}


def validate_review_provenance(data: object, manifest_sha256: str,
                               review_bytes: bytes,
                               worksheet_bytes: bytes | None = None) -> dict:
    expected = {"version", "manifest_sha256", "worksheet_sha256",
                "review_jsonl_sha256", "review_kind_declared", "reviewer",
                "stage_order_evidence"}
    if not isinstance(data, dict) or set(data) != expected \
            or type(data["version"]) is not int or data["version"] != 1 \
            or data["manifest_sha256"] != manifest_sha256 \
            or data["review_jsonl_sha256"] != sha256(review_bytes).hexdigest() \
            or not isinstance(data["worksheet_sha256"], str) \
            or not _SHA.fullmatch(data["worksheet_sha256"]) \
            or data["review_kind_declared"] not in {"ai", "human"} \
            or data["reviewer"] != _reviewer(review_bytes) \
            or data["stage_order_evidence"] != "not_verified_by_software":
        raise ValueError("review provenance differs from source-bound review")
    if worksheet_bytes is not None and (len(worksheet_bytes) > 500_000
                                         or sha256(worksheet_bytes).hexdigest() !=
                                         data["worksheet_sha256"]):
        raise ValueError("archived review worksheet differs from provenance")
    return data
