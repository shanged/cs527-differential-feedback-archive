"""V27: source-bound differential evidence for the in-loop alignment reviewer.

The control is advisory evidence, never an automatic alignment verdict. Only
buggy-revision observations enter this structure; independent review is separate.
"""
from __future__ import annotations

from hashlib import sha256

from .binding_control import construct_binding_pair, _bindings, _value
from .candidate import parse_candidate_object
from .models import Outcome
from .quality_policy import validate_pair_v20
from .xml_runtime import split_xml_observations


def _intervention(target, edit):
    proposal = {'target_test':target, 'control_edit':edit,
        'intended_delta':'Observed single input intervention.',
        'expected_buggy_behavior':{'target':'Observed target failure.','control':'Observed control result.'}}
    if isinstance(edit,dict) and isinstance(edit.get('binding'),str) and edit['binding'].startswith('@literal:'):
        from .control_sites import construct_control
        pair,canonical,display=construct_control(proposal)
        if canonical!=edit:raise ValueError('review requires canonical control edit')
        return pair['control_test'],{'binding':edit['binding'],**display}
    if isinstance(edit, dict) and edit.get('literal_type') == 'pytest_ini':
        from .ini_control import construct_ini_pair, ini_binding
        from .quality_policy import validate_pair_v28
        pair, codes = construct_ini_pair(proposal)
        if codes or not validate_pair_v28(parse_candidate_object(pair), proposal).valid:
            raise ValueError('contrast review requires a validated INI input intervention')
        original = ini_binding(target, edit['binding']).value
        replacement = edit['value']
        return pair['control_test'], {'binding':edit['binding'],
            'target_literal':repr(original)[:256], 'control_literal':repr(replacement)[:256],
            'literal_display_truncated':len(repr(original))>256 or len(repr(replacement))>256}
    pair, codes = construct_binding_pair(proposal)
    if codes or not validate_pair_v20(parse_candidate_object(pair)).valid:
        raise ValueError('contrast review requires a validated constructed pair')
    matches = [b for b in _bindings(target) if b[0]==edit['binding']
               or '/' not in edit['binding'] and b[0].split('/')[-1]==edit['binding']]
    if len(matches)!=1:
        raise ValueError('contrast review binding is ambiguous')
    original = matches[0][3]; replacement = _value(edit['literal_type'],edit['value'])
    return pair['control_test'], {'binding':matches[0][0],
        'target_literal':repr(original)[:256], 'control_literal':repr(replacement)[:256],
        'literal_display_truncated':len(repr(original))>256 or len(repr(replacement))>256}


def add_contrast_evidence(evidence, candidate, control, proposal):
    if control.name!='control' or control.outcome not in {Outcome.PASSED,Outcome.FAILED} \
            or type(control.exit_code) is not int or control.exit_code!=(0 if control.outcome is Outcome.PASSED else 1):
        raise ValueError('contrast review requires a resolved control')
    if candidate['target_test']!=evidence['target_source'] or not isinstance(proposal,dict):
        raise ValueError('contrast review target/proposal differs')
    expected, intervention = _intervention(evidence['target_source'],proposal.get('control_edit'))
    if expected!=candidate.get('control_test'):
        raise ValueError('contrast review control differs from typed edit')
    output, _ = split_xml_observations(control.runner_output_tail)
    observed = {'outcome':control.outcome.value, 'exit_code':control.exit_code,
        'output_text':'\n'.join((control.stderr[-1200:],control.stdout[-600:],output[-1200:])),
        'nested_pytest_runs':[{'returncode':x['returncode'],'output_tail':x.get('output_tail','')[-600:]}
                              for x in control.nested_pytest_runs[:4]]}
    return {**evidence,'review_scope':'target_and_control','paired_contrast':{
        'control_edit':dict(proposal['control_edit']), 'intervention':intervention,
        'control_sha256':sha256(expected.encode()).hexdigest(), 'control_execution':observed,
        'relation':'target_fail_control_pass' if control.outcome is Outcome.PASSED else 'both_failed',
        'interpretation':'One constructed literal input change passed existing syntax/oracle/contrast checks. '
            'Shared syntax is not semantic control validity. This is a buggy-only observation, not fixed-code evidence or an alignment judgment.'}}


def validate_contrast_evidence(evidence):
    contrast = evidence.get('paired_contrast')
    keys={'control_edit','intervention','control_sha256','control_execution','relation','interpretation'}
    if not isinstance(contrast,dict) or set(contrast)!=keys:
        raise ValueError('invalid paired review evidence fields')
    expected, intervention = _intervention(evidence['target_source'],contrast['control_edit'])
    if contrast['control_sha256']!=sha256(expected.encode()).hexdigest() or contrast['intervention']!=intervention:
        raise ValueError('paired review source/intervention is not bound')
    observed=contrast['control_execution']
    if not isinstance(observed,dict) or set(observed)!={'outcome','exit_code','output_text','nested_pytest_runs'} \
            or observed['outcome'] not in {'passed','failed'} or type(observed['exit_code']) is not int \
            or observed['exit_code']!=(0 if observed['outcome']=='passed' else 1) \
            or not isinstance(observed['output_text'],str) or len(observed['output_text'])>3002:
        raise ValueError('invalid paired control observation')
    nested=observed['nested_pytest_runs']
    if not isinstance(nested,list) or len(nested)>4 or any(
            not isinstance(x,dict) or set(x)!={'returncode','output_tail'} or type(x['returncode']) is not int
            or not isinstance(x['output_tail'],str) or len(x['output_tail'])>600 for x in nested):
        raise ValueError('invalid paired nested observations')
    relation='target_fail_control_pass' if observed['outcome']=='passed' else 'both_failed'
    if contrast['relation']!=relation or contrast['interpretation']!=(
            'One constructed literal input change passed existing syntax/oracle/contrast checks. '
            'Shared syntax is not semantic control validity. This is a buggy-only observation, not fixed-code evidence or an alignment judgment.'):
        raise ValueError('paired review interpretation differs')


def build_review_evidence(issue,candidate,target,*,control=None,proposal=None,review_profile='v7'):
    from .alignment_review import build_alignment_evidence
    evidence=build_alignment_evidence(issue,candidate['target_test'],target,review_profile=review_profile)
    if review_profile in {'v27','v28', 'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"} and control is not None:
        evidence=add_contrast_evidence(evidence,candidate,control,proposal)
        validate_contrast_evidence(evidence)
    return evidence


def control_quote_text(evidence):
    contrast=evidence.get('paired_contrast')
    if not contrast:
        return ''
    delta=contrast['intervention']; observed=contrast['control_execution']
    return (f"Binding: {delta['binding']}\nTarget literal: {delta['target_literal']}\n"
        f"Control literal: {delta['control_literal']}\nControl outcome: {observed['outcome']}\n"
        f"Control exit code: {observed['exit_code']}\nObserved output:\n{observed['output_text']}\n"
        +'\n'.join(x['output_tail'] for x in observed['nested_pytest_runs']))
