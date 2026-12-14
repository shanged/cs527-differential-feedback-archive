"""Bounded binding-use evidence; unknown flow is never treated as no use.

A direct read is not proof of a good intervention. No-read is a supported-source
risk finding, not a general Python equivalence theorem. Candidate code is parsed,
never executed. Earlier protocol decisions remain unchanged.
"""
import ast
from copy import deepcopy
from hashlib import sha256
import re

from .binding_control import _bindings
from .control_contrast import _parse, _embedded
from .intervention_effects import traced_revision_context


_NAMESPACE_CALLS = {'eval', 'exec', 'compile', 'globals', 'locals', 'vars', 'getattr', 'setattr', '__import__'}
_NAMESPACE_ATTRS = {'f_locals', 'f_globals', '_getframe', 'currentframe', '__dict__', 'getsource', 'getsourcelines'}
_MAGIC_NAMES = {'pytestmark', 'pytest_plugins', 'collect_ignore', 'collect_ignore_glob'}
_KNOWN_IMPORTS = {'pytest', '_pytest', 'os', 'sys', 'subprocess', 'pathlib', 'xml', 're', 'json',
    'tempfile', 'logging', 'types', 'io', 'math', 'datetime', 'time', 'inspect', 'linecache'}


def _dynamic(tree):
    return any(isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in _NAMESPACE_CALLS
        or isinstance(n, ast.Attribute) and n.attr in _NAMESPACE_ATTRS for n in ast.walk(tree))


def _unknown_strings(tree, name):
    for n in ast.walk(tree):
        if not isinstance(n, ast.Constant) or not isinstance(n.value, (str, bytes)):
            continue
        value = n.value.decode('utf-8', errors='replace') if isinstance(n.value, bytes) else n.value
        # Complete literal programs inhabit a different namespace. Their actual
        # transport/consumption is examined separately, not confused with a
        # same-spelled driver binding (e.g. fixture keyword scope).
        embedded = _embedded(n.value)
        complete_program = embedded is not None and any(isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef,
            ast.ClassDef, ast.Import, ast.ImportFrom, ast.Assign, ast.Assert)) for s in embedded.body)
        if not complete_program and re.search(r'(?<!\w)' + re.escape(name) + r'(?!\w)', value):
            return True
    return False


def _literal_consumption(parent, name):
    tree = _parse(parent)
    if _dynamic(tree):
        return 'unknown_namespace'
    parents = {id(child): node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Name) or not isinstance(node.ctx, ast.Load) or node.id != name:
            continue
        consumer = parents.get(id(node))
        # Only a direct file-write argument is recognized as pure transport.
        # Comparisons, formatting, aliases, arbitrary calls, annotations and
        # keyword consumers could observe the source text and stay unknown.
        if not (isinstance(consumer, ast.Call) and isinstance(consumer.func, ast.Attribute)
                and consumer.func.attr in {'write_text', 'write_bytes'}
                and len(consumer.args) == 1 and consumer.args[0] is node
                and all(k.arg in {'encoding', 'errors', 'newline'} for k in consumer.keywords)):
            return 'unknown_source_consumer'
    if _unknown_strings(tree, name):
        return 'unknown_string_reference'
    return 'file_transport_or_unconsumed'


def binding_use_evidence(source, selector):
    result = {'status': 'unknown', 'binding': selector, 'scope': 'bounded syntactic use, not semantic control validity'}
    if not isinstance(source, str) or len(source) > 20000 or not isinstance(selector, str) or len(selector) > 400:
        return result
    try:
        result['target_sha256'] = sha256(source.encode()).hexdigest()
        matches = [b for b in _bindings(source) if b[0] == selector
            or '/' not in selector and b[0].split('/')[-1] == selector]
        if len(matches) != 1:
            result['reason'] = 'selector_not_unique'
            return result
        binding, inner, literal, _, containers = matches[0]
        name = binding.split('/')[-1]; tree = _parse(inner)
        result.update(binding=binding, selected_source_sha256=sha256(inner.encode()).hexdigest())
        reads = [n for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id == name]
        result['direct_reads'] = len(reads)
        if reads:
            result.update(status='read', reason='direct_read_present')
            return result
        if name.startswith('__') or name.startswith('pytest_') or name in _MAGIC_NAMES:
            result['reason'] = 'framework_or_special_binding'
            return result
        if any(isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Load) and n.attr == name for n in ast.walk(tree)):
            result['reason'] = 'attribute_reference'
            return result
        parents = {id(child): n for n in ast.walk(tree) for child in ast.iter_child_nodes(n)}
        assignment = next((n for n in ast.walk(tree) if isinstance(n, ast.Assign)
            and n.value.lineno == literal.lineno and n.value.col_offset == literal.col_offset), None)
        ancestor = assignment
        while ancestor is not None:
            if isinstance(ancestor, ast.ClassDef):
                result['reason'] = 'class_namespace'
                return result
            ancestor = parents.get(id(ancestor))
        if _dynamic(tree) or _unknown_strings(tree, name):
            result['reason'] = 'dynamic_or_string_reference'
            return result
        for n in ast.walk(tree):
            imported = ([a.name.split('.')[0] for a in n.names] if isinstance(n, ast.Import)
                else [n.module.split('.')[0]] if isinstance(n, ast.ImportFrom) and n.module else [])
            if any(module not in _KNOWN_IMPORTS for module in imported):
                result['reason'] = 'unknown_import_namespace'
                return result
        for source_name, (parent, _, _) in zip(binding.split('/')[:-1], containers):
            consumption = _literal_consumption(parent, source_name)
            if consumption.startswith('unknown'):
                result['reason'] = consumption
                return result
        result.update(status='unread', reason='no_supported_read_path')
    except (SyntaxError, ValueError, TypeError, UnicodeError, RecursionError, MemoryError):
        result['reason'] = 'source_bounds_or_parse'
    return result


def binding_use_codes(candidate, proposal):
    edit = proposal.get('control_edit', {}) if isinstance(proposal, dict) else {}
    if edit.get('literal_type') == 'pytest_ini':
        return ()  # INI already requires an explicit assignment/write/CLI path.
    evidence = binding_use_evidence(candidate['target_test'], edit.get('binding'))
    return ('control_binding_no_supported_use',) if evidence['status'] == 'unread' else ()


def use_revision_context(context, events, *, calls_remaining, generations_remaining, problem_statement):
    result = traced_revision_context(context, events, calls_remaining=calls_remaining,
        generations_remaining=generations_remaining, problem_statement=problem_statement)
    if not isinstance(result, dict) or 'control_test' not in result.get('previous_candidate', {}):
        return result
    result = deepcopy(result)
    feedback = result['feedback']; source = result['previous_candidate']['target_test']
    repair = feedback.get('binding_control_repair', {})
    selectors = [b['binding'] for b in repair.get('available_bindings', [])]
    old = repair.get('previous_control_edit', {}).get('binding')
    if isinstance(old, str) and old not in selectors:
        selectors.insert(0, old)
    feedback['binding_use'] = [binding_use_evidence(source, selector) for selector in selectors[:16]]
    feedback['binding_use_guidance'] = (
        'An unread binding does not have a supported path to the operation. Change the input actually consumed by '
        'the command or child program, not an unused duplicate in another namespace. Retain working setup and the '
        'public invariant. read means syntax only, not a valid non-triggering control; unknown includes source-text '
        'inspection and dynamic/string evaluation and is not rejected as unused. Do not weaken the oracle to force a pass.')
    return result
