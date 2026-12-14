"""Preserve public reproducer conditions during an uncertain contrast repair.

This bounded syntactic check is deliberately narrow, not an alignment verdict.
Only public Python examples and already observed buggy executions are consulted.
"""
import ast
from hashlib import sha256
import re

from .control_contrast import _parse, _embedded
from .repair_compaction import compact_revision_context


def _methods(source):
    result = {}
    programs = [source]
    count = 0
    for depth in range(5):
        following = []
        for program in programs:
            count += 1
            if count > 32 or len(program) > 20000:
                raise ValueError('reproducer bounds')
            tree = _parse(program)
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    for method in node.body:
                        if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            key = node.name + '.' + method.name
                            result.setdefault(key, []).append((method, ast.get_source_segment(program, method)))
                if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
                    value = node.value.value
                    if isinstance(value, (str, bytes)) and _embedded(value) is not None:
                        if depth == 4:
                            raise ValueError('reproducer depth')
                        following.append(value.decode('utf-8') if isinstance(value, bytes) else value)
        programs = following
    return result


def _raises(method):
    body = method.body
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
            and isinstance(body[0].value.value, str):
        body = body[1:]
    # Allow observation expressions before the unconditional raise. Any branch,
    # return, assignment or exception handler needs a different repair strategy.
    return bool(body) and isinstance(body[-1], ast.Raise) and all(isinstance(n, ast.Expr) for n in body[:-1])


def public_reproducer_anchors(context, problem_statement):
    if not isinstance(context, dict) or not isinstance(problem_statement, str) or len(problem_statement) > 100000:
        return []
    feedback = context.get('feedback', {})
    review = feedback.get('review', {})
    if feedback.get('target', {}).get('outcome') != 'failed' \
            or feedback.get('control', {}).get('outcome') != 'passed' \
            or review.get('verdict') not in {'unclear', 'misaligned'} or review.get('control_verdict') != 'valid':
        return []
    source = context.get('previous_candidate', {}).get('target_test')
    if not isinstance(source, str):
        return []
    try:
        candidate = _methods(source)
        public = {}
        normalized = problem_statement.replace('\r\n', '\n').replace('\r', '\n')
        blocks = re.findall(r'```(?:python|py)?[ \t]*\n(.*?)```', normalized, re.S)
        if len(blocks) > 8:
            return []
        for block in blocks:
            try:
                for key, values in _methods(block).items():
                    public.setdefault(key, []).extend(values)
            except SyntaxError:
                continue
        anchors = []
        for key, values in public.items():
            matches = candidate.get(key, [])
            if len(values) == len(matches) == 1 and _raises(values[0][0]) and _raises(matches[0][0]):
                anchors.append({'method': key, 'public_excerpt': values[0][1][:1200],
                    'target_source_sha256': sha256(source.encode()).hexdigest(),
                    'method_ast_sha256': sha256(ast.dump(matches[0][0], include_attributes=False).encode()).hexdigest()})
        return anchors
    except (SyntaxError, ValueError, TypeError, RecursionError, MemoryError, UnicodeError):
        return []


def grounded_revision_context(context, events, *, calls_remaining, generations_remaining, problem_statement):
    result = compact_revision_context(context, events, calls_remaining=calls_remaining,
        generations_remaining=generations_remaining)
    anchors = public_reproducer_anchors(context, problem_statement)
    if anchors:
        # The compaction/context builders return new objects; keep callers intact.
        from copy import deepcopy
        result = deepcopy(result)
        result['feedback']['public_reproducer_anchors'] = anchors
        result['feedback']['anchor_repair_guidance'] = (
            'These unconditional-raising methods are present in both the public reproducer and the contrasted target. '
            'Preserve their unconditional failure condition. Improve the direct causal observation instead of narrowing '
            'a method to selected attribute names. A small diagnostic marker at method entry can expose whether the '
            'reported operation reaches it. Preserve the common oracle; fresh execution and review remain required.')
    return result


def lost_reproducer_anchors(candidate, context, problem_statement):
    anchors = public_reproducer_anchors(context, problem_statement)
    if not anchors:
        return ()
    try:
        methods = _methods(candidate['target_test'])
        if all(len(methods.get(a['method'], [])) == 1 and _raises(methods[a['method']][0][0]) for a in anchors):
            return ()
    except (SyntaxError, ValueError, TypeError, RecursionError, MemoryError, UnicodeError):
        pass
    return ('public_reproducer_condition_removed',)
