"""Bounded, deterministic buggy-revision source context for v2 generation.

The trusted script reads only Git blobs from the approved base commit inside
an immutable, network-isolated Docker image. It never reads benchmark fix or
golden-test metadata and never writes to the repository.
"""

from __future__ import annotations

import hashlib
import json
import re

from .container_plan import ContainerPlan
from .container_transport import run_fixed_python_container
from .dataset import PublicIssueContext


_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]{3,}")
_PATH = re.compile(r"[A-Za-z0-9_./-]+\.py")
_OPTION = re.compile(r"--[a-z][a-z0-9-]{2,40}")
_SAFE_PATH = re.compile(r"[A-Za-z0-9_./-]+\.py\Z")
_SHA = re.compile(r"[0-9a-f]{64}\Z")
_STOP = {"from", "with", "that", "this", "when", "then", "have", "should",
         "would", "could", "there", "their", "python", "pytest", "test",
         "tests", "code", "file", "line", "error", "exception", "traceback",
         "return", "result", "expected", "actual", "self", "none", "true",
         "false", "site", "packages", "local", "users", "usr", "lib",
         "minimal", "reproduce", "issue", "class", "raise", "session",
         "start", "code", "reported", "report", "useful", "currently",
         "only", "learn", "source", "documented", "docs"}


def query_from_issue(statement: str) -> dict[str, list[str]]:
    if not isinstance(statement, str) or not statement.strip() or len(statement) > 20_000:
        raise ValueError("issue statement is missing or too large")
    # Tracebacks contain many repeated framework and local-machine tokens.
    # Rank from the human description and example before the traceback.
    first = statement.split("Session traceback:", 1)[0][:2000]
    terms = []
    for value in _WORD.findall(first):
        term = value.lower().strip("_")
        if term.endswith("s") and len(term) > 5:
            term = term[:-1]
        if term not in _STOP and term not in terms and len(term) >= 4:
            terms.append(term)
    hints = []
    for value in _PATH.findall(statement):
        hint = value.lstrip("./")
        if "_pytest/" in hint:
            hint = hint[hint.find("_pytest/"):]
        elif "/" in hint and not hint.startswith(("src/", "tests/", "testing/")):
            continue
        elif "/" not in hint and not hint.startswith("test_"):
            continue
        if ".." not in hint.split("/") and hint not in hints:
            hints.append(hint)
    hints.sort(key=lambda hint: (-sum(term in hint.lower() for term in terms), hint))
    options = list(dict.fromkeys(_OPTION.findall(statement)))[:4]
    return {"terms": terms[:12], "path_hints": hints[:8], "options": options}


_SOURCE_SCRIPT = r'''
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

def emit(**values):
    print(json.dumps(values, ensure_ascii=False), flush=True)

try:
    data = json.loads(sys.stdin.buffer.read(4097))
    commit = data.get("base_commit")
    terms = data.get("terms")
    hints = data.get("path_hints")
    options = data.get("options")
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("bad_commit")
    if not isinstance(terms, list) or len(terms) > 12 or any(
            not isinstance(x, str) or not re.fullmatch(r"[a-z0-9_]{4,40}", x)
            for x in terms):
        raise ValueError("bad_terms")
    if not isinstance(hints, list) or len(hints) > 8 or any(
            not isinstance(x, str) or not re.fullmatch(r"[A-Za-z0-9_./-]+\.py", x)
            or ".." in x.split("/") for x in hints):
        raise ValueError("bad_hints")
    if not isinstance(options, list) or len(options) > 4 or any(
            not isinstance(x, str) or not re.fullmatch(r"--[a-z][a-z0-9-]{2,40}", x)
            for x in options):
        raise ValueError("bad_options")
    # Older benchmark images do not honor command-line safe.directory here.
    # Keep the Git trust exception in this disposable container's tmpfs only.
    git_config = tempfile.NamedTemporaryFile(prefix="source-git-", dir="/tmp", delete=True)
    git_config.close()
    env = os.environ.copy()
    env["GIT_CONFIG_GLOBAL"] = git_config.name
    configured = subprocess.run(
        ["git", "config", "--global", "--add", "safe.directory", "/testbed"],
        cwd="/testbed", env=env, stdin=subprocess.DEVNULL,
        capture_output=True, timeout=5, check=False,
    )
    if configured.returncode != 0:
        raise RuntimeError("git_safe_directory_failed")
    def git(*args, seconds=10, cap=2000000):
        result = subprocess.run(["git", "-c", "safe.directory=/testbed", *args],
                                cwd="/testbed", env=env, stdin=subprocess.DEVNULL,
                                capture_output=True, timeout=seconds, check=False)
        if result.returncode != 0 or len(result.stdout) > cap or len(result.stderr) > 10000:
            raise RuntimeError("git_read_failed:" + args[0])
        return result.stdout
    if git("cat-file", "-t", commit, cap=100) != b"commit\n":
        raise ValueError("not_commit")
    # Read only the exact approved buggy commit, never HEAD or a gold patch.
    paths_raw = git("ls-tree", "-r", "--name-only", "-z", commit)
    paths = []
    for raw in paths_raw.split(b"\0"):
        if not raw:
            continue
        try:
            path = raw.decode("utf-8")
        except UnicodeError:
            continue
        if len(path) <= 180 and re.fullmatch(r"[A-Za-z0-9_./-]+\.py", path) \
                and ".." not in path.split("/"):
            paths.append(path)
    if len(paths) > 5000:
        raise ValueError("tree_too_large")
    matched = set()
    option_matched = set()
    if terms:
        result = subprocess.run(
            ["git", "-c", "safe.directory=/testbed", "grep", "-l", "-i", "-F", *sum((["-e", term] for term in terms[:6]), []),
             commit, "--", "*.py"],
            cwd="/testbed", env=env, stdin=subprocess.DEVNULL, capture_output=True,
            timeout=12, check=False,
        )
        if result.returncode not in (0, 1) or len(result.stdout) > 500000:
            raise RuntimeError("git_grep_failed")
        prefix = commit + ":"
        matched = {line[len(prefix):] for line in result.stdout.decode("utf-8", "replace").splitlines()
                   if line.startswith(prefix)}
    if options:
        result = subprocess.run(
            ["git", "-c", "safe.directory=/testbed", "grep", "-l", "-F",
             *sum((["-e", option] for option in options), []), commit, "--", "*.py"],
            cwd="/testbed", env=env, stdin=subprocess.DEVNULL, capture_output=True,
            timeout=12, check=False,
        )
        if result.returncode not in (0, 1) or len(result.stdout) > 500000:
            raise RuntimeError("git_option_grep_failed")
        prefix = commit + ":"
        option_matched = {line[len(prefix):] for line in result.stdout.decode("utf-8", "replace").splitlines()
                          if line.startswith(prefix)}
    def is_test(path):
        return path.startswith(("tests/", "testing/")) or "/test_" in path or path.startswith("test_")
    def score(path):
        lower = path.lower()
        basename = lower.rsplit("/", 1)[-1]
        points = sum(100 for hint in hints if lower.endswith(hint.lower()))
        points += sum(12 for term in terms if term in lower)
        points += sum(20 for term in terms if term in basename)
        if "/example_scripts/" in lower:
            points -= 8
        points += 2 if path in matched and points else 0
        points += 40 if path in option_matched else 0
        return points
    ranked = sorted((path for path in paths if score(path) > 0),
                    key=lambda path: (-score(path), path))
    selected = [path for path in ranked if not is_test(path)][:2]
    selected += [path for path in ranked if is_test(path)][:1]
    selected = selected[:3]
    files = []
    for path in selected:
        try:
            blob = git("show", commit + ":" + path, seconds=8, cap=150000)
        except RuntimeError:
            # A large or unreadable file should not block other bounded
            # context files; it is omitted rather than partially trusted.
            continue
        source = blob.decode("utf-8", "replace")
        lines = source.splitlines()
        def line_score(line):
            lower = line.lower()
            points = sum(6 for term in terms[:8] if term in lower)
            points += sum(12 for option in options if option in lower)
            if lower.lstrip().startswith("def ") and points:
                points += 6
            if lower.lstrip().startswith(("import ", "from ")):
                points -= 8
            return points
        center = max(range(len(lines)), key=lambda i: line_score(lines[i])) if lines else 0
        start = max(0, center - 4)
        snippet = "\n".join(f"{i+1}: {lines[i]}" for i in range(start, min(len(lines), start + 25)))[:1800]
        files.append({"path": path, "blob_sha256": hashlib.sha256(blob).hexdigest(),
                      "snippet": snippet})
    emit(kind="context", base_commit=commit, files=files)
except Exception as exc:
    emit(kind="error", reason=type(exc).__name__, detail=str(exc)[:100])
'''


def _v7_source_script() -> str:
    """Reuse only trusted Git setup; preserve the historical retriever verbatim."""
    import inspect
    from . import source_ranking

    setup, marker, _ = _SOURCE_SCRIPT.partition("    matched = set()")
    if not marker:
        raise RuntimeError("source retrieval bootstrap marker is missing")
    setup = setup.replace("len(terms) > 12", "len(terms) > 24").replace(
        '[a-z0-9_]{4,40}', '[a-z0-9_]{3,40}')
    return inspect.getsource(source_ranking) + "\n" + setup + r'''
    symbols = data.get("symbols", [])
    if not isinstance(symbols, list) or len(symbols) > 8 or any(
            not isinstance(symbol, str) or not re.fullmatch(r"[a-z0-9_]{3,40}", symbol)
            or symbol not in terms for symbol in symbols):
        raise ValueError("bad_symbols")
    # Bound the full exact-commit corpus before reading any content. Symlinks,
    # submodules, giant files and unsafe paths are never source candidates.
    tree = git("ls-tree", "-r", "-l", "-z", commit)
    entries = []
    paths = set(paths)
    for raw in tree.split(b"\0"):
        if not raw:
            continue
        header, separator, raw_path = raw.partition(b"\t")
        fields = header.split()
        path = raw_path.decode("utf-8", "replace")
        if not separator or len(fields) != 4:
            raise ValueError("invalid_tree_entry")
        mode, kind, oid, size = fields
        if path not in paths or mode not in (b"100644", b"100755") or kind != b"blob":
            continue
        if not size.isdigit() or not re.fullmatch(b"[0-9a-f]{40}", oid):
            raise ValueError("invalid_blob_entry")
        if int(size) <= 150000:
            entries.append((path, oid, int(size)))
    entries.sort()
    total = sum(size for _, _, size in entries)
    if total > 12000000:
        raise ValueError("source_corpus_too_large")
    blobs = {}
    if entries:
        result = subprocess.run(
            ["git", "-c", "safe.directory=/testbed", "cat-file", "--batch"],
            cwd="/testbed", env=env, input=b"".join(oid + b"\n" for _, oid, _ in entries),
            capture_output=True, timeout=15, check=False)
        if result.returncode != 0 or len(result.stderr) > 10000 \
                or len(result.stdout) > total + len(entries) * 100:
            raise RuntimeError("git_batch_read_failed")
        offset = 0
        for path, oid, size in entries:
            end = result.stdout.find(b"\n", offset)
            if end < 0 or result.stdout[offset:end] != oid + b" blob " + str(size).encode("ascii"):
                raise ValueError("git_batch_header_mismatch")
            offset = end + 1
            blob = result.stdout[offset:offset + size]
            offset += size
            if len(blob) != size or result.stdout[offset:offset+1] != b"\n":
                raise ValueError("git_batch_blob_mismatch")
            offset += 1
            blobs[path] = blob
        if offset != len(result.stdout):
            raise ValueError("git_batch_trailing_data")
    emit(kind="context", base_commit=commit,
         files=rank_context(blobs, terms, hints, options, symbols))
except Exception as exc:
    emit(kind="error", reason=type(exc).__name__, detail=str(exc)[:100])
'''


def _v21_source_script() -> str:
    import inspect
    from . import context_grounding
    original = _v7_source_script()
    anchor = "files=rank_context(blobs, terms, hints, options, symbols)"
    if original.count(anchor) != 1:
        raise RuntimeError("grounded retrieval bootstrap anchor changed")
    return inspect.getsource(context_grounding) + "\n" + original.replace(
        anchor, "files=grounded_rank_context(blobs, terms, hints, options, symbols, rank_context)", 1)


def validate_source_context(context: object, issue: PublicIssueContext) -> None:
    """V7 public context allowlist, also checked when replaying saved runs."""
    if not isinstance(context, dict) or set(context) != {"base_commit", "files"} \
            or context["base_commit"] != issue.base_commit \
            or not isinstance(context["files"], list) or len(context["files"]) > 3:
        raise ValueError("invalid v7 buggy-source context")
    paths = set()
    for item in context["files"]:
        if not isinstance(item, dict) or set(item) != {"path", "blob_sha256", "snippet"}:
            raise ValueError("invalid v7 source file fields")
        path = item["path"]
        if not isinstance(path, str) or not _SAFE_PATH.fullmatch(path) or len(path) > 180 \
                or any(part in {"", ".", ".."} for part in path.split("/")) or path in paths \
                or not isinstance(item["blob_sha256"], str) or not _SHA.fullmatch(item["blob_sha256"]) \
                or not isinstance(item["snippet"], str) or len(item["snippet"].encode("utf-8")) > 1800:
            raise ValueError("invalid or duplicate v7 buggy-source file")
        paths.add(path)


def retrieve_buggy_source_context(plan: ContainerPlan, issue: PublicIssueContext, *,
                                  validation_profile: str = "v2",
                                  corpus_limit_bytes: int = 12_000_000) -> dict:
    if not isinstance(plan, ContainerPlan) or not isinstance(issue, PublicIssueContext):
        raise ValueError("invalid context retrieval inputs")
    if not re.fullmatch(r"[0-9a-f]{40}", issue.base_commit):
        raise ValueError("base commit must be a full SHA-1")
    if type(corpus_limit_bytes) is not int or corpus_limit_bytes not in {12_000_000,60_000_000} \
            or (corpus_limit_bytes!=12_000_000 and validation_profile!='v37'):
        raise ValueError('unsupported source corpus limit')
    if validation_profile not in {"v2", "v3", "v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        raise ValueError("unsupported source retrieval profile")
    query = query_from_issue(issue.problem_statement)
    if validation_profile in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        from .source_ranking import query_terms, query_symbols
        query["terms"] = query_terms(issue.problem_statement)
        query["symbols"] = [symbol for symbol in query_symbols(issue.problem_statement) if symbol in query["terms"]]
    payload = json.dumps({"base_commit": issue.base_commit,
                          **query},
                         separators=(",", ":")).encode("utf-8")
    if len(payload) > 4096:
        raise ValueError("source query is too large")
    script = _v21_source_script() if validation_profile in {"v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else _v7_source_script() if validation_profile in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else _SOURCE_SCRIPT
    if corpus_limit_bytes!=12_000_000:
        anchor='if total > 12000000:'
        if script.count(anchor)!=1:raise RuntimeError('bounded source corpus marker changed')
        script=script.replace(anchor,f'if total > {corpus_limit_bytes}:',1)
    transport = run_fixed_python_container(plan, script, payload)
    process = transport.process
    if process.timed_out or process.output_exceeded or process.returncode != 0 \
            or len(process.stdout) > 20000:
        raise RuntimeError("bounded source retrieval failed")
    try:
        result = json.loads(process.stdout)
    except (UnicodeError, ValueError) as exc:
        raise RuntimeError("source retrieval returned invalid JSON") from exc
    if isinstance(result, dict) and result.get("kind") == "error":
        raise RuntimeError(f"source retrieval failed inside container: {result.get('reason')}: {result.get('detail')}")
    if not isinstance(result, dict) or result.get("kind") != "context" \
            or result.get("base_commit") != issue.base_commit \
            or not isinstance(result.get("files"), list) or len(result["files"]) > 3:
        raise RuntimeError("source retrieval returned an invalid contract")
    for item in result["files"]:
        if not isinstance(item, dict) or set(item) != {"path", "blob_sha256", "snippet"} \
                or not isinstance(item["path"], str) or not _SAFE_PATH.fullmatch(item["path"]) \
                or ".." in item["path"].split("/") \
                or not isinstance(item["blob_sha256"], str) or not _SHA.fullmatch(item["blob_sha256"]) \
                or not isinstance(item["snippet"], str) or len(item["snippet"]) > 1800:
            raise RuntimeError("source retrieval returned an invalid file")
    context = {"base_commit": issue.base_commit, "files": result["files"]}
    if validation_profile in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        validate_source_context(context, issue)
    return context
