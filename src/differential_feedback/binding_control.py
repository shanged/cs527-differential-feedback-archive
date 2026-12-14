"""Construct a control by changing one named literal input, never executing code.

Nested test programs must be literal named assignments. Source spans are UTF-8
byte offsets; only the selected literal and its containing string literals are
serialized. Shared code and physical line counts remain intact.
"""
from __future__ import annotations

import ast
from hashlib import sha256
import math
import re

from .candidate import parse_candidate_object
from .control_contrast import _parse, _embedded
from .control_repair_memory import control_repair_context


def _bounded_literal(value):
    return (value is None or type(value) is bool
            or type(value) is int and -(2**63) <= value < 2**63
            or type(value) is float and math.isfinite(value)
            or type(value) in {str, bytes} and len(value) <= 512)


def _value(kind, value):
    if not isinstance(value, str) or len(value) > 1024:
        raise ValueError('literal bounds')
    if kind == 'str':
        result = value
    elif kind == 'bytes_hex' and re.fullmatch(r'(?:[0-9a-fA-F]{2})*', value):
        result = bytes.fromhex(value)
    elif kind == 'int' and re.fullmatch(r'-?(?:0|[1-9][0-9]{0,18})', value):
        result = int(value)
    elif kind == 'float' and re.fullmatch(r'-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?', value) and len(value) <= 64:
        result = float(value)
    elif kind == 'bool' and value in {'true', 'false'}:
        result = value == 'true'
    elif kind == 'none' and value == 'null':
        result = None
    else:
        raise ValueError('unsupported literal')
    if not _bounded_literal(result):
        raise ValueError('literal bounds')
    return result


def _bindings(source, prefix=(), containers=(), depth=0):
    if depth > 4:
        raise ValueError('embedded depth')
    result = []
    for node in ast.walk(_parse(source)):
        if not isinstance(node, ast.Assign) or len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name):
            continue
        name = node.targets[0].id; value_node = node.value
        if not isinstance(value_node, (ast.Constant, ast.UnaryOp)):
            continue
        try:
            value = ast.literal_eval(value_node)
        except (ValueError, TypeError):
            continue
        embedded = _embedded(value)
        if embedded is not None:
            inner = value.decode('utf-8') if isinstance(value, bytes) else value
            result += _bindings(inner, (*prefix, name), (*containers, (source, value_node, type(value))), depth+1)
        elif value_node.lineno == value_node.end_lineno and _bounded_literal(value):
            result.append(('/'.join((*prefix, name)), source, value_node, value, containers))
        if len(result) > 128:
            raise ValueError('binding count')
    return result


def _splice(source, node, value):
    # ast columns count UTF-8 bytes, not Unicode characters.
    encoded = source.encode('utf-8')
    starts = [0] + [match.end() for match in re.finditer(rb'\r\n|\r|\n', encoded)]
    begin = starts[node.lineno-1] + node.col_offset
    end = starts[node.end_lineno-1] + node.end_col_offset
    text = repr(value)
    physical_newlines = len(re.findall(rb'\r\n|\r|\n', encoded[begin:end]))
    if physical_newlines:
        text = '(' + text + '\n'*physical_newlines + ')'
    return (encoded[:begin] + text.encode('utf-8') + encoded[end:]).decode('utf-8')


def construct_binding_pair(proposal):
    if not isinstance(proposal, dict) or set(proposal) != {
            'target_test', 'control_edit', 'intended_delta', 'expected_buggy_behavior'}:
        raise ValueError('binding candidate has unexpected fields')
    edit = proposal['control_edit']
    if not isinstance(edit, dict) or set(edit) != {'binding', 'literal_type', 'value'} or any(
            not isinstance(edit[key], str) for key in edit):
        raise ValueError('binding edit must contain three strings')
    pair = {key: proposal[key] for key in ('target_test', 'intended_delta', 'expected_buggy_behavior')}
    pair['control_test'] = pair['target_test']; parse_candidate_object(pair)
    source = pair['target_test']
    def reject(code):
        return pair, ('control_binding_'+code,)
    if len(source) > 20000:
        return reject('target_oversized')
    selector = edit['binding']; parts = selector.split('/')
    if len(selector) > 400 or len(parts) > 5 or any(not p.isidentifier() or len(p)>80 for p in parts):
        return reject('selector_invalid')
    try:
        replacement = _value(edit['literal_type'], edit['value'])
    except ValueError:
        return reject('literal_invalid')
    try:
        bindings = _bindings(source)
        selected = [b for b in bindings if b[0] == selector or len(parts)==1 and b[0].split('/')[-1] == selector]
        if not selected:
            return reject('missing')
        if len(selected) != 1:
            return reject('ambiguous')
        _, inner, node, original, containers = selected[0]
        if type(original) is type(replacement) and original == replacement:
            return reject('no_change')
        control = _splice(inner, node, replacement)
        for parent, container, kind in reversed(containers):
            control = _splice(parent, container, control.encode('utf-8') if kind is bytes else control)
        if len(control)>20000:
            return reject('result_oversized')
        _parse(control)
    except (SyntaxError, UnicodeError, ValueError, TypeError, RecursionError, MemoryError):
        return reject('source_unsupported')
    pair['control_test'] = control
    return pair, ()


def binding_revision_context(context, events, *, calls_remaining, generations_remaining):
    result = control_repair_context(context, events, calls_remaining=calls_remaining,
                                    generations_remaining=generations_remaining)
    if result is None or 'control_test' not in result.get('previous_candidate', {}):
        return result
    last = next((e for e in reversed(events) if e.get('kind')=='generation'), None)
    if last is None:
        return result
    source = result['previous_candidate']['target_test']
    try:
        catalog = [{'binding':b[0], 'target_type':type(b[3]).__name__} for b in _bindings(source)][:16]
    except (SyntaxError, UnicodeError, ValueError, TypeError, RecursionError, MemoryError):
        catalog = []
    proposal = last['analysis'].get('pair_edit_proposal', {})
    edit = proposal.get('control_edit', {}) if isinstance(proposal, dict) else {}
    result['feedback']['binding_control_repair'] = {
        'target_sha256':sha256(source.encode()).hexdigest(),
        'previous_control_edit': {key:edit[key][:1024] for key in ('binding','literal_type','value') if isinstance(edit.get(key),str)},
        'available_bindings':catalog,
        'next_action':'Name one unique literal input binding in the returned target, optionally qualified as source_name/binding. '
            'The runner changes only that value. Keep method bodies, operations and unconditional oracles shared. '
            'If related inputs must vary together, derive them identically from this one trigger. '
            'These bindings are syntax, not proof of a meaningful non-triggering control.'}
    return result
