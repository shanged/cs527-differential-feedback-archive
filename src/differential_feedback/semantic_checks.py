"""Bounded static oracle checks, never a semantic correctness verdict.

Only literal/pure expressions are interpreted; candidate calls are never run.
Unknown values stay unknown. The v6 policy blocks explicit risks and still
requires independent issue/target/control review.
"""

from __future__ import annotations

import ast
from copy import deepcopy
from dataclasses import dataclass, field, replace
import math
from typing import Any


_UNKNOWN = object()
_MAX_DEPTH = 32


def input_only_oracle_delta(target: str, control: str) -> bool:
    """Allow one literal actual-call argument change with a fixed literal oracle.

    Do not normalize expected values, function names, operators, exception
    contexts, keyword names, or arbitrary differences inside assertions.
    """
    def shapes(source: str) -> tuple[list[str], list[Any]]:
        tree = ast.parse(source)
        assertions = [node for node in ast.walk(tree) if isinstance(node, ast.Assert)]
        contexts = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute) and node.func.attr in {"raises", "warns"}]
        normalized = []
        arguments = []
        for original in assertions:
            node = deepcopy(original)
            test = node.test
            if isinstance(test, ast.Compare) and len(test.ops) == 1:
                for actual, expected in ((test.left, test.comparators[0]), (test.comparators[0], test.left)):
                    if isinstance(actual, ast.Call) and isinstance(expected, ast.Constant):
                        for index, arg in enumerate(actual.args):
                            if isinstance(arg, ast.Constant):
                                arguments.append((type(arg.value).__name__, repr(arg.value)))
                                actual.args[index] = ast.Name(id="__v6_literal_input__", ctx=ast.Load())
                        for kw in actual.keywords:
                            if isinstance(kw.value, ast.Constant):
                                arguments.append((type(kw.value.value).__name__, repr(kw.value.value)))
                                kw.value = ast.Name(id="__v6_literal_input__", ctx=ast.Load())
            normalized.append(ast.dump(node, include_attributes=False))
        normalized += [ast.dump(node, include_attributes=False) for node in contexts]
        return normalized, arguments
    try:
        target_shape, target_inputs = shapes(target)
        control_shape, control_inputs = shapes(control)
    except (SyntaxError, RecursionError, ValueError):
        return False
    return (bool(target_shape) and target_shape == control_shape
            and len(target_inputs) == len(control_inputs)
            and sum(left != right for left, right in zip(target_inputs, control_inputs)) == 1)


@dataclass(frozen=True)
class _Value:
    literal: Any = _UNKNOWN
    identity: tuple[str, ...] | None = None
    symbol: str | None = None
    inputs: frozenset[tuple[str, ...]] = frozenset()
    outputs: frozenset[int] = frozenset()
    process: int | None = None
    returncode_of: int | None = None
    input_literals: tuple[tuple[tuple[str, ...], str | bytes], ...] = ()
    fields: dict[str, "_Value"] = field(default_factory=dict)


@dataclass
class _Analysis:
    oracles: list[list[tuple[_Value, _Value]]] = field(default_factory=list)
    findings: list[dict[str, str]] = field(default_factory=list)
    exceptions: list[list[_Value]] = field(default_factory=list)


def _known(value: Any) -> bool:
    if value is None or type(value) in {bool, int, float, str, bytes}:
        return (not isinstance(value, (str, bytes)) or len(value) <= 20_000) and (
            type(value) is not int or value.bit_length() <= 256) and (
            type(value) is not float or math.isfinite(value))
    return False


def _literal(value: Any) -> _Value:
    return _Value(literal=value) if _known(value) else _Value()


def _qualname(node: ast.AST, imports: dict[str, str]) -> str:
    if isinstance(node, ast.Name):
        return imports.get(node.id, node.id)
    if isinstance(node, ast.Attribute):
        return _qualname(node.value, imports) + "." + node.attr
    return ""


def _is_process_run(node: ast.Call, imports: dict[str, str]) -> bool:
    # Track the result rather than guessing from argv text. This also covers
    # keyword argv and commands assembled in variables. The precondition is
    # useful for any subprocess output oracle, not only pytest diagnostics.
    return _qualname(node.func, imports) in {"subprocess.run", "subprocess.Popen"}


def _value(node: ast.AST, env: dict[str, _Value], imports: dict[str, str],
           calls: dict[int, int], depth: int = 0) -> _Value:
    if depth > _MAX_DEPTH:
        return _Value()
    def read(child: ast.AST) -> _Value:
        return _value(child, env, imports, calls, depth + 1)
    if isinstance(node, ast.Constant):
        return _literal(node.value)
    if isinstance(node, ast.Name):
        return env.get(node.id, _Value(identity=(node.id,), symbol=imports.get(node.id, node.id)))
    if isinstance(node, ast.Attribute):
        base = read(node.value)
        identity = base.identity + (node.attr,) if base.identity else None
        if node.attr in base.fields:
            return replace(base.fields[node.attr], identity=identity)
        if base.process is not None:
            if node.attr == "returncode":
                return _Value(returncode_of=base.process, identity=identity)
            if node.attr in {"stdout", "stderr"}:
                return _Value(outputs=frozenset({base.process}), identity=identity)
        return _Value(identity=identity, inputs=base.inputs, outputs=base.outputs,
                      input_literals=base.input_literals,
                      symbol=base.symbol + "." + node.attr if base.symbol else None)
    if isinstance(node, ast.IfExp):
        condition = read(node.test)
        if condition.literal is not _UNKNOWN:
            # A selected branch is a computed expectation, not an identity
            # alias of an input. Do not exempt it from expectation checks.
            return replace(read(node.body if condition.literal else node.orelse), identity=None)
        return _Value()
    if isinstance(node, ast.UnaryOp):
        operand = read(node.operand)
        if operand.literal is _UNKNOWN:
            return _Value(outputs=operand.outputs, inputs=operand.inputs)
        if isinstance(node.op, ast.Not):
            return _literal(not operand.literal)
        if type(operand.literal) in {int, float}:
            if isinstance(node.op, ast.USub):
                return _literal(-operand.literal)
            if isinstance(node.op, ast.UAdd):
                return _literal(+operand.literal)
        return _Value()
    if isinstance(node, ast.BinOp):
        left, right = read(node.left), read(node.right)
        if isinstance(node.op, ast.Add) and left.literal is not _UNKNOWN and right.literal is not _UNKNOWN:
            if type(left.literal) is type(right.literal) and type(left.literal) in {str, bytes, int, float}:
                return _literal(left.literal + right.literal)
        return _Value(inputs=left.inputs | right.inputs, outputs=left.outputs | right.outputs,
                      input_literals=left.input_literals + right.input_literals)
    if isinstance(node, ast.Compare) and len(node.ops) == 1:
        left, right = read(node.left), read(node.comparators[0])
        if left.literal is not _UNKNOWN and right.literal is not _UNKNOWN:
            op = node.ops[0]
            if isinstance(op, ast.Eq):
                return _literal(left.literal == right.literal)
            if isinstance(op, ast.NotEq):
                return _literal(left.literal != right.literal)
            if type(left.literal) is type(right.literal) and type(left.literal) in {str, bytes, int, float}:
                if isinstance(op, ast.Lt):
                    return _literal(left.literal < right.literal)
                if isinstance(op, ast.LtE):
                    return _literal(left.literal <= right.literal)
                if isinstance(op, ast.Gt):
                    return _literal(left.literal > right.literal)
                if isinstance(op, ast.GtE):
                    return _literal(left.literal >= right.literal)
            if type(right.literal) in {str, bytes} and type(left.literal) is type(right.literal):
                if isinstance(op, ast.In):
                    return _literal(left.literal in right.literal)
                if isinstance(op, ast.NotIn):
                    return _literal(left.literal not in right.literal)
        return _Value()
    if isinstance(node, ast.JoinedStr):
        parts = []
        values = []
        dynamic = False
        for part in node.values:
            if isinstance(part, ast.Constant) and isinstance(part.value, str):
                parts.append(part.value)
            elif isinstance(part, ast.FormattedValue) and part.format_spec is None:
                observed = read(part.value)
                values.append(observed)
                value = observed.literal
                if value is _UNKNOWN or part.conversion not in {-1, 115, 114, 97}:
                    dynamic = True
                else:
                    parts.append(repr(value) if part.conversion == 114 else
                                 ascii(value) if part.conversion == 97 else str(value))
            elif isinstance(part, ast.FormattedValue):
                values.extend((read(part.value), read(part.format_spec)))
                dynamic = True
            else:
                return _Value()
            if sum(len(part) for part in parts) > 20_000:
                return _Value()
        if dynamic:
            return _Value(inputs=frozenset(item for value in values for item in value.inputs),
                          outputs=frozenset(pid for value in values for pid in value.outputs))
        return _literal("".join(parts))
    if isinstance(node, (ast.List, ast.Tuple, ast.Set, ast.Dict)):
        values = [read(child) for child in ast.iter_child_nodes(node) if isinstance(child, ast.expr)]
        return _Value(inputs=frozenset(item for value in values for item in value.inputs),
                      outputs=frozenset(pid for value in values for pid in value.outputs))
    if isinstance(node, ast.Subscript):
        base = read(node.value)
        return _Value(inputs=base.inputs, outputs=base.outputs)
    if isinstance(node, ast.Call):
        if _is_process_run(node, imports):
            return _Value(process=calls[id(node)])
        values = [read(arg) for arg in node.args] + [read(kw.value) for kw in node.keywords]
        if isinstance(node.func, ast.Attribute):
            receiver = read(node.func.value)
            values.append(receiver)
            if receiver.process is not None and node.func.attr == "wait":
                return _Value(returncode_of=receiver.process)
        inputs = frozenset(identity for value in values for identity in value.inputs)
        inputs |= frozenset(value.identity for value in values if value.identity)
        outputs = frozenset(pid for value in values for pid in value.outputs)
        outputs |= frozenset(value.process for value in values if value.process is not None)
        # Do not assume arbitrary constructors copy their keywords to object
        # attributes. Only model the two simple, explicitly supported records.
        fields = ({kw.arg: read(kw.value) for kw in node.keywords if kw.arg is not None}
                  if _qualname(node.func, imports) in {"logging.LogRecord", "types.SimpleNamespace"}
                  else {})
        literals = [item for value in values for item in value.input_literals]
        for value in values:
            if value.identity:
                if type(value.literal) in {str, bytes}:
                    literals.append((value.identity, value.literal))
                for key, item in value.fields.items():
                    if type(item.literal) in {str, bytes}:
                        literals.append((value.identity + (key,), item.literal))
        return _Value(inputs=inputs, outputs=outputs, fields=fields,
                      input_literals=tuple(dict.fromkeys(literals))[:64])
    return _Value()


def _finding(member: str, code: str, message: str) -> dict[str, str]:
    return {"member": member, "code": code, "severity": "error", "explanation": message}


def _analyze(source: str, member: str) -> _Analysis:
    result = _Analysis()
    tree = ast.parse(source)
    nodes = list(ast.walk(tree))
    if len(nodes) > 6000:
        raise ValueError("semantic check AST exceeds 6000 nodes")
    imports: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.Import):
            imports.update({alias.asname or alias.name.split(".")[0]: alias.name for alias in node.names})
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.update({alias.asname or alias.name: node.module + "." + alias.name for alias in node.names})
    tests = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
             and node.name.startswith("test_")]
    if len(tests) != 1:
        result.findings.append(_finding(member, "oracle_analysis_unavailable",
            "V6 requires one standalone module-level test function for bounded oracle analysis."))
        return result
    calls = {id(node): index for index, node in enumerate(
        node for node in nodes if isinstance(node, ast.Call) and _is_process_run(node, imports))}
    env: dict[str, _Value] = {}
    preconditions: set[int] = set()

    def read(node: ast.AST) -> _Value:
        return _value(node, env, imports, calls)

    def statements(body: list[ast.stmt], depth: int = 0) -> None:
        if depth > _MAX_DEPTH:
            return
        for statement in body:
            if isinstance(statement, (ast.Assign, ast.AnnAssign)):
                value = read(statement.value) if statement.value is not None else _Value()
                targets = statement.targets if isinstance(statement, ast.Assign) else [statement.target]
                for target in targets:
                    if isinstance(target, ast.Name):
                        # Distinguish rebinding from an identity alias: an old
                        # expectation must not masquerade as the current input.
                        identity = (target.id, f"@{statement.lineno}:{statement.col_offset}")
                        env[target.id] = replace(value, identity=value.identity or identity)
                    elif isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name):
                        base = env.get(target.value.id, _Value())
                        if base.fields:
                            fields = {**base.fields, target.attr: value}
                            for name, bound in list(env.items()):
                                if bound.identity == base.identity:
                                    env[name] = replace(bound, fields=fields)
                                elif base.identity and bound.identity == base.identity + (target.attr,):
                                    env[name] = replace(bound, identity=None)
            elif isinstance(statement, ast.Assert):
                if read(statement.test).literal is not _UNKNOWN:
                    result.findings.append(_finding(member, "oracle_resolved_constant",
                        "The assertion resolves entirely from literals or known input values, without an observed program result. "
                        "Assert the issue-relevant operation's behavior instead."))
                pairs = []
                negated_memberships = {id(node.operand) for node in ast.walk(statement.test)
                                       if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not)
                                       and isinstance(node.operand, ast.Compare)}
                for node in ast.walk(statement.test):
                    if not isinstance(node, ast.Compare):
                        continue
                    operands = [node.left, *node.comparators]
                    for index, op in enumerate(node.ops):
                        left, right = read(operands[index]), read(operands[index + 1])
                        pairs.append((left, right))
                        if (isinstance(op, ast.NotIn) or isinstance(op, ast.In) and id(node) in negated_memberships) and right.outputs:
                            if not right.outputs <= preconditions:
                                result.findings.append(_finding(member, "diagnostic_output_precondition_missing",
                                    "A negative check on subprocess output lacks a preceding assertion that the same process returned 0 or 1. "
                                    "Assert the intended exit status separately before inspecting its diagnostic output; retain it in both members."))
                result.oracles.append(pairs)
                # Only a separate unconditional equality assertion establishes
                # the precondition. An assert inside OR/conditional is unsafe.
                test = statement.test
                if isinstance(test, ast.Compare) and len(test.ops) == 1 and isinstance(test.ops[0], ast.Eq):
                    left, right = read(test.left), read(test.comparators[0])
                    for process, expected in ((left, right), (right, left)):
                        if process.returncode_of is not None and type(expected.literal) is int and expected.literal in {0, 1}:
                            preconditions.add(process.returncode_of)
            elif isinstance(statement, ast.If):
                condition = read(statement.test)
                if condition.literal is not _UNKNOWN:
                    statements(statement.body if condition.literal else statement.orelse, depth + 1)
                else:
                    # Never use an assignment or precondition from a branch
                    # whose execution is unknown. Invalidate its written names.
                    for child in ast.walk(statement):
                        if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
                            env[child.id] = _Value()
                    if any(isinstance(child, (ast.Assert, ast.Return, ast.Raise)) for child in ast.walk(statement)):
                        result.findings.append(_finding(member, "oracle_control_flow_unverified",
                            "An assertion is guarded by an unresolved branch. Make the oracle and its execution preconditions unconditional."))
            elif isinstance(statement, (ast.For, ast.While, ast.Try, ast.With, ast.AsyncWith)):
                if isinstance(statement, (ast.With, ast.AsyncWith)):
                    for item in statement.items:
                        context = item.context_expr
                        if isinstance(context, ast.Call) and _qualname(context.func, imports) in {"pytest.raises", "pytest.warns"}:
                            result.exceptions.append([read(arg) for arg in context.args] +
                                                     [read(kw.value) for kw in context.keywords])
                if any(isinstance(child, (ast.Assert, ast.Return, ast.Raise)) for child in ast.walk(statement)):
                    result.findings.append(_finding(member, "oracle_control_flow_unverified",
                        "An assertion is inside an unsupported loop/exception/context block. Keep the oracle unconditional or use a simple pytest.raises/warns context."))
                for child in ast.walk(statement):
                    if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
                        env[child.id] = _Value()
            elif isinstance(statement, ast.AugAssign) and isinstance(statement.target, ast.Name):
                env[statement.target.id] = _Value()
            elif isinstance(statement, (ast.Return, ast.Raise)):
                if not result.oracles:
                    result.findings.append(_finding(member, "oracle_early_exit_unverified",
                        "The test exits before reaching an assertion. Keep the issue-specific oracle reachable."))
                break
    statements(tests[0].body)
    return result


def audit_oracle_semantics(candidate: dict[str, Any]) -> dict[str, Any]:
    """Screen supported data flow; unknown constructs require external review."""
    if not isinstance(candidate, dict):
        raise ValueError("candidate must be an object")
    analyses = {}
    findings: list[dict[str, str]] = []
    for member in ("target_test", "control_test"):
        if member not in candidate:
            continue
        source = candidate[member]
        if not isinstance(source, str) or not 0 < len(source) <= 20_000:
            raise ValueError("semantic check source is missing or oversized")
        try:
            analyses[member] = _analyze(source, member)
            findings.extend(analyses[member].findings)
        except (SyntaxError, RecursionError, ValueError):
            findings.append(_finding(member, "oracle_analysis_unavailable",
                                      "Bounded oracle analysis could not parse or analyze this candidate; simplify its structure."))
    if not analyses:
        return {"findings": findings, "semantic_validity": "not_established"}
    if "target_test" in analyses and "control_test" in analyses:
        target, control = analyses["target_test"], analyses["control_test"]
        if len(target.oracles) != len(control.oracles):
            findings.append(_finding("pair", "oracle_reachability_differs",
                                      "The statically resolved trigger causes a different number of assertions to be reached."))
        for target_oracle, control_oracle in zip(target.oracles, control.oracles):
            for target_pair, control_pair in zip(target_oracle, control_oracle):
                for index in (0, 1):
                    expected_t, actual_t = target_pair[index], target_pair[1 - index]
                    expected_c, actual_c = control_pair[index], control_pair[1 - index]
                    if expected_t.literal is _UNKNOWN or expected_c.literal is _UNKNOWN:
                        continue
                    if actual_t.literal is not _UNKNOWN or actual_c.literal is not _UNKNOWN:
                        continue
                    differs = (type(expected_t.literal) is not type(expected_c.literal)
                               or expected_t.literal != expected_c.literal)
                    # A direct input-relative oracle may legitimately vary
                    # with its input. Computed/conditional expectations do not
                    # inherit this exemption merely by mentioning an input.
                    input_relative = all(expected.identity and any(
                        expected.identity[:len(identity)] == identity for identity in actual.inputs)
                        for expected, actual in ((expected_t, actual_t), (expected_c, actual_c)))
                    if differs and not input_relative:
                        findings.append(_finding("pair", "oracle_resolved_expectation_changed",
                            "The same assertion resolves to different expected values through aliases or pure/conditional expressions. "
                            "Preserve the intended expectation instead of weakening it for the control."))
                    if differs and input_relative and type(expected_c.literal) in {str, bytes} \
                            and expected_c.literal and expected_c.identity and len(expected_c.identity) > 1:
                        target_literals = dict(actual_t.input_literals)
                        for identity, literal in actual_c.input_literals:
                            if identity == expected_c.identity or identity[:-1] != expected_c.identity[:-1]:
                                continue
                            if type(literal) is not type(expected_c.literal) or literal != target_literals.get(identity):
                                continue
                            if expected_c.literal in literal and type(expected_t.literal) is type(literal) \
                                    and expected_t.literal not in literal:
                                findings.append(_finding("pair", "control_expectation_input_collision",
                                    "The control's expected text also occurs in another unchanged field supplied to the same operation. "
                                    "Choose a non-coincidental control so an unrelated output field cannot satisfy the assertion."))
        for target_context, control_context in zip(target.exceptions, control.exceptions):
            for expected_t, expected_c in zip(target_context, control_context):
                changed_literal = (expected_t.literal is not _UNKNOWN and expected_c.literal is not _UNKNOWN
                                   and (type(expected_t.literal) is not type(expected_c.literal)
                                        or expected_t.literal != expected_c.literal))
                if changed_literal or (expected_t.symbol is not None and expected_c.symbol is not None
                                       and expected_t.symbol != expected_c.symbol):
                    findings.append(_finding("pair", "oracle_resolved_exception_changed",
                        "The same raises/warns oracle resolves to a different exception, warning, or match expectation. Preserve the intended oracle."))
    # Stable bounded findings; never serialize literal source or inferred secrets.
    unique = {(item["member"], item["code"]): item for item in findings}
    return {"findings": list(unique.values()), "semantic_validity": "not_established"}
