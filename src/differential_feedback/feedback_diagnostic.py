"""Pure helpers for the final feedback ablation, not a production policy change.

Both pair arms have identical construction and target validation. Only the
presence of measured control execution feedback differs. Pair validity never
prevents an otherwise valid target from being evaluated.
"""
from dataclasses import asdict
from copy import deepcopy

from .candidate import TargetCandidate, parse_candidate_object
from .quality_policy import validate_target_v29, validate_pair_v20
from .binding_control import _bindings
from .binding_use import binding_use_codes
from .ini_control import normalized_ini_pair


ARMS = ('target_only', 'pair_hidden', 'pair_visible')


def validate_analysis(analysis):
    candidate = analysis.get('candidate')
    if not isinstance(candidate, dict):
        return {'target_valid': False, 'target_findings': ['missing_candidate'],
                'control_valid': False, 'control_findings': ['missing_candidate']}
    behavior = candidate.get('expected_buggy_behavior')
    expected = behavior.get('target', '') if isinstance(behavior, dict) else behavior
    try:
        target = validate_target_v29(TargetCandidate(candidate['target_test'], expected))
        target_valid = target.valid
        target_codes = [f.code for f in target.findings]
    except (KeyError, TypeError, ValueError):
        target_valid, target_codes = False, ['invalid_target']
    if 'control_test' not in candidate:
        return {'target_valid': target_valid, 'target_findings': target_codes,
                'control_valid': False, 'control_findings': ['not_constructed']}
    try:
        codes = [f['code'] for f in analysis['validation']['findings'] if f['severity'] == 'error']
        proposal = analysis.get('pair_edit_proposal', {})
        checked = candidate
        if proposal.get('control_edit', {}).get('literal_type') == 'pytest_ini':
            checked = normalized_ini_pair(candidate, proposal)
        pair = validate_pair_v20(parse_candidate_object(checked))
        codes += [f.code for f in pair.findings if f.severity == 'error']
        codes += list(binding_use_codes(candidate, proposal))
        control = validate_target_v29(TargetCandidate(candidate['control_test'], expected))
        codes += [f.code for f in control.findings if f.severity == 'error']
        codes = sorted(set(codes))
        valid = not codes and target_valid
    except (KeyError, TypeError, ValueError):
        valid, codes = False, ['invalid_control_construction']
    return {'target_valid': target_valid, 'target_findings': target_codes,
            'control_valid': valid, 'control_findings': codes}


def execution_feedback(execution):
    if execution is None:
        return None
    data = asdict(execution) if not isinstance(execution, dict) else deepcopy(execution)
    outcome = data['outcome']
    return {'outcome': outcome.value if hasattr(outcome, 'value') else outcome,
            'exit_code': data['exit_code'], 'error_phase': data.get('error_phase'),
            'stdout': data.get('stdout', '')[-1000:], 'stderr': data.get('stderr', '')[-2200:],
            'runner_output_tail': data.get('runner_output_tail', '')[-2800:],
            'nested_pytest_runs': [{'returncode': x['returncode'], 'output_tail': x.get('output_tail', '')[-1200:]}
                                   for x in data.get('nested_pytest_runs', [])[:4]]}


def revision_feedback(event, arm, capabilities):
    if arm not in ARMS:
        raise ValueError('unknown diagnostic arm')
    analysis = event['analysis']
    candidate = deepcopy(analysis.get('pair_edit_proposal') or analysis.get('candidate'))
    if arm == 'target_only' and isinstance(candidate, dict):
        behavior = candidate.get('expected_buggy_behavior')
        candidate = {'target_test': candidate.get('target_test'),
                     'expected_buggy_behavior': behavior.get('target', '') if isinstance(behavior, dict) else behavior}
    feedback = {'previous_candidate': candidate, 'target_static': event['validation']['target_findings'],
                'target_execution': execution_feedback(event.get('target_execution')),
                'environment_capabilities': deepcopy(capabilities)}
    if arm != 'target_only':
        feedback['control_static'] = event['validation']['control_findings']
        source = (analysis.get('candidate') or {}).get('target_test', '')
        try:
            feedback['available_control_bindings'] = [b[0] for b in _bindings(source)][:32]
        except (ValueError, TypeError, SyntaxError):
            feedback['available_control_bindings'] = []
    if arm == 'pair_visible' and 'control_execution' in event:
        feedback['control_execution'] = execution_feedback(event['control_execution'])
    return feedback


def primary_success(target_execution, fixed_execution):
    """Pure fail/pass endpoint; timeout/error/invalid/missing is never success."""
    return (target_execution is not None and fixed_execution is not None
            and target_execution.get('outcome') == 'failed' and target_execution.get('exit_code') == 1
            and fixed_execution.get('outcome') == 'passed' and fixed_execution.get('exit_code') == 0)
