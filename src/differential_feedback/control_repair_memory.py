"""V22 bounded buggy-only repair evidence; never acceptance or code rewriting."""
from __future__ import annotations

import ast
from hashlib import sha256
import json
import re

from .control_contrast import _embedded, _parse
from .counterfactual_revision import counterfactual_context
from .contrast_evidence import code_fingerprint


def structural_edits(candidate: dict) -> dict:
    """Describe up to four AST differences, including literal child programs.

    Paths are syntax locations, not resolved data flow or proof of applicability.
    The same parser bounds as the contrast gate apply; no repository code runs.
    """
    unknown = {'status': 'unsupported', 'edits': [], 'truncated': False}
    if any(not isinstance(candidate.get(k), str) or not 0 < len(candidate[k]) <= 20000
           for k in ('target_test', 'control_test')):
        return unknown
    edits = []; truncated = False

    def record(left, right, path, scope, kind):
        nonlocal truncated
        if len(edits) == 4:
            truncated = True
            return
        def text(node):
            if isinstance(node, list):
                # AST object repr contains process-specific addresses. Serialize
                # bounded syntax instead so request reconstruction is exact.
                parts = [ast.unparse(item) if isinstance(item, ast.AST) else repr(item)
                         for item in node[:4]]
                return ('['+', '.join(parts)+(', ...' if len(node)>4 else '')+']')[:160]
            return (ast.unparse(node) if isinstance(node, ast.AST) else repr(node))[:160]
        edits.append({'kind': kind, 'path': path[-240:], 'scope': scope[-80:],
            'target_node': type(left).__name__, 'control_node': type(right).__name__,
            'target_excerpt': text(left), 'control_excerpt': text(right)})

    def compare(left, right, path='module', scope='', depth=0, embedded_depth=0):
        if depth > 80 or embedded_depth > 4:
            raise ValueError('bounded AST depth exceeded')
        if isinstance(left, ast.Constant) and isinstance(right, ast.Constant):
            if type(left.value) is type(right.value) and left.value == right.value:
                return
            a, b = _embedded(left.value), _embedded(right.value)
            if a is not None and b is not None:
                compare(a, b, path+'.embedded', scope, depth+1, embedded_depth+1)
            else:
                record(left, right, path, scope, 'literal_change')
        elif type(left) is not type(right):
            record(left, right, path, scope, 'structure_change')
        elif isinstance(left, ast.AST):
            if isinstance(left, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                scope = left.name
            for field, value in ast.iter_fields(left):
                compare(value, getattr(right, field), path+'.'+field, scope, depth+1, embedded_depth)
        elif isinstance(left, list):
            if len(left) != len(right):
                record(left, right, path, scope, 'sequence_length_change')
            else:
                for index, (a, b) in enumerate(zip(left, right)):
                    compare(a, b, f'{path}[{index}]', scope, depth+1, embedded_depth)
        elif left != right:
            record(left, right, path, scope, 'value_change')

    try:
        compare(_parse(candidate['target_test']), _parse(candidate['control_test']))
        result = {'status': 'observed_syntax', 'edits': edits, 'truncated': truncated}
        return result if len(json.dumps(result, ensure_ascii=True)) <= 8000 else unknown
    except (SyntaxError, ValueError, TypeError, RecursionError, MemoryError):
        return unknown


def _exception_cues(execution):
    """Literal reported exception lines, not a diagnosis that they are incidental."""
    cues = []
    for index, event in enumerate(execution.get('nested_pytest_runs', [])[:8]):
        if event['returncode'] == 0:
            continue
        for line in event.get('output_tail', '').splitlines():
            match = re.match(r'^\s*(?:E\s+)?([A-Za-z_][A-Za-z0-9_]*(?:Error|Exception)):\s*(.*)', line)
            if match:
                cues.append({'nested_run': index+1, 'returncode': event['returncode'],
                    'reported_exception': match[1][:80], 'line': line[:240]})
                if len(cues) == 2:
                    return cues
    return cues


def control_repair_context(context, events, *, calls_remaining, generations_remaining):
    result = counterfactual_context(context, events, calls_remaining=calls_remaining,
                                    generations_remaining=generations_remaining)
    if result is None:
        return None
    feedback = result['feedback']; guide = feedback['revision_guidance']
    guide['version'] = 3
    generations = [e for e in events if e.get('kind') == 'generation'
                   and isinstance(e['analysis'].get('candidate'), dict)]
    candidate = result.get('previous_candidate', {})
    if 'control_test' not in candidate:
        return result  # Matched baseline retains target history, never pair-only cues.
    feedback.pop('current_contrast', None)  # Replace the opaque-string cue, don't duplicate it.
    current = structural_edits(candidate)
    rejected = [e for e in generations if e['state'] == 'static_rejected']
    current_codes = sorted({f['code'] for f in feedback.get('findings', [])})
    recurring = sorted(set(current_codes) & {f['code'] for e in rejected[:-1]
                       for f in e['analysis']['validation']['findings']})
    repair = {'source_code_sha256': code_fingerprint(candidate), 'syntax': current,
        'recurring_static_codes': recurring,
        'next_action': 'Use the observed control failure and supported contrast contract to choose a coherent intervention. '
            'Keep shared setup, operation and oracle identical; no assertion weakening or exception suppression. '
            'A rejected shape is a support limit, not proof that a meaningful control is impossible.'}
    if 'control_shared_structure_changed' in current_codes:
        repair['next_action'] = (
            'The AST shape changes, so renaming or reformatting this edit cannot repair it. '
            'If public/source evidence supports the same intervention, express it through one literal trigger binding '
            'with identical shared method/control-flow bodies in both members. For an exception-producing helper, '
            'a shared body may branch on that fixture input while all assertions stay unconditional and identical. '
            'Otherwise choose a different evidence-supported hypothesis. Do not replace a raise with a return only '
            'in the control, add an exception-catching oracle, or invent a production option.')
    elif 'control_multiple_trigger_changes' in current_codes:
        repair['next_action'] = (
            'Several literal inputs change. Reconstruct both members around one coherent literal trigger binding, '
            'deriving related setup from it identically when justified. Check that operand types and prerequisites '
            'remain compatible; changing one comparison literal while leaving incompatible construction is not a repair. '
            'Preserve the public invariant and unchanged unconditional oracle; do not hardcode an expectation to pass.')
    if recurring:
        repair['reconsider_hypothesis'] = True
        repair['repeat_warning'] = 'The same static support limit has already recurred; do not spend the next generation repeating that rejected representation.'
    last = next((e for e in reversed(generations) if 'observation' in e), None)
    if last is not None:
        repair['control_execution_cues'] = {
            'source_generation_call': last['number'],
            'source_code_sha256': code_fingerprint(last['analysis']['candidate']),
            'reported_exceptions': _exception_cues(last['observation']['control']),
            'interpretation': 'Historical literal child-output cues, possibly expected by the scenario. '
                'Inspect the first failed prerequisite before interpreting later diagnostic assertions; these are not semantic judgments.'}
    review = next((e for e in reversed(events) if e.get('kind') == 'alignment_review'), None)
    if review is not None:
        source = next(e for e in generations if e['number'] == review['source_attempt'])
        repair['last_target_review'] = {'source_generation_call': source['number'],
            'review_call': review['number'], 'verdict': review['state'],
            'target_sha256': sha256(source['analysis']['candidate']['target_test'].encode()).hexdigest(),
            'interpretation': 'Assessment of this historical target and execution only; no judgment is reused for acceptance. A repaired pair still needs fresh execution and review.'}
    feedback['control_contract_repair'] = repair
    return result
