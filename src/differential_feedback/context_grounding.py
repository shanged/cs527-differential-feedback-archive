"""Bounded source/test context from exact buggy blobs; never import repo code.

Inspired by differentiated production/test retrieval and call correlations in
iCoRe. This is a deterministic small adaptation, not its full iterative system.
"""
import ast
import hashlib
import re


def _terms(text):
    words = re.findall(r'[A-Za-z_][A-Za-z0-9_]*', text)
    return set(part.lower().strip('_') for word in words
               for part in (word, *re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', word).split('_'))
               if len(part.strip('_')) >= 3)


def _parse_functions(source):
    try:
        tree = ast.parse(source)
        if sum(1 for _ in ast.walk(tree)) > 30000:
            return None, []
        functions = [(node, None) for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                functions += [(child, node) for child in node.body
                              if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))]
        return tree, functions[:256]
    except (SyntaxError, RecursionError, ValueError, MemoryError):
        return None, []


def _span(node):
    return range(min([node.lineno] + [x.lineno for x in node.decorator_list]) - 1, node.end_lineno)


def _best(source, query, names, test):
    tree, functions = _parse_functions(source)
    if tree is None:
        return None
    lines = source.splitlines()
    choices = []
    for node, parent in functions:
        if test and not node.name.startswith('test_'):
            continue
        body = '\n'.join(lines[node.lineno-1:node.end_lineno])
        relevance = len(query & _terms(body)) + 4 * len(query & _terms(node.name))
        calls = {n.func.id if isinstance(n.func, ast.Name) else n.func.attr
                 for n in ast.walk(node) if isinstance(n, ast.Call)
                 and isinstance(n.func, (ast.Name, ast.Attribute))}
        shared = len(calls & names)
        if relevance == 0 and shared == 0:
            continue
        parameterized = any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                            and n.func.attr == 'parametrize' for n in node.decorator_list)
        score = relevance + 8 * min(shared, 3) + int(parameterized)
        choices.append((score, -(node.end_lineno-node.lineno), -node.lineno, node, parent))
    if not choices:
        return None
    score, _, _, node, parent = max(choices, key=lambda item: item[:3])
    return score, tree, node, parent


def _complete_snippet(source, selected, fallback):
    _, tree, node, parent = selected
    lines = source.splitlines()
    indices = set(_span(node))
    if parent is not None:
        indices.add(parent.lineno-1)
    def render(chosen):
        return '\n'.join(f'{index+1}: {lines[index]}' for index in sorted(chosen))
    if len(render(indices).encode('utf-8')) > 1800:
        return fallback  # Never label an incomplete function as complete.
    used = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}
    fixtures = {arg.arg for arg in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs)}
    for helper in tree.body:
        if isinstance(helper, (ast.FunctionDef, ast.AsyncFunctionDef)) and helper.name in fixtures \
                and any((isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr == 'fixture')
                        or (isinstance(d, ast.Attribute) and d.attr == 'fixture')
                        or (isinstance(d, ast.Name) and d.id == 'fixture') for d in helper.decorator_list):
            proposed = indices | set(_span(helper))
            if len(render(proposed).encode('utf-8')) <= 1800:
                indices = proposed
                used |= {n.id for n in ast.walk(helper) if isinstance(n, ast.Name)}
    for statement in tree.body:
        if not isinstance(statement, (ast.Import, ast.ImportFrom)):
            continue
        if not any((alias.asname or (alias.name.split('.')[0] if isinstance(statement, ast.Import) else alias.name))
                   in used for alias in statement.names):
            continue
        proposed = indices | set(range(statement.lineno-1, statement.end_lineno))
        if len(render(proposed).encode('utf-8')) <= 1800:
            indices = proposed
    return render(indices)


def grounded_rank_context(blobs, terms, hints, options, symbols, legacy_rank):
    """Keep source file ranking; select a test by issue and production-call overlap.

    Limits and blob hashes are unchanged. Fallback remains the legacy snippet
    when a selected complete function cannot fit, cannot parse or has no score.
    """
    legacy = legacy_rank(blobs, terms, hints, options, symbols)
    query = set(terms) | set(symbols)
    result = []
    names = set()
    for item in legacy:
        path = item['path']
        if path.startswith(('tests/', 'testing/', 'test_')) or '/test_' in path:
            continue
        source = blobs[path].decode('utf-8', 'replace')
        selected = _best(source, query, set(), False)
        if selected:
            name = selected[2].name
            if not name.startswith('__'):
                names.add(name)
            item = dict(item, snippet=_complete_snippet(source, selected, item['snippet']))
        result.append(item)
    best = None
    for path in sorted(blobs):
        if not (path.startswith(('tests/', 'testing/', 'test_')) or '/test_' in path):
            continue
        source = blobs[path].decode('utf-8', 'replace')
        selected = _best(source, query, names, True)
        if selected is not None and (best is None or selected[0] > best[0]):
            best = selected[0], path, source, selected
    old_test = next((item for item in legacy if item not in result and
                     (item['path'].startswith(('tests/', 'testing/', 'test_')) or '/test_' in item['path'])), None)
    if best is None:
        return result + ([old_test] if old_test else [])
    _, path, source, selected = best
    # Use the same bounded lexical window as fallback for this selected file.
    single = legacy_rank({path: blobs[path]}, terms, [], options, symbols)
    fallback = single[0]['snippet'] if single else ''
    if not fallback:
        return result + ([old_test] if old_test else [])
    return result + [{'path': path, 'blob_sha256': hashlib.sha256(blobs[path]).hexdigest(),
                      'snippet': _complete_snippet(source, selected, fallback)}]
