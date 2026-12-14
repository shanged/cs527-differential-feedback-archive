"""One-test-per-container benchmark adapter.

The live CLI admits only registered immutable images and verifies their source
tree with a trusted smoke test before spending on generation. Each new image
still requires independent review of repository-specific runner assumptions.
"""

from __future__ import annotations

import json
import hashlib
import re
import time
import xml.etree.ElementTree as ET

from .candidate import PairCandidate, validate_candidate
from .container_plan import ContainerPlan
from .container_transport import run_fixed_python_container
from .junit import parse_junit_bytes
from .models import Outcome, PairObservation, TestExecution
from .xml_runtime import XML_PLUGIN_EXTENSION, append_xml_observations, make_xml_bootstrap, validate_xml_observations
from .fixed_source_guard import FIXED_SOURCE_PLUGIN, make_fixed_guard_bootstrap


_COMMIT = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?\Z")
_MAX_REPORT_BYTES = 250_000

# Loaded only by the v2 outer pytest process. It observes completed
# subprocess.run and direct Popen invocations of nested pytest without changing
# their argv, input, return value, or exception behavior. Absence of a record
# is not evidence that no nested run occurred.
_TRACE_PLUGIN = r'''
import json
import os
import re
import shlex
import subprocess
import threading

_original_run = subprocess.run
_original_popen = subprocess.Popen
_events = []
_events_lock = threading.Lock()
_run_state = threading.local()

def _pytest_argv(args):
    if isinstance(args, str):
        # Observe only a simple command line. Shell operators can launch more
        # than one process, so treating the string as one pytest run would
        # misattribute its return code.
        if any(char in args for char in "\n\r;&|<>`$"):
            return False
        try:
            args = shlex.split(args)
        except ValueError:
            return False
    if not isinstance(args, (list, tuple)) or not all(isinstance(x, str) for x in args):
        return False
    if not args:
        return False
    executable = os.path.basename(args[0])
    return (len(args) >= 3 and list(args[1:3]) == ["-m", "pytest"]
            and re.fullmatch(r"python(?:[0-9]+(?:\.[0-9]+)?)?(?:\.exe)?", executable) is not None
            or executable in ("pytest", "py.test"))

def _record(argv, returncode, stdout, stderr):
    if not _pytest_argv(argv):
        return
    output = stdout if stdout is not None else b""
    error = stderr if stderr is not None else b""
    if isinstance(output, bytes):
        output = output.decode("utf-8", "replace")
    if isinstance(error, bytes):
        error = error.decode("utf-8", "replace")
    if not isinstance(output, str):
        output = ""
    if not isinstance(error, str):
        error = ""
    # This is a bounded observation of pytest's own text, not a trusted count
    # of tests that actually ran. Quiet modes and uncaptured Popen output may
    # omit the collection banner entirely.
    collected = re.search(r"\bcollected ([0-9]{1,6}) items?\b", output + "\n" + error)
    reported_count = (int(collected.group(1)) if collected else
                      0 if returncode == 5 and re.search(
                          r"\bno tests ran\b", output + "\n" + error) else None)
    with _events_lock:
        if len(_events) < 8:
            event = {"returncode": returncode,
                     "output_tail": (output[-500:] + error[-500:])[-1000:]}
            if reported_count is not None:
                event["reported_collected_count"] = reported_count
            _events.append(event)

class _ObservedPopen(_original_popen):
    def __init__(self, *args, **kwargs):
        self._diff_argv = args[0] if args else kwargs.get("args")
        self._diff_recorded = False
        self._diff_communicating = False
        super().__init__(*args, **kwargs)

    def _record_once(self, stdout=None, stderr=None):
        if not self._diff_recorded and not getattr(_run_state, "depth", 0) \
                and self.returncode is not None:
            _record(self._diff_argv, self.returncode, stdout, stderr)
            self._diff_recorded = True

    def communicate(self, *args, **kwargs):
        self._diff_communicating = True
        try:
            stdout, stderr = super().communicate(*args, **kwargs)
        finally:
            self._diff_communicating = False
        self._record_once(stdout, stderr)
        return stdout, stderr

    def wait(self, *args, **kwargs):
        result = super().wait(*args, **kwargs)
        if not self._diff_communicating:
            self._record_once()
        return result

    def __exit__(self, *args, **kwargs):
        result = super().__exit__(*args, **kwargs)
        self._record_once()
        return result

def _observed_run(*args, **kwargs):
    argv = args[0] if args else kwargs.get("args")
    _run_state.depth = getattr(_run_state, "depth", 0) + 1
    try:
        try:
            result = _original_run(*args, **kwargs)
        except subprocess.CalledProcessError as exc:
            _record(argv, exc.returncode, exc.stdout, exc.stderr)
            raise
        _record(argv, result.returncode, result.stdout, result.stderr)
        return result
    finally:
        _run_state.depth -= 1

def pytest_configure(config):
    subprocess.Popen = _ObservedPopen
    subprocess.run = _observed_run

def pytest_unconfigure(config):
    subprocess.run = _original_run
    subprocess.Popen = _original_popen
    path = os.environ.get("DIFF_FEEDBACK_TRACE_PATH")
    if path:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(_events, handle)
'''

# V5 adds outer-run phase evidence without changing the v1-v4 trace plugin.
_REPAIR_PLUGIN = _TRACE_PLUGIN + r'''
_error_phases = []
_trace_unconfigure = pytest_unconfigure

def pytest_collectreport(report):
    if report.failed and len(_error_phases) < 4:
        _error_phases.append("collection")

def pytest_runtest_logreport(report):
    if report.failed and report.when in ("setup", "teardown") and len(_error_phases) < 4:
        _error_phases.append(report.when)

def pytest_unconfigure(config):
    _trace_unconfigure(config)
    path = os.environ.get("DIFF_FEEDBACK_PHASE_PATH")
    if path:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(_error_phases, handle)
'''

# Fixed project-owned code. Candidate source is delivered as JSON on stdin,
# never inserted into this command string or run by the host interpreter.
_BOOTSTRAP = r'''
import json
import hashlib
import os
from pathlib import Path
import re
import resource
import shutil
import subprocess
import sys
import tarfile
import tempfile

def emit(kind, **fields):
    print(json.dumps({"kind": kind, **fields}, ensure_ascii=False), flush=True)

try:
    raw = sys.stdin.buffer.read(100001)
    if len(raw) > 100000:
        emit("infrastructure", reason="input_too_large")
        sys.exit(0)
    data = json.loads(raw)
    source = data.get("source")
    commit = data.get("expected_commit")
    seconds = data.get("timeout_seconds")
    patch = data.get("fixed_patch")
    patch_sha256 = data.get("fixed_patch_sha256")
    evidence_profile = data.get("evidence_profile", "v1")
    if not isinstance(source, str) or len(source) > 20000 or not source:
        raise ValueError("invalid_source")
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", commit):
        raise ValueError("invalid_commit")
    if type(seconds) is not int or not 1 <= seconds <= 540:
        raise ValueError("invalid_timeout")
    if evidence_profile not in ("v1", "v2", "v5"):
        raise ValueError("invalid_evidence_profile")
    if patch is not None:
        if not isinstance(patch, str) or not 0 < len(patch.encode("utf-8")) <= 20000 \
                or not isinstance(patch_sha256, str) \
                or hashlib.sha256(patch.encode("utf-8")).hexdigest() != patch_sha256:
            emit("infrastructure", reason="invalid_patch")
            sys.exit(0)
    elif patch_sha256 is not None:
        emit("infrastructure", reason="invalid_patch")
        sys.exit(0)
    # The official image adds a metadata-only SWE-bench commit on top of the
    # base revision. Compare tracked source trees, not only HEAD hashes.
    safe = subprocess.run(
        ["git", "config", "--global", "--add", "safe.directory", "/testbed"],
        cwd="/testbed", stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, timeout=5, check=False,
    )
    ancestor = subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, "HEAD"],
        cwd="/testbed", stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, timeout=5, check=False,
    ) if safe.returncode == 0 else None
    # Some official images chmod every regular file while retaining identical
    # blobs. Accept only those 100644/100755 mode flips, never content changes,
    # additions, deletions, symlinks, or type changes. Full blob IDs avoid
    # trusting an abbreviated hash comparison.
    source_diff = subprocess.run(
        ["git", "diff", "--raw", "--no-renames", "--abbrev=40", "-z",
         commit, "HEAD", "--"],
        cwd="/testbed", stdin=subprocess.DEVNULL, capture_output=True,
        timeout=5, check=False,
    ) if ancestor is not None and ancestor.returncode == 0 else None
    same_tree = False
    if source_diff is not None and source_diff.returncode == 0 \
            and len(source_diff.stdout) <= 2000000:
        raw = source_diff.stdout
        parts = raw.split(b"\0") if raw else []
        if parts and parts[-1] == b"":
            parts.pop()
        same_tree = len(parts) % 2 == 0
        for position in range(0, len(parts), 2):
            if not same_tree:
                break
            metadata, path = parts[position:position + 2]
            if not path or not re.fullmatch(
                    rb":(?:100644|100755) (?:100644|100755) "
                    rb"([0-9a-f]{40}) \1 M", metadata):
                same_tree = False
                break
    clean_tree = subprocess.run(
        ["git", "-c", "core.filemode=false", "diff", "--quiet", "HEAD", "--"],
        cwd="/testbed", stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, timeout=5, check=False,
    ) if same_tree else None
    if clean_tree is None or clean_tree.returncode != 0:
        emit("infrastructure", reason="revision_mismatch")
        sys.exit(0)
    with tempfile.TemporaryDirectory(prefix="diff-feedback-", dir="/tmp") as temp:
        test_file = Path(temp) / "test_generated.py"
        report = Path(temp) / "report.xml"
        trace_path = Path(temp) / "nested-pytest.json"
        test_file.write_text(source, encoding="utf-8")
        testbed = Path("/testbed")
        env = os.environ.copy()
        if patch is not None:
            # Fixed code is isolated to this disposable container's tmpfs.
            # Never mutate the buggy checkout or install the patch globally.
            archive = Path(temp) / "base.tar"
            with archive.open("wb") as output:
                archived = subprocess.run(
                    ["git", "archive", "--format=tar", commit], cwd="/testbed",
                    stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.DEVNULL,
                    timeout=25, check=False,
                )
            if archived.returncode != 0 or archive.stat().st_size > 80000000:
                emit("infrastructure", reason="archive_failed")
                sys.exit(0)
            testbed = Path(temp) / "fixed_testbed"
            testbed.mkdir()
            with tarfile.open(archive, "r:") as bundle:
                for member in bundle.getmembers():
                    parts = Path(member.name).parts
                    if not parts or member.name.startswith("/") or ".." in parts \
                            or not (member.isfile() or member.isdir()):
                        emit("infrastructure", reason="unsafe_archive")
                        sys.exit(0)
                bundle.extractall(testbed)
            archive.unlink()
            # The editable pytest install generates this untracked module at
            # setup time; git archive correctly omits it. Copy only this
            # bounded environment artifact, never arbitrary untracked files.
            version_source = Path("/testbed/src/_pytest/_version.py")
            if not version_source.is_file() or version_source.is_symlink() \
                    or version_source.stat().st_size > 10000:
                emit("infrastructure", reason="missing_version_module")
                sys.exit(0)
            shutil.copyfile(version_source, testbed / "src/_pytest/_version.py")
            patch_bytes = patch.encode("utf-8")
            for argv in (["git", "apply", "--check", "-"], ["git", "apply", "-"]):
                applied = subprocess.run(
                    argv, cwd=testbed, input=patch_bytes,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    timeout=15, check=False,
                )
                if applied.returncode != 0:
                    emit("infrastructure", reason="patch_failed")
                    sys.exit(0)
            env["PYTHONPATH"] = str(testbed / "src") + os.pathsep + str(testbed)
            # Verify that Python imports the patched source, not an editable
            # install's original checkout. Discover modules only from the
            # exact, hash-pinned patch and admit simple project source paths.
            patched_modules = []
            for line in patch.splitlines():
                if not line.startswith("diff --git "):
                    continue
                matched = re.fullmatch(
                    r"diff --git a/(src/(?:_pytest|pytest)/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.py) b/\1",
                    line,
                )
                if matched is None:
                    continue
                relative = Path(matched.group(1))
                module_parts = list(relative.with_suffix("").parts[1:])
                if module_parts[-1] == "__init__":
                    module_parts.pop()
                if module_parts:
                    patched_modules.append((".".join(module_parts), str(testbed / relative)))
            if not patched_modules:
                emit("infrastructure", reason="fixed_import_mismatch")
                sys.exit(0)
            probe_source = (
                "import importlib, json, pytest\n"
                "names = " + repr([name for name, _ in patched_modules]) + "\n"
                "print(json.dumps([pytest.__file__] + "
                "[importlib.import_module(name).__file__ for name in names]))"
            )
            probe = subprocess.run(
                [sys.executable, "-c", probe_source],
                cwd=testbed, env=env, stdin=subprocess.DEVNULL,
                capture_output=True, text=True, timeout=10, check=False,
            )
            try:
                imported = json.loads(probe.stdout)
            except ValueError:
                imported = None
            pytest_entrypoints = [path for path in (
                testbed / "src" / "pytest/__init__.py", testbed / "src" / "pytest.py",
            ) if path.is_file() and not path.is_symlink()]
            expected_paths = ([str(pytest_entrypoints[0])] if len(pytest_entrypoints) == 1 else []) \
                + [path for _, path in patched_modules]
            if probe.returncode != 0 or not isinstance(imported, list) \
                    or len(pytest_entrypoints) != 1 \
                    or len(imported) != len(expected_paths) \
                    or any(not isinstance(actual, str)
                           or Path(actual).resolve() != Path(expected).resolve()
                           for actual, expected in zip(imported, expected_paths)):
                emit("infrastructure", reason="fixed_import_mismatch",
                     diagnostic=("exit=" + str(probe.returncode) + " stdout="
                                 + probe.stdout[-700:] + " stderr=" + probe.stderr[-700:])[-1500:])
                sys.exit(0)
        try:
            output_log = Path(temp) / "pytest-output.log"
            command = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"]
            if evidence_profile in {"v2", "v5"}:
                plugin_path = Path(temp) / "diff_feedback_trace_plugin.py"
                plugin_path.write_text(data["trace_plugin"], encoding="utf-8")
                env["PYTHONPATH"] = temp + os.pathsep + env.get("PYTHONPATH", "")
                env["DIFF_FEEDBACK_TRACE_PATH"] = str(trace_path)
                if evidence_profile == "v5":
                    env["DIFF_FEEDBACK_PHASE_PATH"] = str(Path(temp) / "pytest-phases.json")
                command += ["-p", "diff_feedback_trace_plugin"]
            command += ["--junitxml=" + str(report), str(test_file)]
            with output_log.open("wb") as output:
                # Bound even a pathological generated test's diagnostic file.
                def limit_output_file():
                    resource.setrlimit(resource.RLIMIT_FSIZE, (1000000, 1000000))
                run = subprocess.run(
                    command,
                    cwd=testbed, env=env, stdin=subprocess.DEVNULL,
                    stdout=output, stderr=subprocess.STDOUT,
                    preexec_fn=limit_output_file,
                    timeout=seconds, check=False,
                )
        except subprocess.TimeoutExpired:
            emit("timeout")
            sys.exit(0)
        if not report.is_file():
            with output_log.open("rb") as output:
                output.seek(max(0, output_log.stat().st_size - 3000))
                tail = output.read(3000).decode("utf-8", "replace")
            emit("infrastructure", reason="missing_junit", exit_code=run.returncode,
                 diagnostic=tail[-2000:])
            sys.exit(0)
        xml = report.read_bytes()
        if len(xml) > 250000:
            emit("infrastructure", reason="junit_too_large")
            sys.exit(0)
        with output_log.open("rb") as output:
            output.seek(max(0, output_log.stat().st_size - 4000))
            output_tail = output.read(4000).decode("utf-8", "replace")
        nested_pytest_runs = []
        if evidence_profile in {"v2", "v5"} and trace_path.is_file():
            if trace_path.stat().st_size > 12000:
                emit("infrastructure", reason="trace_too_large")
                sys.exit(0)
            nested_pytest_runs = json.loads(trace_path.read_text(encoding="utf-8"))
        phase_evidence = {}
        if evidence_profile == "v5":
            phase_path = Path(temp) / "pytest-phases.json"
            if not phase_path.is_file() or phase_path.stat().st_size > 256:
                emit("infrastructure", reason="invalid_phase_evidence")
                sys.exit(0)
            phase_evidence["pytest_error_phases"] = json.loads(phase_path.read_text(encoding="utf-8"))
        emit("result", exit_code=run.returncode, junit_xml=xml.decode("utf-8", "replace"),
             output_tail=output_tail, nested_pytest_runs=nested_pytest_runs, **phase_evidence)
except Exception:
    emit("infrastructure", reason="bootstrap_error")
'''


def _failure_excerpt(raw: bytes) -> str:
    root = ET.fromstring(raw)
    for tag in ("failure", "error"):
        node = root.find(f".//testcase/{tag}")
        if node is not None:
            return ((node.attrib.get("message", "") + "\n" + (node.text or "")).strip())[-2000:]
    return ""


def run_member_in_container(
    plan: ContainerPlan, source: str, expected_commit: str, name: str,
    *, evidence_profile: str = "v1",
) -> TestExecution:
    """Run one member on a fresh pinned buggy image; never use a host runner."""
    if name not in ("target", "control"):
        raise ValueError("name must be target or control")
    if evidence_profile not in {"v1", "v2", "v5", "v13"}:
        raise ValueError("unknown evidence profile")
    if not isinstance(source, str) or not 0 < len(source) <= 20_000:
        raise ValueError("source must be nonempty and at most 20,000 characters")
    if not isinstance(expected_commit, str) or not _COMMIT.fullmatch(expected_commit):
        raise ValueError("expected_commit must be a full Git SHA")
    if plan.workdir != "/testbed":
        raise ValueError("this bootstrap requires /testbed as the image checkout")
    inner_timeout = max(1, int(plan.limits.timeout_seconds) - 10)
    payload = json.dumps({
        "source": source, "expected_commit": expected_commit,
        "timeout_seconds": inner_timeout,
        **({"evidence_profile": evidence_profile,
            "trace_plugin": (_REPAIR_PLUGIN + XML_PLUGIN_EXTENSION if evidence_profile == "v13" else
                             _REPAIR_PLUGIN if evidence_profile == "v5" else _TRACE_PLUGIN)}
           if evidence_profile in {"v2", "v5", "v13"} else {}),
    }, ensure_ascii=False).encode("utf-8")
    if evidence_profile == "v13" and len(payload) > 100000:
        return TestExecution(name, Outcome.ERROR, -1, stderr="candidate payload exceeds container transport limit")
    return _run_member_payload(plan, payload, name, evidence_profile=evidence_profile)


def run_fixed_target_in_container(
    plan: ContainerPlan, source: str, expected_commit: str,
    fixed_patch: str, fixed_patch_sha256: str, *, evidence_profile: str = "v1",
) -> TestExecution:
    """Evaluate only the frozen target with a verified patch in disposable tmpfs."""
    if evidence_profile not in {"v1", "v13"}:
        raise ValueError("unsupported fixed evidence profile")
    if not isinstance(source, str) or not 0 < len(source) <= 20_000:
        raise ValueError("source must be nonempty and at most 20,000 characters")
    if not isinstance(expected_commit, str) or not _COMMIT.fullmatch(expected_commit):
        raise ValueError("expected_commit must be a full Git SHA")
    if plan.workdir != "/testbed":
        raise ValueError("this bootstrap requires /testbed as the image checkout")
    if not isinstance(fixed_patch, str) or not 0 < len(fixed_patch.encode("utf-8")) <= 20_000 \
            or not re.fullmatch(r"[0-9a-f]{64}", fixed_patch_sha256) \
            or hashlib.sha256(fixed_patch.encode("utf-8")).hexdigest() != fixed_patch_sha256:
        raise ValueError("fixed patch does not match its pinned SHA-256")
    inner_timeout = max(1, int(plan.limits.timeout_seconds) - 10)
    payload = json.dumps({
        "source": source, "expected_commit": expected_commit,
        "timeout_seconds": inner_timeout,
        "fixed_patch": fixed_patch, "fixed_patch_sha256": fixed_patch_sha256,
        "fixed_guard_plugin": FIXED_SOURCE_PLUGIN,
        **({"evidence_profile": "v13", "trace_plugin": _REPAIR_PLUGIN + XML_PLUGIN_EXTENSION}
           if evidence_profile == "v13" else {}),
    }, ensure_ascii=False).encode("utf-8")
    if len(payload) > 100000:
        return TestExecution("target", Outcome.ERROR, -1, stderr="fixed payload exceeds container transport limit")
    return _run_member_payload(plan, payload, "target", evidence_profile=evidence_profile, guard_fixed=True)


def _run_member_payload(plan: ContainerPlan, payload: bytes, name: str,
                        *, evidence_profile: str = "v1", guard_fixed: bool = False,
                        trusted_bootstrap: str | None = None) -> TestExecution:
    start = time.monotonic()
    bootstrap = _BOOTSTRAP if trusted_bootstrap is None else trusted_bootstrap
    script = make_xml_bootstrap(bootstrap) if evidence_profile == "v13" else bootstrap
    if guard_fixed:
        script = make_fixed_guard_bootstrap(script)
    transport = run_fixed_python_container(plan, script, payload)
    duration = time.monotonic() - start
    result = transport.process
    if result.timed_out:
        return TestExecution(name, Outcome.TIMEOUT, result.returncode or -1,
                             stderr="container deadline exceeded", duration_seconds=duration)
    if result.output_exceeded:
        return TestExecution(name, Outcome.ERROR, result.returncode or -1,
                             stderr="container output limit exceeded", duration_seconds=duration)
    if result.returncode != 0 or len(result.stdout) > plan.limits.output_bytes:
        return TestExecution(name, Outcome.ERROR, result.returncode or -1,
                             stderr="container bootstrap failed", duration_seconds=duration)
    try:
        message = json.loads(result.stdout)
        if not isinstance(message, dict) or message.get("kind") not in ("result", "timeout", "infrastructure"):
            raise ValueError("invalid container response")
        if message["kind"] == "timeout":
            return TestExecution(name, Outcome.TIMEOUT, -1,
                                 stderr="pytest deadline exceeded", duration_seconds=duration)
        if message["kind"] == "infrastructure":
            reason = message.get("reason")
            if reason not in ("input_too_large", "invalid_source", "invalid_commit", "invalid_timeout",
                              "revision_mismatch", "missing_junit", "junit_too_large", "bootstrap_error",
                              "invalid_patch", "archive_failed", "unsafe_archive", "patch_failed",
                              "fixed_import_mismatch", "missing_version_module", "trace_too_large",
                              "invalid_phase_evidence", "invalid_xml_evidence",
                              "fixed_source_guard_missing", "fixed_nested_source_unbound"):
                raise ValueError("invalid infrastructure reason")
            diagnostic = message.get("diagnostic", "")
            if not isinstance(diagnostic, str) or len(diagnostic) > 2000:
                raise ValueError("invalid infrastructure diagnostic")
            return TestExecution(name, Outcome.ERROR, -1,
                                 stderr=f"container infrastructure: {reason} {diagnostic}".strip(),
                                 duration_seconds=duration)
        xml = message.get("junit_xml")
        exit_code = message.get("exit_code")
        output_tail = message.get("output_tail", "")
        nested = message.get("nested_pytest_runs", []) if evidence_profile in {"v2", "v5", "v13"} else []
        if not isinstance(xml, str) or len(xml.encode("utf-8")) > _MAX_REPORT_BYTES \
                or type(exit_code) is not int or not isinstance(output_tail, str) \
                or len(output_tail.encode("utf-8")) > 12_000 \
                or not isinstance(nested, list) or len(nested) > 8:
            raise ValueError("invalid result fields")
        for event in nested:
            if not isinstance(event, dict) or not {"returncode", "output_tail"} <= set(event) \
                    or set(event) - {"returncode", "output_tail", "reported_collected_count"} \
                    or type(event["returncode"]) is not int \
                    or not isinstance(event["output_tail"], str) \
                    or len(event["output_tail"].encode("utf-8")) > 3000 \
                    or ("reported_collected_count" in event and
                        (type(event["reported_collected_count"]) is not int
                         or not 0 <= event["reported_collected_count"] <= 999999)):
                raise ValueError("invalid nested pytest event")
        raw = xml.encode("utf-8")
        summary = parse_junit_bytes(raw)
        outcome = summary.outcome
        error_phase = "unknown"
        if evidence_profile in {"v5", "v13"}:
            phases = message.get("pytest_error_phases")
            if not isinstance(phases, list) or len(phases) > 4 \
                    or any(not isinstance(phase, str) or phase not in {"collection", "setup", "teardown"}
                           for phase in phases):
                raise ValueError("invalid pytest phase evidence")
            if outcome is Outcome.ERROR:
                if len(phases) != 1:
                    raise ValueError("JUnit error lacks a single matching phase")
                error_phase = phases[0]
            elif phases:
                raise ValueError("pytest phase conflicts with JUnit result")
            if outcome is Outcome.ERROR and not (
                error_phase == "collection" and exit_code == 2
                or error_phase in {"setup", "teardown"} and exit_code == 1
            ):
                raise ValueError("pytest error phase conflicts with exit code")
        if (outcome in (Outcome.PASSED, Outcome.SKIPPED) and exit_code != 0) \
                or (outcome is Outcome.FAILED and exit_code != 1) \
                or (outcome is Outcome.ERROR and exit_code == 0):
            raise ValueError("inconsistent pytest exit code and JUnit report")
        if evidence_profile == "v13":
            output_tail = append_xml_observations(output_tail, validate_xml_observations(message.get("xml_observations")))
        return TestExecution(name, outcome, exit_code,
                             stderr=_failure_excerpt(raw), duration_seconds=duration,
                             runner_output_tail=output_tail if evidence_profile in {"v2", "v5", "v13"} else "",
                             nested_pytest_runs=tuple(nested), error_phase=error_phase)
    except (ValueError, TypeError, ET.ParseError) as exc:
        return TestExecution(name, Outcome.ERROR, -1,
                             stderr=f"invalid container result: {type(exc).__name__}: {str(exc)[:400]}",
                             duration_seconds=duration)


def run_pair_in_container(
    plan: ContainerPlan, candidate: PairCandidate, instance_id: str,
    iteration: int, expected_commit: str, *, evidence_profile: str = "v1",
) -> PairObservation:
    """Use two fresh disposable containers on the same immutable image."""
    if not isinstance(candidate, PairCandidate) or not validate_candidate(candidate).valid:
        raise ValueError("pair must pass static validation before execution")
    if not isinstance(instance_id, str) or not instance_id.strip() \
            or type(iteration) is not int or iteration < 1:
        raise ValueError("invalid issue or iteration")
    target = run_member_in_container(plan, candidate.target_test, expected_commit, "target",
                                     evidence_profile=evidence_profile)
    control = run_member_in_container(plan, candidate.control_test, expected_commit, "control",
                                      evidence_profile=evidence_profile)
    return PairObservation(instance_id, iteration, target, control)
