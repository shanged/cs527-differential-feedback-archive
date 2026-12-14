"""Conservative offline review flags for saved, generated test candidates.

These checks supplement execution and human issue-alignment review. They do
not alter the frozen v1 generation or its recorded experimental outcomes.
"""

from __future__ import annotations

import ast
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class AuditFinding:
    member: str
    code: str
    severity: str
    explanation: str


def _literal_text(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = _literal_text(node.left)
        right = _literal_text(node.right)
        return left + right if left is not None and right is not None else None
    if isinstance(node, ast.JoinedStr):
        # A dynamic fragment might define the collectable function. Treat the
        # complete embedded file as unknown rather than proving zero tests
        # from only the visible fragments.
        if any(not isinstance(value, ast.Constant) for value in node.values):
            return None
        return "".join(value.value for value in node.values
                       if isinstance(value.value, str))
    return None


def _nested_pytest_path_names(tree: ast.AST) -> tuple[bool, set[str]]:
    found = False
    names: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute) \
                or node.func.attr not in {"run", "Popen", "check_call", "check_output"} \
                or not isinstance(node.func.value, ast.Name) \
                or node.func.value.id != "subprocess" or not node.args:
            continue
        argv = node.args[0]
        if isinstance(argv, (ast.List, ast.Tuple)):
            strings = [item.value for item in argv.elts
                       if isinstance(item, ast.Constant) and isinstance(item.value, str)]
            if ("-m" in strings and "pytest" in strings) or \
                    (argv.elts and isinstance(argv.elts[0], ast.Constant)
                     and isinstance(argv.elts[0].value, str)
                     and argv.elts[0].value.rsplit("/", 1)[-1] in {"pytest", "py.test"}):
                found = True
                for item in argv.elts:
                    if isinstance(item, ast.Name):
                        names.add(item.id)
                    elif isinstance(item, ast.Call) and isinstance(item.func, ast.Name) \
                            and item.func.id == "str" and len(item.args) == 1 \
                            and isinstance(item.args[0], ast.Name):
                        names.add(item.args[0].id)
    return found, names


def _collectable_inner_test(source: str) -> bool | None:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                and node.name.startswith("test_"):
            return True
        if isinstance(node, ast.ClassDef) and node.name.startswith("Test") \
                and any(isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
                        and child.name.startswith("test_") for child in node.body):
            return True
    return False


def _oracle_shape(tree: ast.AST) -> tuple[str, ...]:
    tests = [node for node in ast.walk(tree)
             if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
             and node.name.startswith("test_")]
    if len(tests) != 1:
        return ()
    oracle_nodes: list[ast.AST] = []
    for node in ast.walk(tests[0]):
        if isinstance(node, ast.Assert):
            oracle_nodes.append(node)
        elif isinstance(node, (ast.With, ast.AsyncWith)):
            for item in node.items:
                expression = item.context_expr
                if isinstance(expression, ast.Call) \
                        and isinstance(expression.func, ast.Attribute) \
                        and expression.func.attr in {"raises", "warns"}:
                    # The body contains the trigger and is not part of the
                    # exception oracle's structure.
                    oracle_nodes.append(expression)
    return tuple(sorted(ast.dump(node, include_attributes=False) for node in oracle_nodes))


def _source_read_in_oracle(tree: ast.AST) -> set[str]:
    """Names of generated files whose source text influences an assertion."""
    names: set[str] = set()
    for test in ast.walk(tree):
        if not isinstance(test, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                or not test.name.startswith("test_"):
            continue
        assignments: dict[str, list[ast.AST]] = {}
        for node in ast.walk(test):
            if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                    and isinstance(node.targets[0], ast.Name):
                assignments.setdefault(node.targets[0].id, []).append(node.value)
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) \
                    and node.value is not None:
                assignments.setdefault(node.target.id, []).append(node.value)
            elif isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name):
                assignments.setdefault(node.target.id, []).append(node)
        # A unique simple assignment lets an assertion use a read_text result
        # through a local variable. Reassigned values remain unknown.
        reads: dict[str, str] = {}
        for alias, values in assignments.items():
            if len(values) != 1:
                continue
            value = values[0]
            if isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute) \
                    and value.func.attr == "read_text" \
                    and isinstance(value.func.value, ast.Name):
                reads[alias] = value.func.value.id
        for node in ast.walk(test):
            if not isinstance(node, ast.Assert):
                continue
            for child in ast.walk(node.test):
                if isinstance(child, ast.Call) and isinstance(child.func, ast.Attribute) \
                        and child.func.attr == "read_text" \
                        and isinstance(child.func.value, ast.Name):
                    names.add(child.func.value.id)
                elif isinstance(child, ast.Name) and child.id in reads:
                    names.add(reads[child.id])
    return names


def _written_source_literals(tree: ast.AST, names: set[str]) -> dict[str, tuple[str, ...]]:
    values: dict[str, list[str]] = {name: [] for name in names}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr == "write_text" and node.args \
                and isinstance(node.func.value, ast.Name) \
                and node.func.value.id in names:
            literal = _literal_text(node.args[0])
            if literal is not None:
                values[node.func.value.id].append(literal)
    return {name: tuple(items) for name, items in values.items() if items}


def _assert_only_literal_bindings(tree: ast.AST) -> dict[str, str]:
    """Literal expectations assigned once and read only by assertions."""
    tests = [node for node in ast.walk(tree)
             if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
             and node.name.startswith("test_")]
    if len(tests) != 1:
        return {}
    test = tests[0]
    assignments: dict[str, list[str | None]] = {}
    for node in ast.walk(test):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    assignments.setdefault(target.id, []).append(_literal_text(node.value))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            assignments.setdefault(node.target.id, []).append(
                _literal_text(node.value) if node.value is not None else None)
        elif isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name):
            assignments.setdefault(node.target.id, []).append(None)
    asserted: set[str] = set()
    used_elsewhere: set[str] = set()
    def visit(node: ast.AST, in_assertion: bool = False) -> None:
        if isinstance(node, ast.Assert):
            visit(node.test, True)
            if node.msg is not None:
                visit(node.msg, True)
            return
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            (asserted if in_assertion else used_elsewhere).add(node.id)
        for child in ast.iter_child_nodes(node):
            visit(child, in_assertion)
    visit(test)
    return {name: values[0] for name, values in assignments.items()
            if len(values) == 1 and values[0] is not None
            and name in asserted and name not in used_elsewhere}


def _unconditional_failure(tree: ast.AST) -> bool:
    """Recognize only obvious always-fail statements in a top-level test body."""
    tests = [node for node in getattr(tree, "body", ())
             if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
             and node.name.startswith("test_")]
    for test in tests:
        for statement in test.body:
            if isinstance(statement, ast.Assert) and isinstance(statement.test, ast.Constant) \
                    and statement.test.value in (False, 0, None):
                return True
            if isinstance(statement, ast.Raise) and statement.exc is not None:
                raised = statement.exc
                if isinstance(raised, ast.Call):
                    raised = raised.func
                if isinstance(raised, ast.Name) and raised.id == "AssertionError":
                    return True
            if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call):
                called = statement.value.func
                if isinstance(called, ast.Attribute) and called.attr == "fail" \
                        and isinstance(called.value, ast.Name) and called.value.id == "pytest":
                    return True
    return False


def audit_candidate(candidate: dict[str, Any]) -> dict[str, Any]:
    """Flag objective structural risks; never infer issue relevance."""
    if not isinstance(candidate, dict):
        raise ValueError("candidate must be an object")
    members = [name for name in ("target_test", "control_test") if name in candidate]
    if not members or any(not isinstance(candidate[name], str)
                          or not 0 < len(candidate[name]) <= 20_000 for name in members):
        raise ValueError("candidate source is missing or oversized")
    trees: dict[str, ast.AST] = {}
    findings: list[AuditFinding] = []
    for name in members:
        try:
            tree = ast.parse(candidate[name])
        except SyntaxError:
            findings.append(AuditFinding(name, "invalid_python", "error",
                                         "Candidate source cannot be parsed as Python."))
            continue
        trees[name] = tree
        if _unconditional_failure(tree):
            findings.append(AuditFinding(
                name, "unconditional_failure_oracle", "error",
                "The test contains a top-level assertion or failure that always fails, "
                "regardless of the reported bug.",
            ))
        nested_pytest, nested_path_names = _nested_pytest_path_names(tree)
        if not nested_pytest:
            continue
        inner_sources = [
            _literal_text(node.args[0]) for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == "write_text" and node.args
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id in nested_path_names
        ]
        if any(source is not None and _collectable_inner_test(source) is False
               for source in inner_sources):
            findings.append(AuditFinding(
                name, "inner_pytest_no_test_function", "error",
                "An embedded pytest file has no statically collectable test_ function; "
                "verify actual inner collection before treating an outer failure as reproduction.",
            ))
        elif not inner_sources or any(source is None or _collectable_inner_test(source) is None
                                      for source in inner_sources):
            findings.append(AuditFinding(
                name, "inner_pytest_source_unverified", "review",
                "The inner pytest file is built dynamically; static inspection cannot verify collection.",
            ))
    if "target_test" in trees and "control_test" in trees:
        target_oracles = _oracle_shape(trees["target_test"])
        control_oracles = _oracle_shape(trees["control_test"])
        if target_oracles and control_oracles and target_oracles != control_oracles:
            findings.append(AuditFinding(
                "pair", "oracle_structure_differs", "review",
                "Target and control use different outer assertions or exception oracles; "
                "review whether the control still tests the same expected behavior.",
            ))
        # Identical assertion syntax can still change meaning when its
        # expected value is inferred from an embedded file that differs
        # between target and control (as in the v2 pytest-5221 control).
        target_reads = _source_read_in_oracle(trees["target_test"])
        control_reads = _source_read_in_oracle(trees["control_test"])
        shared_reads = target_reads & control_reads
        target_writes = _written_source_literals(trees["target_test"], shared_reads)
        control_writes = _written_source_literals(trees["control_test"], shared_reads)
        if any(target_writes[name] != control_writes[name]
               for name in target_writes.keys() & control_writes.keys()):
            findings.append(AuditFinding(
                "pair", "source_dependent_oracle_changed", "review",
                "The same assertion reads a generated file whose literal content differs "
                "between target and control; check whether the expected behavior changed.",
            ))
        target_literals = _assert_only_literal_bindings(trees["target_test"])
        control_literals = _assert_only_literal_bindings(trees["control_test"])
        if any(target_literals[name] != control_literals[name]
               for name in target_literals.keys() & control_literals.keys()):
            findings.append(AuditFinding(
                "pair", "oracle_expected_literal_changed", "review",
                "A literal value used only as an assertion expectation differs between "
                "target and control; check whether the oracle changed.",
            ))
    return {"requires_review": bool(findings),
            "findings": [asdict(finding) for finding in findings],
            "note": "Static flags do not establish issue alignment or replace fixed-code execution."}


def audit_completed_run(run: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(run, dict) or not isinstance(run.get("attempts"), list) \
            or not run["attempts"] or not isinstance(run.get("instance_id"), str):
        raise ValueError("run artifact has no auditable attempts")
    last = run["attempts"][-1]
    if not isinstance(last, dict) or not isinstance(last.get("analysis"), dict):
        raise ValueError("last attempt has no analysis")
    result = audit_candidate(last["analysis"].get("candidate"))
    if run.get("validation_profile") in {"v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        from .semantic_checks import audit_oracle_semantics
        result["oracle_semantics"] = audit_oracle_semantics(last["analysis"].get("candidate"))
    return {"instance_id": run["instance_id"],
            "configuration": run.get("configuration", "differential"),
            "run_status": run.get("status"),
            "attempt_number": last.get("number"), **result}
