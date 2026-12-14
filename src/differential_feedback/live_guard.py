"""Prevent a manual paid run from entering an active study batch."""

from __future__ import annotations

from contextlib import contextmanager
import os
from pathlib import Path
from typing import Iterator


class LiveGenerationLockError(ValueError):
    """A paid generation cannot safely claim the shared live lock."""


def require_batch_owner(lock_path: Path, owner_pid: str | None) -> None:
    """Allow no lock, or the batch's own child; reject all other callers."""
    if not lock_path.exists() and not lock_path.is_symlink():
        return
    try:
        valid = (not lock_path.is_symlink() and lock_path.stat().st_size <= 100
                 and isinstance(owner_pid, str) and owner_pid.isdecimal()
                 and lock_path.read_text(encoding="ascii").strip() == f"pid={owner_pid}")
    except (OSError, UnicodeError):
        valid = False
    if not valid:
        raise LiveGenerationLockError("another batch owns live generation")


@contextmanager
def paid_generation_lock(lock_path: Path, owner_pid: str | None) -> Iterator[None]:
    """Hold the shared live lock for a manual arm, or use the batch owner's lock."""
    if lock_path.parent.is_symlink() or not lock_path.parent.is_dir():
        raise LiveGenerationLockError("generation directory is missing or linked")
    if owner_pid is not None:
        if not lock_path.exists() and not lock_path.is_symlink():
            raise LiveGenerationLockError("batch owner marker has no live lock")
        require_batch_owner(lock_path, owner_pid)
        yield
        return
    try:
        handle = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise LiveGenerationLockError("another live generation owns the lock") from None
    try:
        os.write(handle, f"pid={os.getpid()}\n".encode("ascii"))
        os.fsync(handle)
        yield
    finally:
        os.close(handle)
        lock_path.unlink()
