"""Bounded structural contrast checks; never execute candidate code.

V7 supports one literal trigger binding/input change, preserving all other AST
structure. This is a conservative supported subset, not semantic control proof.
"""

from __future__ import annotations

import ast
from copy import deepcopy
import re


class _UnsupportedContrast(ValueError):
    pass


def _parse(source: str) -> ast.Module:
    tree = ast.parse(source)
    if sum(1 for _ in ast.walk(tree)) > 4000:
        raise _UnsupportedContrast("control_contrast_too_complex")
    return tree


def _embedded(value):
    if isinstance(value, bytes):
        try:
            value = value.decode("utf-8")
        except UnicodeError:
            return None
    if not isinstance(value, str):
        return None
    try:
        tree = _parse(value)
    except SyntaxError:
        return None
    # Treat recognizable complete Python programs as code, rather than allowing
    # an arbitrary changed multiline test program as one opaque string delta.
    return tree if any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
        ast.ClassDef, ast.Import, ast.ImportFrom, ast.Assign, ast.Assert, ast.Call)) for node in ast.walk(tree)) else None


def _literal(node):
    if isinstance(node, ast.Constant):
        return True, node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)) \
            and isinstance(node.operand, ast.Constant) and type(node.operand.value) in {int, float, complex}:
        return True, ast.literal_eval(node)
    return False, None


def audit_control_contrast(target: str, control: str, *, allow_literal_list_edit: bool = False,
                           allow_pytest_option_group: bool = False,
                           allow_pytest_config_value: bool = False,
                           allow_bound_pytest_argv: bool = False) -> tuple[str, ...]:
    """Require one atomic literal delta, including within embedded Python.

    Comments/formatting are ignored by Python's AST. Operation, import, fixture,
    control-flow, variable-binding and oracle structure must otherwise agree.
    Existing oracle checks still decide whether a literal delta weakens an oracle.
    """
    if any(not isinstance(source, str) or not 0 < len(source) <= 20_000 for source in (target, control)):
        return ("control_contrast_unavailable",)
    changes = 0
    def compare(left, right, depth=0, embedded_depth=0):
        nonlocal changes
        if depth > 80 or embedded_depth > 4:
            raise _UnsupportedContrast("control_contrast_too_complex")
        if isinstance(left, ast.AST) and isinstance(right, ast.AST):
            l_known, l_value = _literal(left)
            r_known, r_value = _literal(right)
            if l_known and r_known:
                if type(l_value) is type(r_value) and l_value == r_value:
                    return
                l_code, r_code = _embedded(l_value), _embedded(r_value)
                if l_code is not None or r_code is not None:
                    if l_code is None or r_code is None:
                        raise _UnsupportedContrast("control_embedded_program_changed")
                    compare(l_code, r_code, depth + 1, embedded_depth + 1)
                else:
                    changes += 1
                return
            if type(left) is not type(right):
                raise _UnsupportedContrast("control_shared_structure_changed")
            if isinstance(left, ast.Call) and ast.dump(left.func) != ast.dump(right.func):
                raise _UnsupportedContrast("control_operation_changed")
            if (allow_pytest_option_group or allow_pytest_config_value) and isinstance(left, ast.Call) \
                    and isinstance(left.func, ast.Attribute) and isinstance(left.func.value, ast.Name) \
                    and left.func.value.id == "subprocess" and left.func.attr in {"run", "Popen", "check_call", "check_output"} \
                    and left.args and right.args and isinstance(left.args[0], (ast.List, ast.Tuple)) \
                    and type(left.args[0]) is type(right.args[0]):
                l_args, r_args = left.args[0], right.args[0]
                def pytest_prefix(items):
                    return (len(items) >= 3 and isinstance(items[0], ast.Attribute)
                            and isinstance(items[0].value, ast.Name) and items[0].value.id == "sys"
                            and items[0].attr == "executable"
                            and all(isinstance(x, ast.Constant) for x in items[1:3])
                            and [x.value for x in items[1:3]] == ["-m", "pytest"])
                if allow_pytest_config_value and pytest_prefix(l_args.elts) and pytest_prefix(r_args.elts) \
                        and len(l_args.elts) == len(r_args.elts):
                    for index, (l_item, r_item) in enumerate(zip(l_args.elts, r_args.elts)):
                        if index < 4 or not isinstance(l_item, ast.Constant) or not isinstance(r_item, ast.Constant) \
                                or not isinstance(l_item.value, str) or not isinstance(r_item.value, str) \
                                or l_item.value == r_item.value:
                            continue
                        previous_left, previous_right = l_args.elts[index - 1], r_args.elts[index - 1]
                        if not isinstance(previous_left, ast.Constant) or not isinstance(previous_right, ast.Constant) \
                                or previous_left.value != previous_right.value \
                                or previous_left.value not in {"-o", "--override-ini"}:
                            continue
                        pattern = r"([A-Za-z_][A-Za-z0-9_]*)=([^\r\n\x00]+)"
                        l_match, r_match = re.fullmatch(pattern, l_item.value), re.fullmatch(pattern, r_item.value)
                        if l_match is None or r_match is None or l_match[1] != r_match[1] \
                                or any(isinstance(x, ast.Constant) and x.value == "--" for x in l_args.elts[:index]) \
                                or any(isinstance(x, ast.Constant) and x.value == "--" for x in r_args.elts[:index]):
                            continue
                        # CLI KEY=VALUE data is not a Python assignment. Only
                        # this recognized option value is normalized; compare
                        # the entire remaining call/program normally.
                        l_copy, r_copy = deepcopy(left), deepcopy(right)
                        l_copy.args[0].elts[index].value = "__pytest_config_input__"
                        r_copy.args[0].elts[index].value = "__pytest_config_input__"
                        changes += 1
                        compare(l_copy, r_copy, depth + 1, embedded_depth)
                        return
                if allow_pytest_option_group and pytest_prefix(l_args.elts) and pytest_prefix(r_args.elts) \
                        and abs(len(l_args.elts) - len(r_args.elts)) == 2:
                    longer, shorter = (l_args.elts, r_args.elts) if len(l_args.elts) > len(r_args.elts) else (r_args.elts, l_args.elts)
                    position = 0
                    while position < len(shorter) and ast.dump(longer[position]) == ast.dump(shorter[position]):
                        position += 1
                    group = longer[position:position + 2]
                    if len(group) == 2 and all(isinstance(x, ast.Constant) and isinstance(x.value, str) for x in group) \
                            and group[0].value in {"-o", "--override-ini"} \
                            and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=[^\r\n\x00]+", group[1].value) \
                            and not any(isinstance(x, ast.Constant) and x.value == "--" for x in longer[:position]) \
                            and all(ast.dump(a) == ast.dump(b) for a, b in zip(longer[position + 2:], shorter[position:])):
                        changes += 1
                        # Compare every other argument/keyword unchanged. The
                        # two tokens count as one configuration input only.
                        for field, value in ast.iter_fields(left):
                            other = getattr(right, field)
                            if field == "args":
                                compare(value[1:], other[1:], depth + 1, embedded_depth)
                            else:
                                compare(value, other, depth + 1, embedded_depth)
                        return
            if allow_literal_list_edit and isinstance(left, (ast.List, ast.Tuple)) \
                    and abs(len(left.elts) - len(right.elts)) == 1:
                longer, shorter = (left.elts, right.elts) if len(left.elts) > len(right.elts) else (right.elts, left.elts)
                position = 0
                while position < len(shorter) and ast.dump(longer[position]) == ast.dump(shorter[position]):
                    position += 1
                known, value = _literal(longer[position])
                if known and _embedded(value) is None and all(ast.dump(a) == ast.dump(b)
                        for a, b in zip(longer[position + 1:], shorter[position:])):
                    changes += 1
                    return
            for field, value in ast.iter_fields(left):
                compare(value, getattr(right, field), depth + 1, embedded_depth)
        elif isinstance(left, list) and isinstance(right, list):
            if len(left) != len(right):
                raise _UnsupportedContrast("control_shared_structure_changed")
            for l_item, r_item in zip(left, right):
                compare(l_item, r_item, depth + 1, embedded_depth)
        elif type(left) is not type(right) or left != right:
            raise _UnsupportedContrast("control_shared_structure_changed")
    try:
        left, right = _parse(target), _parse(control)
        if allow_bound_pytest_argv:
            from .argv_bindings import normalize_bound_argv
            left, right = normalize_bound_argv(left, right)
        compare(left, right)
    except _UnsupportedContrast as exc:
        return (str(exc),)
    except (SyntaxError, RecursionError, ValueError, TypeError, MemoryError):
        return ("control_contrast_unavailable",)
    return (() if changes == 1 else
            ("control_trigger_delta_missing",) if changes == 0 else ("control_multiple_trigger_changes",))
