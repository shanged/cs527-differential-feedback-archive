"""V14 retained execution witnesses and grounded contrast repair feedback."""
from __future__ import annotations

from .contrast_evidence import code_fingerprint, describe_contrast
from .revision_guidance import revision_context
from .xml_runtime import split_xml_observations


def counterfactual_context(context, events, *, calls_remaining, generations_remaining):
    result = revision_context(context, events, calls_remaining=calls_remaining,
                              generations_remaining=generations_remaining)
    if result is None:
        return None
    feedback = result['feedback']
    guide = feedback['revision_guidance']
    guide['version'] = 2
    seen = {}
    for row in guide['prior_generations']:
        event = next(event for event in events if event['number'] == row['generation_call'])
        fingerprint = code_fingerprint(event['analysis']['candidate'], structural=True)
        row['structural_code_sha256'] = fingerprint
        if fingerprint in seen:
            row['structural_repeat_of_generation'] = seen[fingerprint]
        else:
            seen[fingerprint] = row['generation_call']
    candidate = result.get('previous_candidate', {})
    if 'control_test' in candidate:
        feedback['current_contrast'] = describe_contrast(candidate)
    last = next((event for event in reversed(events) if event.get('kind') == 'generation'
                 and ('execution' in event or 'observation' in event)), None)
    if last is not None:
        retain_details = feedback['kind'] == 'static_validation'
        def witness(execution):
            output, observations = split_xml_observations(execution.get('runner_output_tail', ''))
            return {'outcome': execution['outcome'], 'exit_code': execution['exit_code'],
                'error_phase': execution.get('error_phase', 'unknown'),
                **({'failure_excerpt': execution.get('stderr', '')[-600:],
                    'output_excerpt': output[-400:]} if retain_details else {}),
                'nested_returncodes': [event['returncode'] for event in execution.get('nested_pytest_runs', [])[:8]],
                'xml_root_tags': [event['root_tag'] for event in observations[:4]]}
        executions = last.get('observation', {})
        members = ({key: witness(executions[key]) for key in ('target', 'control')}
                   if executions else {'target': witness(last['execution'])})
        feedback['last_execution_witness'] = {
            'source_generation_call': last['number'],
            'source_code_sha256': code_fingerprint(last['analysis']['candidate']),
            'members': members,
            'historical_details_retained': retain_details,
            'interpretation': 'Historical execution of the bound generation, not a rerun or observation of the current candidate.'}
        if 'control' in members:
            both_failed = all(member['outcome'] == 'failed' for member in members.values())
            contrast = members['target']['outcome'] == 'failed' and members['control']['outcome'] == 'passed'
            feedback['control_viability_evidence'] = {
                'status': ('not_demonstrated_both_failed' if both_failed else
                           'mechanical_contrast_only' if contrast else 'unresolved'),
                'next_action': ('Identify a public-issue-supported condition that is absent from the control. '
                    'Changing only an artifact name is not evidence of trigger removal. A global missing '
                    'feature may admit no meaningful control under this invariant; report uncertainty '
                    'in intended_delta instead of inventing a witness. This is not an issue-level verdict.')}
    return result
