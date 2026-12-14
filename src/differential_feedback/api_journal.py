"""Exclusive per-request diagnostics; completed responses precede settlement."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re


def prepare_archive(parent: Path) -> Path:
    parent = parent.absolute()
    for part in (parent, *parent.parents):
        if part.is_symlink() or part.resolve(strict=False) != part:
            raise ValueError('API archive ancestor is linked')
    directory = parent / 'request_records'
    if directory.is_symlink() or directory.exists() and not directory.is_dir():
        raise ValueError('API archive is linked or invalid')
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def archive_call(directory: Path, request_id: str, stage: str, record: dict, secret: str) -> Path:
    if not re.fullmatch(r'[0-9a-f]{32}', request_id) or stage not in {'request', 'response', 'failure'}:
        raise ValueError('invalid API archive identity')
    if directory.is_symlink() or directory.resolve(strict=True) != directory.absolute():
        raise ValueError('API archive directory changed')
    def scrub(value):
        if isinstance(value, str):
            return value.replace(secret, '[REDACTED_API_KEY]')
        if isinstance(value, dict):
            return {scrub(key): scrub(item) for key, item in value.items()}
        if isinstance(value, list):
            return [scrub(item) for item in value]
        return value
    raw = (json.dumps(scrub(record), ensure_ascii=True, allow_nan=False,
                      sort_keys=True, indent=2) + '\n').encode('ascii')
    if len(raw) > 12000000:
        raise ValueError('API archive record exceeds size limit')
    path = directory / f'{request_id}.{stage}.json'
    # Never overwrite the first evidence, including a truncated interrupted write.
    with path.open('xb') as output:
        output.write(raw);output.flush();os.fsync(output.fileno())
    return path
