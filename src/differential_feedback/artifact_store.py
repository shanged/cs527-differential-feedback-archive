"""Durable, first-run-safe persistence for paid generation artifacts."""

from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
from uuid import uuid4
from typing import Any


_NAME = re.compile(r"[A-Za-z0-9_.-]{1,180}\.json\Z")


def save_generation_run(directory: Path, name: str, run: dict[str, Any]) -> Path:
    """Publish a complete JSON run; accepted runs also get a frozen digest.

    Temporary files are ignored by first-run selection. The digest is
    published before the final JSON, so a visible accepted JSON always has
    its digest. If the process dies before publication, the paid ledger still
    blocks automatic retry until the missing artifact is investigated.
    """
    if not isinstance(name, str) or not _NAME.fullmatch(name) or \
            not isinstance(run, dict):
        raise ValueError("invalid generation artifact")
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("generation directory is missing or linked")
    encoded = (json.dumps(run, indent=2, default=lambda value: value.value)
               + "\n").encode("utf-8")
    if len(encoded) > 1_000_000:
        raise ValueError("generation artifact exceeds the collector size limit")
    accepted = run.get("status") == "accepted_on_buggy_revision"
    target = directory / name
    digest = target.with_suffix(".sha256")
    temporary = directory / f".{name}.{uuid4().hex}.pending"
    digest_temporary = directory / f".{name}.{uuid4().hex}.digest-pending"
    if target.exists() or target.is_symlink() or digest.exists() or digest.is_symlink():
        raise FileExistsError("generation artifact destination already exists")
    published_digest = False
    try:
        with temporary.open("xb") as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        if accepted:
            with digest_temporary.open("xb") as handle:
                handle.write((sha256(encoded).hexdigest() + "\n").encode("ascii"))
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(digest_temporary, digest)
            published_digest = True
        os.replace(temporary, target)
        return target
    finally:
        temporary.unlink(missing_ok=True)
        digest_temporary.unlink(missing_ok=True)
        if published_digest and not target.exists():
            digest.unlink(missing_ok=True)
