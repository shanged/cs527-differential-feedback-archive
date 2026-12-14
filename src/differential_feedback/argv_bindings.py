"""Normalize a bounded, single-use local pytest argv binding for AST comparison.

Only comparison trees change. Original code still undergoes oracle validation
and execution. This is syntactic contrast support, not semantic control proof.
"""
from __future__ import annotations

import ast
from copy import deepcopy


def _candidates(tree: ast.Module) -> dict[str, tuple[ast.Assign, ast.Call]]:
    tests = [node for node in tree.body if isinstance(node, ast.FunctionDef)
             and node.name.startswith('test_')]
    if len(tests) != 1:
        return {}
    nodes = list(ast.walk(tree))
    # Do not interpret shadowed module aliases as the supported subprocess API.
    imported = set()
    for node in nodes:
        if isinstance(node, ast.Import):
            for alias in node.names:
                bound = alias.asname or alias.name.split('.')[0]
                if bound in {'subprocess', 'sys'}:
                    if alias.name != bound:
                        return {}
                    imported.add(bound)
        elif isinstance(node, ast.ImportFrom):
            if any((alias.asname or alias.name) in {'subprocess', 'sys', '*'} for alias in node.names):
                return {}
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.name in {'subprocess', 'sys'}:
                return {}
        elif isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            if node.id in {'subprocess', 'sys'}:
                return {}
        elif isinstance(node, ast.arg) and node.arg in {'subprocess', 'sys'}:
            return {}
        elif isinstance(node, ast.Attribute) and isinstance(node.ctx, (ast.Store, ast.Del)):
            root = node.value
            while isinstance(root, ast.Attribute):
                root = root.value
            if isinstance(root, ast.Name) and root.id in {'subprocess', 'sys'}:
                return {}
        elif isinstance(node, ast.Call) and (
                isinstance(node.func, ast.Name) and node.func.id in {'locals', 'globals', 'vars', 'eval', 'exec'}
                or isinstance(node.func, ast.Attribute) and node.func.attr in {'currentframe', '_getframe'}):
            return {}
    if imported != {'subprocess', 'sys'}:
        return {}
    test = tests[0]
    result = {}
    for binding, next_statement in zip(test.body, test.body[1:]):
        if not isinstance(binding, ast.Assign) or len(binding.targets) != 1 \
                or not isinstance(binding.targets[0], ast.Name) \
                or not isinstance(binding.value, (ast.List, ast.Tuple)):
            continue
        name = binding.targets[0].id
        uses = [node for node in ast.walk(test) if isinstance(node, ast.Name) and node.id == name]
        if sum(isinstance(node.ctx, ast.Store) for node in uses) != 1 \
                or sum(isinstance(node.ctx, ast.Load) for node in uses) != 1 \
                or any(isinstance(node.ctx, ast.Del) for node in uses):
            continue
        call = next_statement.value if isinstance(next_statement, (ast.Assign, ast.Expr)) else None
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Attribute) \
                or not isinstance(call.func.value, ast.Name) or call.func.value.id != 'subprocess' \
                or call.func.attr not in {'run', 'Popen', 'check_call', 'check_output'} \
                or not call.args or not isinstance(call.args[0], ast.Name) or call.args[0].id != name:
            continue
        items = binding.value.elts
        if len(items) < 3 or not isinstance(items[0], ast.Attribute) \
                or not isinstance(items[0].value, ast.Name) or items[0].value.id != 'sys' \
                or items[0].attr != 'executable' \
                or not all(isinstance(item, ast.Constant) for item in items[1:3]) \
                or [item.value for item in items[1:3]] != ['-m', 'pytest']:
            continue
        result[name] = (binding, call)
    return result


def normalize_bound_argv(target: ast.Module, control: ast.Module) -> tuple[ast.Module, ast.Module]:
    """Move one shared binding into its sole adjacent call in comparison copies.

    Every original argv item is compared in its new location. Alias use,
    mutation, reassignment, delayed use and different binding names receive no
    exemption and retain the existing conservative contrast behavior.
    """
    left, right = deepcopy(target), deepcopy(control)
    left_candidates, right_candidates = _candidates(left), _candidates(right)
    for name in sorted(left_candidates.keys() & right_candidates.keys()):
        for binding, call in (left_candidates[name], right_candidates[name]):
            call.args[0] = binding.value
            binding.value = ast.Constant(value=None)
    return left, right
