"""Bounded, observation-derived revision memory; no model judgment or execution."""

from __future__ import annotations

from hashlib import sha256
import json
import re


def _code_hash(candidate: dict) -> str:
    # Rationale changes alone are not a new executable candidate. ASCII JSON
    # gives deterministic fingerprints for non-ASCII source text as well.
    code = {key: candidate[key] for key in ('target_test', 'control_test') if key in candidate}
    return sha256(json.dumps(code, sort_keys=True, ensure_ascii=True,
                             separators=(',', ':')).encode('ascii')).hexdigest()


def revision_context(context: dict | None, events: list[dict], *, calls_remaining: int,
                     generations_remaining: int) -> dict | None:
    """Derive compact memory from prior audited local events, never review prose.

    The workflow has four events at most. Caller-owned context/events are not
    mutated, and old candidate bodies are not copied into the summary.
    """
    if context is None:
        return None
    history = []
    for event in events:
        if event.get('kind') != 'generation':
            continue
        analysis = event['analysis']
        candidate = analysis.get('candidate')
        if not isinstance(candidate, dict):
            continue
        row = {'generation_call': event['number'], 'code_sha256': _code_hash(candidate),
               'state': event['state']}
        codes = [item['code'] for item in (analysis.get('validation') or {}).get('findings', [])
                 if isinstance(item, dict) and isinstance(item.get('code'), str)
                 and re.fullmatch(r'[a-z][a-z0-9_]{0,79}', item['code'])]
        if codes:
            row['static_findings'] = sorted(set(codes))[:8]
        observation = event.get('observation')
        executions = ({key: observation[key] for key in ('target', 'control')}
                      if isinstance(observation, dict) else
                      {'target': event['execution']} if 'execution' in event else {})
        if executions:
            row['outcomes'] = {key: value['outcome'] for key, value in executions.items()}
        reviews = [review['state'] for review in events
                   if review.get('kind') == 'alignment_review'
                   and review.get('source_attempt') == event['number']]
        if reviews:
            row['review_states'] = reviews[:2]
        earlier = next((old['generation_call'] for old in history
                        if old['code_sha256'] == row['code_sha256']), None)
        if earlier is not None:
            row['repeat_of_generation'] = earlier
        history.append(row)
    feedback = dict(context['feedback'])
    priority = {'static_validation': 'static_contract',
                'buggy_revision_execution': 'execution_prerequisites',
                'issue_alignment_review': 'issue_test_failure_alignment'}[feedback['kind']]
    slots = max(0, min(generations_remaining, calls_remaining - 1))
    feedback['revision_guidance'] = {
        'version': 1, 'repair_priority': priority, 'prior_generations': history[-3:],
        'calls_remaining': max(0, calls_remaining),
        'generation_slots_before_required_review': slots,
        'final_generation_opportunity': slots == 1,
        'interpretation': 'Observed local attempt history, not semantic truth. Call slots are upper bounds; token/cost limits and review-contract repair may stop earlier.',
    }
    return {**context, 'feedback': feedback}
