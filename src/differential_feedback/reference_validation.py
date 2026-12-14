"""Evaluation-only validation of benchmark reference tests in pinned images.

Gold inputs never enter generation. Per-test phase reports distinguish a
reproduction from collection/setup failures, skips and incomplete execution.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re

from .approved_issues import ApprovedIssue
from .container_plan import ContainerPlan, ContainerLimits
from .container_transport import run_fixed_python_container
from .dataset import MAX_METADATA_BYTES
from .fixed_verification import load_fixed_patch


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _nodeids(value: object, *, empty: bool) -> tuple[str, ...]:
    if isinstance(value, str):
        value = json.loads(value)
    if not isinstance(value, list) or not (0 if empty else 1) <= len(value) <= 2000:
        raise ValueError("reference test list is missing or oversized")
    selected = []
    for item in value:
        if not isinstance(item, str) or not 1 <= len(item) <= 1000 \
                or any(ord(c) < 32 or ord(c) == 127 for c in item):
            raise ValueError("invalid reference node ID")
        path, separator, test = item.partition("::")
        if not separator or not test or not re.fullmatch(r"testing/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.py", path) \
                or any(part in {"", ".", ".."} for part in PurePosixPath(path).parts):
            raise ValueError("reference node must be an explicit repository test")
        selected.append(item)
    if len(set(selected)) != len(selected):
        raise ValueError("duplicate reference node ID")
    return tuple(sorted(selected))


def _test_patch(value: object) -> str:
    if not isinstance(value, str) or not 0 < len(value.encode("utf-8")) <= 100_000:
        raise ValueError("reference test patch is missing or oversized")
    headers = [line for line in value.splitlines() if line.startswith("diff --git ")]
    if not headers or any(not re.fullmatch(
            r"diff --git a/(testing/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.py) b/\1", line)
            for line in headers):
        raise ValueError("reference patch must modify only regular repository test files")
    for line in value.splitlines():
        if line.startswith(("old mode ", "new mode ", "new file mode ", "deleted file mode ")) \
                and line.rsplit(" ", 1)[-1] not in {"100644", "100755"}:
            raise ValueError("reference patch has an unsupported file mode")
        if line.startswith(("rename ", "copy ", "GIT binary patch", "Binary files ")):
            raise ValueError("reference patch has unsupported file operations")
        if line.startswith(("--- ", "+++ ")) and line[4:] != "/dev/null" \
                and not re.fullmatch(r"[ab]/testing/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.py", line[4:]):
            raise ValueError("reference patch has an unsafe file path")
    return value


@dataclass(frozen=True)
class ReferenceInput:
    instance_id: str
    base_commit: str
    image_id: str
    code_patch: str
    test_patch: str
    fail_to_pass: tuple[str, ...]
    pass_to_pass: tuple[str, ...]
    available_pass_to_pass: int
    excluded_pass_to_pass_artifacts: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        return asdict(self)

    @property
    def digest(self) -> str:
        return sha256(json_bytes(self.to_dict())).hexdigest()


def load_reference_input(metadata: Path, approved: ApprovedIssue, *, pass_sample: int = 5) -> ReferenceInput:
    if type(pass_sample) is not int or not 0 <= pass_sample <= 25:
        raise ValueError("pass-to-pass sample must be between zero and 25")
    if metadata.is_symlink() or metadata.stat().st_size > MAX_METADATA_BYTES:
        raise ValueError("reference metadata is linked or oversized")
    code_patch = load_fixed_patch(metadata, approved)
    rows = json.loads(metadata.read_text(encoding="utf-8"))
    matches = [row for row in rows if isinstance(row, dict) and row.get("instance_id") == approved.instance_id]
    if len(matches) != 1:
        raise ValueError("reference issue must appear exactly once")
    row = matches[0]
    if row.get("base_commit") != approved.base_commit or row.get("repo") != approved.repo \
            or row.get("patch") != code_patch:
        raise ValueError("reference metadata changed or differs from approved source")
    failing = _nodeids(row.get("FAIL_TO_PASS"), empty=False)
    raw_passing = row.get("PASS_TO_PASS")
    if isinstance(raw_passing, str):
        raw_passing = json.loads(raw_passing)
    if not isinstance(raw_passing, list) or len(raw_passing) > 2000:
        raise ValueError("reference pass-to-pass list is missing or oversized")
    # Some benchmark logs leaked progress markers into PASS_TO_PASS. Retain
    # these exact artifacts explicitly; never infer/repair a missing test ID.
    artifacts = tuple(item for item in raw_passing if isinstance(item, str)
                      and re.fullmatch(r"\[(?:(?:100|[0-9]{1,2})%\]-*)?", item))
    passing = _nodeids([item for item in raw_passing if item not in artifacts], empty=True)
    if set(failing) & set(passing):
        raise ValueError("reference transition lists overlap")
    if len(failing) + min(pass_sample, len(passing)) > 100:
        raise ValueError("selected reference test count exceeds 100")
    return ReferenceInput(approved.instance_id, approved.base_commit, approved.image_id,
                          code_patch, _test_patch(row.get("test_patch")), failing,
                          passing[:pass_sample], len(passing), artifacts)


# Only the outer repository test session loads this plugin. It records exact
# node IDs; matching tests by JUnit classname can conflate parametrized cases.
_PLUGIN = r'''
import json
import os

_events = []
_collected = []
_collection_errors = []

def pytest_collection_modifyitems(session, config, items):
    _collected.extend(item.nodeid for item in items)

def pytest_collectreport(report):
    if report.failed:
        _collection_errors.append(report.nodeid)

def pytest_runtest_logreport(report):
    _events.append({"nodeid": report.nodeid, "phase": report.when, "outcome": report.outcome})

def pytest_sessionfinish(session, exitstatus):
    with open(os.environ["DIFF_REFERENCE_REPORT"], "w", encoding="utf-8") as handle:
        json.dump({"events": _events, "collected": _collected,
                   "collection_errors": _collection_errors, "exit_code": int(exitstatus)}, handle)
'''

_SCRIPT = r'''
import hashlib
import json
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
    print(json.dumps({"kind": kind, **fields}), flush=True)

def command(argv, cwd, **kw):
    return subprocess.run(argv, cwd=cwd, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          timeout=25, check=False, **kw)

try:
    resource.setrlimit(resource.RLIMIT_FSIZE, (100000000, 100000000))
    raw = sys.stdin.buffer.read(200001)
    if len(raw) > 200000:
        raise ValueError("input_too_large")
    data = json.loads(raw)
    commit = data["base_commit"]
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or data["revision"] not in ("buggy", "fixed"):
        raise ValueError("invalid_revision")
    with tempfile.TemporaryDirectory(prefix="reference-", dir="/tmp") as temp:
        root = Path(temp)
        # Some pinned older Git builds ignore command-line safe.directory.
        # Match the generation adapter using only this container's tmpfs config.
        git_env = os.environ.copy()
        git_env["GIT_CONFIG_GLOBAL"] = str(root / "gitconfig")
        git_env["GIT_CONFIG_NOSYSTEM"] = "1"
        git_env["GIT_CONFIG_COUNT"] = "0"
        configured = command(["git", "config", "--global", "--add", "safe.directory", "/testbed"],
                             "/testbed", env=git_env)
        if configured.returncode:
            raise ValueError("git_trust_config_failed")
        git = ["git"]
        probe = command(git + ["rev-parse", commit + "^{commit}"], "/testbed", env=git_env)
        if probe.returncode or probe.stdout.decode().strip() != commit:
            raise ValueError("revision_mismatch: " + probe.stderr.decode("utf-8", "replace")[-500:])
        archive = root / "base.tar"
        with archive.open("wb") as output:
            result = subprocess.run(git + ["archive", "--format=tar", commit], cwd="/testbed", env=git_env,
                                    stdin=subprocess.DEVNULL, stdout=output,
                                    stderr=subprocess.PIPE, timeout=25, check=False)
        if result.returncode or archive.stat().st_size > 80000000:
            raise ValueError("archive_failed")
        tree = root / "testbed"
        tree.mkdir()
        with tarfile.open(archive, "r:") as bundle:
            for member in bundle.getmembers():
                if member.name.startswith("/") or ".." in Path(member.name).parts \
                        or not (member.isfile() or member.isdir()):
                    raise ValueError("unsafe_archive")
            bundle.extractall(tree)
        archive.unlink()
        version = Path("/testbed/src/_pytest/_version.py")
        if version.is_symlink() or not version.is_file() or version.stat().st_size > 10000:
            raise ValueError("missing_version_module")
        shutil.copyfile(version, tree / "src/_pytest/_version.py")
        patches = [data["test_patch"]]
        if data["revision"] == "fixed":
            patches.insert(0, data["code_patch"])
        for patch in patches:
            for arguments in (["git", "apply", "--check", "-"], ["git", "apply", "-"]):
                applied = subprocess.run(arguments, cwd=tree, input=patch.encode("utf-8"),
                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                         timeout=15, check=False)
                if applied.returncode:
                    raise ValueError("patch_failed: " + applied.stderr.decode("utf-8", "replace")[-600:])
        env = os.environ.copy()
        env["PYTHONPATH"] = str(tree / "src") + os.pathsep + str(tree) + os.pathsep + temp
        env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
        env.pop("PYTEST_ADDOPTS", None)
        env["DIFF_REFERENCE_REPORT"] = str(root / "report.json")
        # Verify pytest and every modified source module import from this exact
        # archived tree. Never silently fall back to the installed checkout.
        paths = [line.split(" b/", 1)[1] for line in data["code_patch"].splitlines()
                 if line.startswith("diff --git ") and " b/src/" in line]
        modules = []
        for path in paths:
            if not re.fullmatch(r"src/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.py", path):
                raise ValueError("unsupported_source_module")
            parts = path[4:-3].split("/")
            if parts[-1] == "__init__":
                parts.pop()
            modules.append((".".join(parts), str(tree / path)))
        if not modules:
            raise ValueError("no_source_modules")
        code = "import importlib,json,pytest;print(json.dumps([pytest.__file__]+[importlib.import_module(n).__file__ for n in " + repr([n for n,p in modules]) + "]))"
        imported = command([sys.executable, "-c", code], tree, env=env)
        found = json.loads(imported.stdout)
        entrypoints = [tree / p for p in ("src/pytest/__init__.py", "src/pytest.py") if (tree / p).is_file()]
        expected = [str(p) for p in entrypoints] + [p for n,p in modules]
        if imported.returncode or len(entrypoints) != 1 or found != expected:
            raise ValueError("source_import_mismatch")
        (root / "diff_reference_plugin.py").write_text(__REFERENCE_PLUGIN_SOURCE__, encoding="utf-8")
        # Testing pytest's representation code can also break pytest's own
        # formatting of a failed reference test. Preserve call/phase outcomes
        # while avoiding recursive representation in the outer reporter.
        argv = [sys.executable, "-m", "pytest", "-q", "--tb=no", "-p", "no:cacheprovider",
                "-p", "diff_reference_plugin", "--basetemp", str(root / "pytest-temp")]
        argv += data["nodeids"]
        output_path = root / "output.log"
        try:
            with output_path.open("wb") as output:
                executed = subprocess.run(argv, cwd=tree, env=env, stdin=subprocess.DEVNULL,
                                          stdout=output, stderr=subprocess.STDOUT,
                                          timeout=90, check=False)
        except subprocess.TimeoutExpired:
            raise ValueError("reference_timeout")
        with output_path.open("rb") as output:
            output.seek(max(0, output_path.stat().st_size - 12000))
            tail = output.read().decode("utf-8", "replace")
        report = root / "report.json"
        if not report.is_file() or report.stat().st_size > 200000:
            emit("infrastructure", reason="missing_or_oversized_report", output_tail=tail)
        else:
            emit("report", report=json.loads(report.read_text()), exit_code=executed.returncode,
                 output_tail=tail)
except Exception as exc:
    emit("infrastructure", reason=(type(exc).__name__ + ": " + str(exc))[:1000])
'''.replace("__REFERENCE_PLUGIN_SOURCE__", repr(_PLUGIN))


def classify_reference_report(message: dict, nodeids: tuple[str, ...]) -> dict:
    """Require complete, consistent phase evidence; never turn an error into a bug."""
    if not isinstance(message, dict) or message.get("kind") != "report":
        return {"status": "inconclusive", "reason": message.get("reason", "invalid_report")
                if isinstance(message, dict) else "invalid_report", "tests": {}}
    report = message.get("report")
    if not isinstance(report, dict) or set(report) != {"events", "collected", "collection_errors", "exit_code"} \
            or type(message.get("exit_code")) is not int or type(report.get("exit_code")) is not int \
            or message["exit_code"] != report["exit_code"] or message["exit_code"] not in {0, 1} \
            or report.get("collection_errors") != [] or not isinstance(report.get("collected"), list) \
            or any(not isinstance(n, str) for n in report["collected"]) \
            or sorted(report["collected"]) != sorted(nodeids) \
            or not isinstance(report.get("events"), list) or len(report["events"]) > len(nodeids) * 3:
        return {"status": "inconclusive", "reason": "collection_or_exit_mismatch", "tests": {}}
    phases = {node: {} for node in nodeids}
    for event in report["events"]:
        if not isinstance(event, dict) or set(event) != {"nodeid", "phase", "outcome"} \
                or not isinstance(event["nodeid"], str) or event["nodeid"] not in phases \
                or not isinstance(event["phase"], str) or event["phase"] not in {"setup", "call", "teardown"} \
                or not isinstance(event["outcome"], str) or event["outcome"] not in {"passed", "failed", "skipped"} \
                or event["phase"] in phases[event["nodeid"]]:
            return {"status": "inconclusive", "reason": "invalid_or_duplicate_phase", "tests": {}}
        phases[event["nodeid"]][event["phase"]] = event["outcome"]
    tests = {}
    for node, evidence in phases.items():
        if evidence.get("setup") != "passed" or evidence.get("teardown") != "passed" \
                or evidence.get("call") not in {"passed", "failed"}:
            tests[node] = "inconclusive"
        else:
            tests[node] = evidence["call"]
    if "inconclusive" in tests.values() or (message["exit_code"] == 1) != ("failed" in tests.values()):
        return {"status": "inconclusive", "reason": "incomplete_or_inconsistent_phases", "tests": tests}
    return {"status": "complete", "reason": None, "tests": tests}


def run_reference_revision(reference: ReferenceInput, revision: str) -> dict:
    if revision not in {"buggy", "fixed"}:
        raise ValueError("reference revision must be buggy or fixed")
    compile(_SCRIPT, "trusted-reference-runner", "exec")
    nodes = reference.fail_to_pass + reference.pass_to_pass
    payload = {**reference.to_dict(), "revision": revision, "nodeids": nodes}
    encoded = json_bytes(payload)
    if len(encoded) > 100_000:
        raise ValueError("reference payload exceeds transport limit")
    plan = ContainerPlan(reference.image_id, limits=ContainerLimits(timeout_seconds=180))
    transported = run_fixed_python_container(plan, _SCRIPT, encoded)
    process = transported.process
    if process.timed_out or process.output_exceeded or process.returncode != 0:
        message = {"kind": "infrastructure", "reason": "transport_timeout_output_or_exit"}
    else:
        try:
            message = json.loads(process.stdout)
        except (ValueError, UnicodeError):
            message = {"kind": "infrastructure", "reason": "invalid_transport_json"}
    result = classify_reference_report(message, nodes)
    return {"reference_sha256": reference.digest, "revision": revision, **result,
            "evidence": message, "transport_stderr": process.stderr.decode("utf-8", "replace")[-2000:]}


def summarize_reference(reference: ReferenceInput, buggy: dict, fixed: dict) -> dict:
    for revision, result in (("buggy", buggy), ("fixed", fixed)):
        if result.get("revision") != revision or result.get("reference_sha256") != reference.digest:
            raise ValueError("reference result is not bound to the selected inputs")
    rows = []
    for group, nodes in (("FAIL_TO_PASS", reference.fail_to_pass), ("PASS_TO_PASS", reference.pass_to_pass)):
        for node in nodes:
            before = buggy.get("tests", {}).get(node)
            after = fixed.get("tests", {}).get(node)
            status = ("inconclusive" if buggy.get("status") != "complete" or fixed.get("status") != "complete"
                      else "verified" if before == ("failed" if group == "FAIL_TO_PASS" else "passed")
                      and after == "passed" else "mismatch")
            rows.append({"nodeid": node, "group": group, "buggy": before, "fixed": after, "status": status})
    status = ("inconclusive" if any(row["status"] == "inconclusive" for row in rows)
              else "mismatch" if any(row["status"] == "mismatch" for row in rows) else "verified")
    return {"instance_id": reference.instance_id, "reference_sha256": reference.digest,
            "status": status, "tests": rows, "available_pass_to_pass": reference.available_pass_to_pass,
            "selected_pass_to_pass": len(reference.pass_to_pass),
            "issue_reproduction_verified": (
                buggy.get("status") == fixed.get("status") == "complete"
                and any(row["group"] == "FAIL_TO_PASS" and row["buggy"] == "failed" for row in rows)
                and all(row["fixed"] == "passed" for row in rows)
                and all(row["buggy"] == "passed" for row in rows if row["group"] == "PASS_TO_PASS"))}
