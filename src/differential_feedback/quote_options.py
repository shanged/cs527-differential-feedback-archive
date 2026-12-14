"""Exact, bounded evidence excerpts for constrained review quotations."""
from __future__ import annotations

from copy import deepcopy
import re


def quote_options(text: str, kind: str) -> list[str]:
    """Offer real substrings, never repaired, normalized or concatenated quotes.

    Full evidence remains available for reasoning. Options are mechanical
    citation aids, not selected facts that establish an aligned verdict.
    """
    if not isinstance(text, str) or kind not in {'issue', 'test', 'failure'}:
        raise ValueError('invalid quote source')
    candidates = []
    keywords = {'issue': ('bug', 'fail', 'error', 'missing', '`'),
                'test': ('assert ', 'raises(', 'warns(', 'def test_', 'getroot(', 'getuser'),
                'failure': ('error', 'failed', 'assert ', 'exception', 'traceback')}
    for index, match in enumerate(re.finditer(r'[^\r\n]+', text[:40000])):
        line = match.group().strip()
        if not line:
            continue
        priority = sum(word in line.lower() for word in keywords[kind])
        pieces = [line[:80]] + ([line[-80:]] if len(line) > 80 else [])
        for part, piece in enumerate(pieces):
            candidates.append((index, part, priority, piece))
    chosen = []; seen = {''}
    # Preserve beginning context and high-signal lines, with document-order
    # tie-breaking. End fragments retain suffixes of long diagnostics/paths.
    ordered = candidates[:4] + sorted(candidates, key=lambda row: (-row[2], row[0], row[1]))
    for _, _, _, value in ordered:
        if value not in seen:
            chosen.append(value);seen.add(value)
        if len(chosen) == 24:
            break
    return [''] + chosen


def evidence_quote_options(evidence: dict) -> dict[str, list[str]]:
    result = {'issue_quote': quote_options(evidence['public_issue']['problem_statement'], 'issue'),
            'test_quote': quote_options(evidence['target_source'], 'test'),
            'failure_quote': quote_options(evidence['buggy_execution']['failure_text'], 'failure')}
    if 'review_scope' in evidence:
        from .contrast_review import control_quote_text
        result['control_quote']=quote_options(control_quote_text(evidence),'failure')
    return result


def constrained_review_schema(base: dict, evidence: dict) -> dict:
    schema = deepcopy(base)
    schema['properties']['verdict']['enum'] = ['aligned', 'misaligned', 'unclear']
    for field, options in evidence_quote_options(evidence).items():
        schema['properties'][field]['enum'] = options
    return schema
