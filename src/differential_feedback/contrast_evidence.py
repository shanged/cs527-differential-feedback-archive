"""Bounded syntactic pair differences, not a semantic control-validity gate."""
from __future__ import annotations

import ast
from hashlib import sha256
import json


def code_fingerprint(candidate: dict, *, structural: bool = False) -> str:
    bodies = {}
    for key in ('target_test', 'control_test'):
        if key not in candidate:
            continue
        source = candidate[key]
        if structural:
            try:
                tree = ast.parse(source)
                if sum(1 for _ in ast.walk(tree)) <= 4000:
                    source = ast.dump(tree, include_attributes=False)
            except (SyntaxError, ValueError, RecursionError, MemoryError):
                pass
        bodies[key] = source
    return sha256(json.dumps(bodies, ensure_ascii=True, sort_keys=True,
                             separators=(',', ':')).encode('ascii')).hexdigest()


def describe_contrast(candidate: dict) -> dict:
    sources = [candidate.get(key) for key in ('target_test', 'control_test')]
    unknown = {'status': 'unsupported', 'edits': [],
               'interpretation': 'No supported syntactic contrast found; control viability remains unknown.'}
    if any(not isinstance(source, str) or not 0 < len(source) <= 20000 for source in sources):
        return unknown
    try:
        trees = [ast.parse(source) for source in sources]
        if any(sum(1 for _ in ast.walk(tree)) > 4000 for tree in trees):
            return unknown
        output_bindings = set()
        for tree in trees:
            for call in ast.walk(tree):
                if (not isinstance(call, ast.Call) or not isinstance(call.func, ast.Attribute)
                        or not isinstance(call.func.value, ast.Name) or call.func.value.id != 'subprocess'
                        or call.func.attr not in {'run', 'Popen', 'check_call', 'check_output'}
                        or not call.args or not isinstance(call.args[0], (ast.List, ast.Tuple))):
                    continue
                for node in ast.walk(call.args[0]):
                    if (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add)
                            and isinstance(node.left, ast.Constant) and node.left.value == '--junitxml='):
                        output_bindings.update(child.id for child in ast.walk(node.right) if isinstance(child, ast.Name))
        edits = []; truncated = False

        def record(left, right, ancestors, kind):
            nonlocal truncated
            if len(edits) >= 4:
                truncated = True
                return
            binding = next((node.targets[0].id for node in reversed(ancestors)
                            if isinstance(node, ast.Assign) and len(node.targets) == 1
                            and isinstance(node.targets[0], ast.Name)), None)
            role = 'junit_output_path_reference' if binding in output_bindings else 'unclassified_input_or_structure'
            def excerpt(node):
                if node is None:
                    return ''
                return ast.unparse(node)[:160] if isinstance(node, ast.AST) else repr(node)[:160]
            edits.append({'kind': kind, 'target_line': getattr(left, 'lineno', None),
                'control_line': getattr(right, 'lineno', None), 'binding': (binding or '')[:80],
                'role': role, 'target_excerpt': excerpt(left), 'control_excerpt': excerpt(right)})

        def compare(left, right, ancestors=(), depth=0):
            if depth > 80:
                raise ValueError('contrast depth')
            if type(left) is not type(right):
                record(left, right, ancestors, 'structure_change');return
            if isinstance(left, ast.Constant):
                if type(left.value) is not type(right.value) or left.value != right.value:
                    record(left, right, ancestors, 'literal_change')
            elif isinstance(left, ast.AST):
                for key, value in ast.iter_fields(left):
                    compare(value, getattr(right, key), (*ancestors, left), depth + 1)
            elif isinstance(left, list):
                if len(left) != len(right):
                    # Do not align unequal sequences by index and invent edits.
                    record(None, None, ancestors, 'sequence_length_change');return
                for l_item, r_item in zip(left, right):
                    compare(l_item, r_item, ancestors, depth + 1)
            elif left != right:
                record(left, right, ancestors, 'structure_change')
        compare(*trees)
        result = {'status': 'observed_syntax', 'edits': edits, 'edits_truncated': truncated,
                  'interpretation': 'Syntactic differences only. A small edit does not establish removal of the issue trigger; output paths may themselves be relevant to some issues.'}
        # Escapes/control characters must not make advisory context unbounded.
        if len(json.dumps(result, ensure_ascii=True).encode('ascii')) > 8000:
            return unknown
        return result
    except (SyntaxError, ValueError, TypeError, RecursionError, MemoryError):
        return unknown
