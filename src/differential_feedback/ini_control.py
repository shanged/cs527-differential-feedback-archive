"""V28: explicit pytest INI data, bound to a file and direct pytest consumer.

Never infer that a parseable string is configuration merely from its contents.
The caller must select pytest_ini; Python body replacement stays unsupported.
"""
from __future__ import annotations

import ast
import configparser
from copy import deepcopy
import re

from .binding_control import construct_binding_pair, _splice
from .candidate import parse_candidate_object
from .control_contrast import _parse

# A bounded initial surface. These settings affect observed output, not test
# discovery, import paths, plugin loading, or subprocess execution.
OPTIONS = frozenset({'log_cli_format', 'log_format', 'log_cli_date_format',
    'log_date_format', 'junit_family', 'junit_suite_name', 'junit_logging',
    'console_output_style'})


def ini_values(text: str) -> dict[str, str]:
    if not isinstance(text, str) or not 0 < len(text) <= 512 or '\x00' in text:
        raise ValueError('INI bounds')
    # Reject ambiguous continuations, valueless options and alternate sections.
    # Percent-style logging fields are data: interpolation must be disabled.
    for line in text.splitlines():
        if line.strip() and not line.startswith(('#', ';')) and line != '[pytest]':
            if re.fullmatch(r'[a-z][a-z0-9_]*\s*=[^\r\n]*', line) is None:
                raise ValueError('INI must use flat key=value entries')
    parser = configparser.ConfigParser(interpolation=None, strict=True, delimiters=('=',))
    try:
        parser.read_string(text)
    except configparser.Error as exc:
        raise ValueError('invalid pytest INI') from exc
    if parser.defaults() or parser.sections() != ['pytest']:
        raise ValueError('INI requires exactly one pytest section')
    values = dict(parser.items('pytest', raw=True))
    if len(values) > 32:
        raise ValueError('too many INI options')
    return values


def _name(node, name):
    return isinstance(node, ast.Name) and node.id == name


def _one_assignment(tree, name):
    stores = [n for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == name
              and isinstance(n.ctx, (ast.Store, ast.Del))]
    assignments = [n for n in ast.walk(tree) if isinstance(n, ast.Assign)
        and len(n.targets) == 1 and _name(n.targets[0], name)]
    if len(stores) != 1 or len(assignments) != 1:
        raise ValueError('INI names must be uniquely assigned')
    return assignments[0]


def ini_binding(source: str, selector: str):
    """Recognize one top-level test-local literal, write, and explicit -c use.

    Unsupported aliases, nested scopes, mutations and alternate consumers fail
    closed. This is a syntax/data-flow boundary, not semantic control proof.
    """
    if not isinstance(selector, str) or not selector.isidentifier() or len(selector) > 80:
        raise ValueError('INI binding must be an unqualified local name')
    tree = _parse(source)
    assigned = _one_assignment(tree, selector)
    if not isinstance(assigned.value, ast.Constant) or not isinstance(assigned.value.value, str) \
            or assigned.value.lineno != assigned.value.end_lineno:
        raise ValueError('INI requires a literal on one physical line')
    funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith('test_')
             and assigned in n.body]
    if len(funcs) != 1:
        raise ValueError('INI binding must be directly inside the test')
    body = funcs[0].body
    loads = [n for n in ast.walk(tree) if _name(n, selector) and isinstance(n.ctx, ast.Load)]
    writes = [n for n in body if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
        and isinstance(n.value.func, ast.Attribute) and n.value.func.attr == 'write_text'
        and isinstance(n.value.func.value, ast.Name) and len(n.value.args) == 1
        and _name(n.value.args[0], selector) and all(k.arg == 'encoding'
            and isinstance(k.value, ast.Constant) and k.value.value in {'utf-8', 'utf8'} for k in n.value.keywords)]
    if len(loads) != 1 or len(writes) != 1 or body.index(assigned) >= body.index(writes[0]):
        raise ValueError('INI requires one direct file write and no other uses')
    write = writes[0]; path_name = write.value.func.value.id
    path_assignment = _one_assignment(tree, path_name)
    path_value = path_assignment.value
    if path_assignment not in body or body.index(path_assignment) >= body.index(write) \
            or not isinstance(path_value, ast.BinOp) or not isinstance(path_value.op, ast.Div) \
            or not _name(path_value.left, 'tmp_path') or not isinstance(path_value.right, ast.Constant) \
            or path_value.right.value != 'pytest.ini' \
            or 'tmp_path' not in {a.arg for a in funcs[0].args.args}:
        raise ValueError('INI file must be tmp_path / pytest.ini')
    path_loads = [n for n in ast.walk(tree) if _name(n, path_name) and isinstance(n.ctx, ast.Load)]
    if len(path_loads) != 2:
        raise ValueError('INI path has aliases or additional consumers')
    consumers = []
    for statement in body[body.index(write)+1:]:
        call = statement.value if isinstance(statement, (ast.Assign, ast.Expr)) else None
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Attribute) \
                or not _name(call.func.value, 'subprocess') or call.func.attr not in {'run', 'Popen'} \
                or not call.args or not isinstance(call.args[0], (ast.List, ast.Tuple)):
            continue
        argv = call.args[0].elts
        if len(argv) < 5 or not isinstance(argv[0], ast.Attribute) \
                or not _name(argv[0].value, 'sys') or argv[0].attr != 'executable' \
                or not all(isinstance(x, ast.Constant) for x in argv[1:3]) \
                or [x.value for x in argv[1:3]] != ['-m', 'pytest']:
            continue
        for i in range(3, len(argv)-1):
            option, value = argv[i:i+2]
            if isinstance(option, ast.Constant) and option.value == '-c' \
                    and not any(isinstance(x, ast.Constant) and x.value == '--' for x in argv[:i]) \
                    and isinstance(value, ast.Call) and _name(value.func, 'str') \
                    and len(value.args) == 1 and _name(value.args[0], path_name) and not value.keywords:
                consumers.append(statement)
    if len(consumers) != 1:
        raise ValueError('INI requires one explicit pytest -c consumer')
    # Reject rebinding/shadowing the fixture or the trusted spelling of helpers.
    for name in ('tmp_path', 'str', 'subprocess', 'sys'):
        if any(_name(n, name) and isinstance(n.ctx, (ast.Store, ast.Del)) for n in ast.walk(tree)):
            raise ValueError('INI helpers may not be shadowed')
        if any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name == name
                or isinstance(n, ast.arg) and n.arg == name and name != 'tmp_path'
                or isinstance(n, ast.alias) and (n.asname or n.name.split('.')[0]) == name
                    and (name not in {'sys', 'subprocess'} or n.name != name or n.asname is not None)
                for n in ast.walk(tree)):
            raise ValueError('INI helpers may not be rebound')
    for name in ('sys', 'subprocess'):
        if sum(isinstance(n, ast.Import) and any(a.name == name and a.asname is None for a in n.names)
               for n in tree.body) != 1:
            raise ValueError('INI requires direct stdlib imports')
    if any(isinstance(n, ast.Attribute) and isinstance(n.ctx, (ast.Store, ast.Del))
           and isinstance(n.value, ast.Name) and n.value.id in {'sys', 'subprocess'} for n in ast.walk(tree)):
        raise ValueError('INI helpers may not be mutated')
    return assigned.value


def construct_ini_pair(proposal):
    edit = proposal.get('control_edit') if isinstance(proposal, dict) else None
    if not isinstance(edit, dict) or edit.get('literal_type') != 'pytest_ini':
        return construct_binding_pair(proposal)
    if set(proposal) != {'target_test', 'control_edit', 'intended_delta', 'expected_buggy_behavior'} \
            or set(edit) != {'binding', 'literal_type', 'value'}:
        raise ValueError('INI candidate has unexpected fields')
    pair = {k: proposal[k] for k in ('target_test', 'intended_delta', 'expected_buggy_behavior')}
    pair['control_test'] = pair['target_test']; parse_candidate_object(pair)
    try:
        if len(pair['target_test']) > 20000:
            raise ValueError('source bounds')
        node = ini_binding(pair['target_test'], edit['binding'])
        before, after = ini_values(node.value), ini_values(edit['value'])
        changed = [key for key in before.keys() | after.keys() if before.get(key) != after.get(key)]
        if len(changed) != 1 or changed[0] not in OPTIONS:
            raise ValueError('exactly one supported INI option may change')
        pair['control_test'] = _splice(pair['target_test'], node, edit['value'])
        if len(pair['control_test']) > 20000:
            raise ValueError('result bounds')
        ini_binding(pair['control_test'], edit['binding'])
    except (SyntaxError, ValueError, TypeError, RecursionError, MemoryError):
        pair['control_test'] = pair['target_test']
        return pair, ('control_ini_unsupported',)
    return pair, ()


def normalized_ini_pair(candidate, proposal):
    """Normalize only the admitted, source-bound INI payload for code comparison."""
    expected, codes = construct_ini_pair(proposal)
    if codes or expected != candidate:
        raise ValueError('INI candidate differs from its typed construction')
    normalized = deepcopy(candidate)
    for field in ('target_test', 'control_test'):
        source = candidate[field]
        node = ini_binding(source, proposal['control_edit']['binding'])
        normalized[field] = _splice(source, node, '__source_bound_pytest_ini_' + field + '__')
    return normalized


def ini_revision_context(context, events, *, calls_remaining, generations_remaining):
    from .binding_control import binding_revision_context
    result = binding_revision_context(context, events, calls_remaining=calls_remaining,
        generations_remaining=generations_remaining)
    if result is None or 'binding_control_repair' not in result.get('feedback', {}):
        return result
    source = result['previous_candidate']['target_test']
    available = []
    try:
        tree = _parse(source)
        for function in tree.body:
            if not isinstance(function, ast.FunctionDef) or not function.name.startswith('test_'):
                continue
            for statement in function.body[:128]:
                if not isinstance(statement, ast.Assign) or len(statement.targets) != 1 \
                        or not isinstance(statement.targets[0], ast.Name):
                    continue
                name = statement.targets[0].id
                try:
                    node = ini_binding(source, name)
                    ini_values(node.value)
                except (ValueError, TypeError):
                    continue
                available.append({'binding':name, 'literal_type':'pytest_ini'})
                if len(available) == 16:
                    break
    except (SyntaxError, ValueError, TypeError, RecursionError, MemoryError):
        available = []
    result['feedback']['binding_control_repair'].update(
        available_ini_bindings=available, supported_ini_options=sorted(OPTIONS),
        ini_contract='For an admitted pytest.ini input use literal_type pytest_ini and the full control configuration string. '
            'Change one supported option only. Keep the file write, explicit pytest -c consumer and common oracle unchanged. '
            'This is source-bound configuration syntax, not a control-validity judgment.')
    return result
