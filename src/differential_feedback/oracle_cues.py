"""Bounded source-derived review cues; never execute or certify an oracle."""

from __future__ import annotations

import ast


def source_oracle_cues(source: str) -> list[dict]:
    """Expose direct XML-root selection without trusting a variable's name.

    This is deliberately syntactic: aliases can be shadowed and tags checked
    elsewhere. A cue is neither a runtime observation nor a rejection rule.
    Absence of a cue does not establish the validity of any precondition.
    """
    if not isinstance(source, str) or not 0 < len(source) <= 20_000:
        raise ValueError("oracle source is missing or oversized")
    try:
        tree = ast.parse(source)
        nodes = list(ast.walk(tree))
        if len(nodes) > 4000:
            return []
        imports = {}
        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports[alias.asname or alias.name.split('.')[0]] = alias.name if alias.asname else alias.name.split('.')[0]
            elif isinstance(node, ast.ImportFrom) and node.module:
                for alias in node.names:
                    imports[alias.asname or alias.name] = node.module + '.' + alias.name
        def qualified(node):
            if isinstance(node, ast.Name):
                return imports.get(node.id, node.id)
            if isinstance(node, ast.Attribute):
                return qualified(node.value) + '.' + node.attr
            return ''
        cues = []
        for node in sorted((n for n in nodes if isinstance(n, (ast.Assign, ast.AnnAssign))),
                           key=lambda n: (n.lineno, n.col_offset)):
            value = node.value
            if not isinstance(value, ast.Call) or value.args or value.keywords \
                    or not isinstance(value.func, ast.Attribute) or value.func.attr != 'getroot' \
                    or not isinstance(value.func.value, ast.Call) \
                    or qualified(value.func.value.func) != 'xml.etree.ElementTree.parse':
                continue
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            names = [target.id for target in targets if isinstance(target, ast.Name)]
            if not names:
                continue
            cues.append({'kind': 'parsed_xml_root', 'line': node.lineno, 'bindings': [name[:80] for name in names[:4]],
                         'binding_names_truncated': len(names) > 4 or any(len(name) > 80 for name in names[:4]),
                         'expression': (ast.get_source_segment(source, value) or '')[:240],
                         'interpretation': 'Source-derived cue, not runtime evidence or a failed precondition.',
                         'review_question': 'This syntactically selects an XML root. Its variable name does not '
                         'establish the element tag. Check the visible tag/path preconditions and the issue '
                         'before attributing missing child-element attributes to the reported bug.'})
            if len(cues) == 8:
                break
        return cues
    except (SyntaxError, ValueError, RecursionError):
        return []
