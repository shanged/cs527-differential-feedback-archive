"""V37 full-pair generation: shared repairs are allowed on every iteration.

Only the within-pair intervention is constrained. Neither member is frozen
across iterations. Old profiles retain their original constructors/policies.
"""
from copy import deepcopy

from .control_sites import catalog, canonical_edit, construct_control, _sites, _path_site, _component


def canonical_proposal(proposal):
    result = deepcopy(proposal)
    edit = canonical_edit(result['control_edit'])
    # A newly generated source has no previously published hashed menu. Admit
    # an exact filename alias only when it identifies one supported creation.
    if edit['binding'].startswith('@path:'):
        filename = edit['binding'][len('@path:'):]
        # Count all sites, not only the bounded display menu: a duplicate after
        # the menu cutoff must still make an alias ambiguous.
        matches = [site for site in _sites(result['target_test'])
                   if site[3] == filename and _component(filename)
                   and _path_site(site[1], site[2])]
        if len(matches) != 1 or edit['literal_type'] != 'path_component':
            raise ValueError('path alias must identify one temporary-path creation filename')
        edit['binding'] = matches[0][0]
    result['control_edit'] = edit
    return result


def construct_joint_pair(proposal):
    # Validate outer fields even when the proposed intervention is unsupported.
    # Returning a static rejection lets the main loop repair BOTH members.
    from .candidate import parse_candidate_object
    if not isinstance(proposal, dict) or set(proposal) != {
        'target_test', 'control_edit', 'intended_delta', 'expected_buggy_behavior'
    }:
        raise ValueError('joint pair proposal fields')
    fallback = {key: proposal[key] for key in ('target_test', 'intended_delta', 'expected_buggy_behavior')}
    fallback['control_test'] = proposal['target_test']
    parse_candidate_object(fallback)
    try:
        candidate, _, _ = construct_control(canonical_proposal(proposal))
        return candidate, ()
    except (ValueError, TypeError, KeyError, SyntaxError, RecursionError):
        return fallback, ('joint_control_edit_unsupported',)


def construction_diagnostic(proposal):
    """Explain a failed edit without weakening construction or oracle checks."""
    try:
        construct_control(canonical_proposal(proposal))
    except (ValueError, TypeError, KeyError, SyntaxError, RecursionError) as exc:
        return {
            'reason': str(exc)[:600],
            'guidance': 'Use current_control_sites for this exact target. After changing target bytes, '
                        'use a unique named literal binding instead of a previous hashed selector. '
                        'Repair the named constraint; do not change the common oracle to obtain acceptance.',
        }
    return None


def joint_revision_context(context, events, *, calls_remaining, generations_remaining, problem_statement):
    from .binding_use import use_revision_context
    result = use_revision_context(context, events, calls_remaining=calls_remaining,
        generations_remaining=generations_remaining, problem_statement=problem_statement)
    if not isinstance(result, dict) or 'control_test' not in result.get('previous_candidate', {}):
        return result
    result = deepcopy(result)
    feedback = result.setdefault('feedback', {})
    try:
        feedback['current_control_sites'] = catalog(result['previous_candidate']['target_test'], path_inputs=True)
    except (ValueError, SyntaxError, TypeError, RecursionError):
        feedback['current_control_sites'] = []
    last = next((event for event in reversed(events) if event.get('kind') == 'generation'), None)
    if last is not None:
        proposal = last.get('analysis', {}).get('pair_edit_proposal')
        if proposal is not None:
            diagnostic = construction_diagnostic(proposal)
            if diagnostic is not None:
                feedback['control_construction_diagnostic'] = diagnostic
    feedback['joint_revision_contract'] = (
        'Return a complete revised target_test and one control_edit. Both members may change between iterations. '
        'When both fail, repair their shared setup/operation using both observed failures before selecting the '
        'trigger intervention. A subprocess is appropriate for crashes or CLI behavior, not mandatory for direct '
        'API tests. Preserve the public invariant and identical unconditional assertions within the pair. '
        'Menu hashes bind only the previous target bytes; after refactoring use a unique named binding or '
        'an exact @path:filename alias. If no supported site exists, refactor shared setup rather than freeze '
        'the target or weaken the oracle. Fresh execution of both members and semantic review are required.')
    return result
