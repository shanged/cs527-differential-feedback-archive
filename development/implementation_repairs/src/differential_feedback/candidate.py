from __future__ import annotations

import ast
from dataclasses import asdict, dataclass
from difflib import SequenceMatcher, unified_diff
import json
from pathlib import Path


@dataclass(frozen=True)
class PairCandidate:
    target_test: str
    control_test: str
    intended_delta: str
    expected_target_behavior: str
    expected_control_behavior: str


@dataclass(frozen=True)
class TargetCandidate:
    target_test: str
    expected_buggy_behavior: str


@dataclass(frozen=True)
class ValidationFinding:
    code: str
    severity: str
    message: str


@dataclass(frozen=True)
class CandidateValidation:
    valid: bool
    similarity_ratio: float
    findings: tuple[ValidationFinding, ...]
    unified_diff: str

    def to_dict(self) -> dict:
        return asdict(self)


def load_candidate(path: Path) -> PairCandidate:
    data = json.loads(path.read_text(encoding="utf-8"))
    return parse_candidate_object(data)


def parse_candidate_object(data: object) -> PairCandidate:
    """Validate response structure again, even when the API requested a schema."""
    if not isinstance(data, dict) or set(data) != {
        "target_test", "control_test", "intended_delta", "expected_buggy_behavior"
    }:
        raise ValueError("candidate must contain exactly the four schema fields")
    behavior = data["expected_buggy_behavior"]
    if not isinstance(behavior, dict) or set(behavior) != {"target", "control"}:
        raise ValueError("expected_buggy_behavior must contain target and control")
    for key in ("target_test", "control_test", "intended_delta"):
        if not isinstance(data[key], str) or not data[key].strip():
            raise ValueError(f"{key} must be nonempty text")
    for key in ("target", "control"):
        if not isinstance(behavior[key], str) or not behavior[key].strip():
            raise ValueError(f"expected_buggy_behavior.{key} must be nonempty text")
    return PairCandidate(
        target_test=data["target_test"],
        control_test=data["control_test"],
        intended_delta=data["intended_delta"],
        expected_target_behavior=behavior["target"],
        expected_control_behavior=behavior["control"],
    )


def parse_target_candidate_object(data: object) -> TargetCandidate:
    if not isinstance(data, dict) or set(data) != {"target_test", "expected_buggy_behavior"}:
        raise ValueError("target candidate must contain exactly the two schema fields")
    if not all(isinstance(data[key], str) and data[key].strip() for key in data):
        raise ValueError("target candidate fields must be nonempty text")
    return TargetCandidate(data["target_test"], data["expected_buggy_behavior"])


def _parse(label: str, code: str, findings: list[ValidationFinding]) -> ast.AST | None:
    try:
        return ast.parse(code)
    except SyntaxError as exc:
        findings.append(
            ValidationFinding(
                code=f"{label}_syntax_error",
                severity="error",
                message=f"{label} is not valid Python: {exc.msg} at line {exc.lineno}",
            )
        )
        return None


def _has_oracle(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert):
            return True
        if isinstance(node, ast.With):
            for item in node.items:
                expression = item.context_expr
                if isinstance(expression, ast.Call):
                    name = ast.unparse(expression.func)
                    if name.endswith("raises") or name.endswith("warns"):
                        return True
    return False


def _source_similarity(left: str, right: str) -> float:
    """Include an exact prefix/suffix alignment in the heuristic match score.

    SequenceMatcher's popular-character heuristic can lose almost the entire
    suffix after a single literal edit. Counting disjoint unchanged edges is
    linear, certifies real matching characters, and avoids disabling autojunk
    on up to 20 KB of repetitive, model-supplied source (quadratic worst case).
    Semantic minimality and shared-oracle checks remain separate requirements.
    """
    total = len(left) + len(right)
    if not total:
        return 1.0
    limit = min(len(left), len(right))
    prefix = 0
    while prefix < limit and left[prefix] == right[prefix]:
        prefix += 1
    suffix = 0
    while suffix < limit - prefix and left[-suffix - 1] == right[-suffix - 1]:
        suffix += 1
    edge_score = 2 * (prefix + suffix) / total
    # For the intended single-edit case, the exact edge alignment already
    # proves the similarity bound; no expensive sequence search is necessary.
    if edge_score >= 0.99:
        return edge_score
    return max(edge_score, SequenceMatcher(None, left, right).ratio())


def _single_case_findings(tree: ast.AST, label: str) -> list[ValidationFinding]:
    # Fixture parameter sets and module-level pytestmark can expand one
    # syntactic function into multiple collected cases as well. Embedded child
    # programs are string literals here and are deliberately not interpreted.
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        if node.func.attr == 'parametrize' or (
                node.func.attr == 'fixture' and any(k.arg == 'params' for k in node.keywords)):
            return [ValidationFinding(
                f"{label}_parametrized_test", "error",
                "The standalone runner supports one collected case. Remove outer-test or "
                "fixture parametrization and select one issue-supported input; do not change the oracle.")]
    aliases = {node.asname or node.name for item in ast.walk(tree)
               if isinstance(item, ast.ImportFrom)
               for node in item.names if node.name == "parametrize"}
    for test in ast.walk(tree):
        if not isinstance(test, (ast.FunctionDef, ast.AsyncFunctionDef)) or not test.name.startswith("test_"):
            continue
        for decorator in test.decorator_list:
            func = decorator.func if isinstance(decorator, ast.Call) else decorator
            if (isinstance(func, ast.Attribute) and func.attr == "parametrize"
                    or isinstance(func, ast.Name) and func.id in aliases):
                return [ValidationFinding(
                    f"{label}_parametrized_test", "error",
                    "The standalone runner requires exactly one collected test case. "
                    "Choose one issue-supported input instead of parametrizing the outer test; "
                    "keep the same operation and oracle.")]
    return []


def validate_target_candidate(candidate: TargetCandidate) -> CandidateValidation:
    findings: list[ValidationFinding] = []
    if not isinstance(candidate, TargetCandidate):
        raise ValueError("candidate must be a TargetCandidate")
    if len(candidate.target_test) > 20_000:
        findings.append(ValidationFinding("oversized_candidate", "error", "Candidate exceeds 20,000 characters."))
        return CandidateValidation(False, 0.0, tuple(findings), "")
    tree = _parse("target", candidate.target_test, findings)
    if tree is not None:
        findings.extend(_single_case_findings(tree, "target"))
    if tree is not None:
        tests = [node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                 and node.name.startswith("test_")]
        if len(tests) != 1:
            findings.append(ValidationFinding("target_test_count", "error", f"target must define exactly one test_ function; found {len(tests)}."))
        if any(arg.arg == "pytester" for test in tests
               for arg in (*test.args.posonlyargs, *test.args.args, *test.args.kwonlyargs)):
            findings.append(ValidationFinding("target_unsupported_fixture", "error",
                                              "target requests pytester, which this runner does not enable."))
        if not any(_has_oracle(test) for test in tests):
            findings.append(ValidationFinding("target_missing_oracle", "error",
                                              "target test function needs an explicit assert, pytest.raises, or pytest.warns oracle."))
    return CandidateValidation(not findings, 1.0, tuple(findings), "")


def validate_candidate(
    candidate: PairCandidate, *, minimum_similarity: float = 0.65
) -> CandidateValidation:
    findings: list[ValidationFinding] = []
    if not 0 <= minimum_similarity <= 1:
        raise ValueError("minimum_similarity must be between 0 and 1")
    if max(len(candidate.target_test), len(candidate.control_test)) > 20_000:
        findings.append(ValidationFinding("oversized_candidate", "error", "Candidate exceeds 20,000 characters."))
        return CandidateValidation(False, 0.0, tuple(findings), "")
    target_tree = _parse("target", candidate.target_test, findings)
    control_tree = _parse("control", candidate.control_test, findings)
    similarity = _source_similarity(candidate.target_test, candidate.control_test)

    if candidate.target_test.strip() == candidate.control_test.strip():
        findings.append(
            ValidationFinding(
                code="identical_pair",
                severity="error",
                message="Target and control are identical; no trigger distinction exists.",
            )
        )
    elif similarity < minimum_similarity:
        findings.append(
            ValidationFinding(
                code="nonminimal_pair",
                severity="error",
                message=(
                    f"Target/control similarity is {similarity:.2f}, below the "
                    f"configured minimum {minimum_similarity:.2f}."
                ),
            )
        )

    if not candidate.intended_delta.strip():
        findings.append(
            ValidationFinding(
                code="missing_delta",
                severity="error",
                message="The candidate does not describe its intended semantic difference.",
            )
        )

    for label, tree in (("target", target_tree), ("control", control_tree)):
        if tree is None:
            continue
        findings.extend(_single_case_findings(tree, label))
        tests = [node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_")]
        if len(tests) != 1:
            findings.append(ValidationFinding(f"{label}_test_count", "error", f"{label} must define exactly one test_ function; found {len(tests)}."))
        # The executor writes a standalone test file outside the repository's
        # conftest.py tree and does not load the optional pytester plugin.
        # A missing fixture is an infrastructure error, not a bug reproduction.
        if any(
            argument.arg == "pytester"
            for test in tests
            for argument in (*test.args.posonlyargs, *test.args.args, *test.args.kwonlyargs)
        ):
            findings.append(ValidationFinding(
                code=f"{label}_unsupported_fixture",
                severity="error",
                message=f"{label} requests pytester, which is not enabled in the isolated standalone test runner.",
            ))
        if not any(_has_oracle(test) for test in tests):
            findings.append(
                ValidationFinding(
                    code=f"{label}_missing_oracle",
                    severity="error",
                    message=(f"{label} test function needs an explicit assert, "
                             "pytest.raises, or pytest.warns oracle; helper assertion calls "
                             "are not accepted by this conservative static check."),
                )
            )

    diff = "\n".join(
        unified_diff(
            candidate.control_test.splitlines(),
            candidate.target_test.splitlines(),
            fromfile="control.py",
            tofile="target.py",
            lineterm="",
        )
    )
    return CandidateValidation(
        valid=not any(finding.severity == "error" for finding in findings),
        similarity_ratio=similarity,
        findings=tuple(findings),
        unified_diff=diff,
    )

