"""V29: catch unresolved builtin-fixture names before paid semantic review.

Compiler scopes distinguish fixture arguments/closures/locals from global name
lookups. This bounded check does not execute or rewrite a generated test and is
not a general undefined-name, dependency or semantic-validity checker.
"""
from __future__ import annotations

import ast
import symtable

from .control_contrast import _parse

BUILTIN_FIXTURES = frozenset({'tmp_path', 'tmp_path_factory', 'tmpdir',
    'tmpdir_factory', 'monkeypatch', 'capsys', 'capfd', 'caplog', 'request'})


def unresolved_fixture_bindings(source: str) -> tuple[tuple[str, str], ...]:
    if not isinstance(source, str) or not 0 < len(source) <= 20000:
        return ()
    try:
        tree = _parse(source)
        # Runtime namespace injection prevents a sound absence inference.
        if any(isinstance(node, ast.ImportFrom) and any(a.name == '*' for a in node.names)
               or isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id in {'exec', 'eval', 'globals', 'locals', 'vars'}
               for node in ast.walk(tree)):
            return ()
        module = symtable.symtable(source, '<candidate>', 'exec')
        tables = [module]
        for table in tables:
            tables.extend(table.get_children())
        bound = {symbol.get_name() for table in tables for symbol in table.get_symbols()
            if (table is module or symbol.is_global())
            and (symbol.is_assigned() or symbol.is_imported() or symbol.is_namespace())}
        missing = set()
        test_scopes = [table for table in module.get_children()
            if table.get_type() == 'function' and table.get_name().startswith('test_')]
        for table in test_scopes:
            for symbol in table.get_symbols():
                if symbol.get_name() in BUILTIN_FIXTURES and symbol.is_referenced() \
                        and symbol.is_global() and symbol.get_name() not in bound:
                    missing.add((table.get_name()[:80], symbol.get_name()))
            # Eager comprehensions can read globals in their own compiler scope.
            # Do not reject an unused nested helper/lambda/generator merely
            # because its body would fail if somebody later executed it.
            test_scopes.extend(child for child in table.get_children()
                if child.get_name() in {'listcomp', 'setcomp', 'dictcomp'})
        return tuple(sorted(missing))
    except (SyntaxError, ValueError, TypeError, RecursionError, MemoryError):
        # Other validation/execution paths handle unsupported source. Absence
        # of this specific finding never certifies that a test will run.
        return ()
