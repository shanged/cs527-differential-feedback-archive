"""Resolve short evidence references locally; use the legacy string-only schema."""
from __future__ import annotations

from .quote_options import evidence_quote_options


FIELDS = ('issue_quote', 'test_quote', 'failure_quote')


def reference_catalog(evidence: dict) -> dict[str, dict[str, str]]:
    choices = evidence_quote_options(evidence)
    return {field: {'none': '', **{f'{prefix}{index:02d}': value
                                  for index, value in enumerate(choices[field][1:], 1)}}
            for prefix, field in zip(('I', 'T', 'F', 'C'), choices)}


def resolve_references(raw: object, evidence: dict) -> tuple[object, dict | None]:
    if not isinstance(raw, dict):
        return raw, None
    catalog = reference_catalog(evidence)
    references = {field: raw.get(field) for field in catalog}
    resolved = dict(raw)
    for field in catalog:
        value = references[field]
        if field in raw and isinstance(value, str):
            resolved[field] = catalog[field].get(value, '')
    return resolved, references


def reference_findings(analysis: dict, evidence: dict) -> list[str]:
    review = analysis.get('review')
    if not isinstance(review, dict):
        return []  # The ordinary review validator rejects the malformed shape.
    references = analysis.get('review_reference_ids')
    catalog = reference_catalog(evidence)
    findings = []
    for field in catalog:
        value = references.get(field) if isinstance(references, dict) else None
        if (not isinstance(value, str) or value not in catalog[field]
                or review.get(field) != catalog[field][value]):
            findings.append(field + '_reference_invalid')
    if isinstance(references, dict) and set(references) != set(catalog):
        return ['review_fields_invalid']
    return findings
