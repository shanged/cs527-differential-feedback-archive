"""Fail closed when a direct Python child drops the fixed checkout's imports.

The guard does not repair a candidate's environment or alter its arguments.
It marks evaluation inconclusive rather than scoring execution of buggy code
as a failure of the fixed revision. It is separate from buggy-run feedback.
"""
from __future__ import annotations


FIXED_SOURCE_PLUGIN = r'''
import os
from pathlib import Path
import re
import shlex
import subprocess
import pytest

_required = os.environ.get("DIFF_FIXED_REQUIRED_PATH", "")
_marker = os.environ.get("DIFF_FIXED_GUARD_PATH", "")
_original = None
_guarded = None

def _python_launch(argv):
    if isinstance(argv, str):
        try:
            argv = shlex.split(argv)
        except ValueError:
            return False, False
    if not isinstance(argv, (list, tuple)) or not argv or not isinstance(argv[0], (str, bytes, os.PathLike)):
        return False, False
    name = os.path.basename(os.fsdecode(argv[0]))
    python = re.fullmatch(r"python(?:[0-9]+(?:\.[0-9]+)?)?(?:\.exe)?", name) is not None
    recognized = python or name in {"pytest", "py.test"}
    isolated = False
    if python:
        skip_value = False
        for value in argv[1:]:
            if skip_value:
                skip_value = False
                continue
            if not isinstance(value, str) or value in {"-m", "-c", "--"} or not value.startswith("-"):
                break
            if value in {"-W", "-X", "--check-hash-based-pycs"}:
                skip_value = True
                continue
            if value.startswith(("-W", "-X")):
                continue
            if value in {"--isolated", "--ignore-environment"} or (
                    not value.startswith("--") and any(c in value[1:] for c in "IE")):
                isolated = True
    return recognized, isolated

def _bound_pythonpath(path):
    if not _required or not isinstance(path, str):
        return False
    if path == _required or path.startswith(_required + os.pathsep):
        return True
    # A candidate may prepend the already imported, patched pytest source root
    # while preserving the complete inherited guard/source path. Permit only
    # absolute entries resolving to roots already in that trusted path. Never
    # admit an arbitrary shadow directory or infer safety from a substring.
    if len(path) > 32768:
        return False
    required = _required.split(os.pathsep)
    parts = path.split(os.pathsep)
    if len(parts) > 128 or any(not part or not os.path.isabs(part) for part in required):
        return False
    try:
        trusted = {os.path.realpath(part) for part in required}
        for start in range(1, len(parts) - len(required) + 1):
            if parts[start:start + len(required)] != required:
                continue
            if all(part and os.path.isabs(part) and os.path.realpath(part) in trusted
                   for part in parts[:start]):
                return True
    except (OSError, TypeError, ValueError):
        pass
    return False

def _check(args, kwargs):
    argv = args[0] if args else kwargs.get("args")
    recognized, isolated = _python_launch(argv)
    if not recognized:
        return
    environment = kwargs.get("env", args[10] if len(args) > 10 else None)
    environment = os.environ if environment is None else environment
    path = environment.get("PYTHONPATH", "") if hasattr(environment, "get") else ""
    shell = kwargs.get("shell", args[8] if len(args) > 8 else False)
    cwd = kwargs.get("cwd", args[9] if len(args) > 9 else None)
    try:
        cwd = os.path.realpath(os.getcwd() if cwd is None else os.fsdecode(cwd))
        original_root = os.path.realpath("/testbed")
        original_checkout = os.path.commonpath([cwd, original_root]) == original_root
    except (OSError, TypeError, ValueError):
        original_checkout = True
    valid = (_bound_pythonpath(path)
             and not isolated and not shell and not original_checkout)
    if not valid:
        Path(_marker).write_text("unbound", encoding="ascii")
        raise RuntimeError("fixed_source_binding_missing: inherit the parent Python import environment")

@pytest.hookimpl(trylast=True)
def pytest_configure(config):
    global _original, _guarded
    if not _required or not _marker:
        raise RuntimeError("fixed source guard configuration missing")
    Path(_marker).write_text("ready", encoding="ascii")
    # Capture after trace plugins configure so both wrappers remain active.
    _original = subprocess.Popen
    class BoundPopen(_original):
        def __init__(self, *args, **kwargs):
            _check(args, kwargs)
            super().__init__(*args, **kwargs)
    _guarded = BoundPopen
    subprocess.Popen = _guarded

@pytest.hookimpl(tryfirst=True)
def pytest_unconfigure(config):
    if _original is not None and subprocess.Popen is _guarded:
        subprocess.Popen = _original
'''


def make_fixed_guard_bootstrap(original: str) -> str:
    """Version the evaluation bootstrap; keep archived legacy script bytes."""
    command = '            command = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"]'
    initialize = command + '''
            guard_path = Path(temp) / "fixed-source-guard.txt"
            plugin = Path(temp) / "diff_fixed_source_guard.py"
            plugin.write_text(data["fixed_guard_plugin"], encoding="utf-8")
            env["PYTHONPATH"] = temp + os.pathsep + env.get("PYTHONPATH", "")
            env["DIFF_FIXED_REQUIRED_PATH"] = env["PYTHONPATH"]
            env["DIFF_FIXED_GUARD_PATH"] = str(guard_path)
            command += ["-p", "diff_fixed_source_guard"]'''
    trace_path = '                env["PYTHONPATH"] = temp + os.pathsep + env.get("PYTHONPATH", "")'
    trace_once = ('                if not env.get("PYTHONPATH", "").startswith(temp + os.pathsep):\n'
                  '                    env["PYTHONPATH"] = temp + os.pathsep + env.get("PYTHONPATH", "")')
    check_report = '        if not report.is_file():'
    check_guard = '''        if not guard_path.is_file() or guard_path.stat().st_size > 16:
            emit("infrastructure", reason="fixed_source_guard_missing")
            sys.exit(0)
        if guard_path.read_text(encoding="ascii") != "ready":
            emit("infrastructure", reason="fixed_nested_source_unbound")
            sys.exit(0)
'''+check_report
    for before, after in ((trace_path, trace_once), (command, initialize), (check_report, check_guard)):
        if original.count(before) != 1:
            raise ValueError("fixed source guard bootstrap anchor changed")
        original = original.replace(before, after, 1)
    return original
