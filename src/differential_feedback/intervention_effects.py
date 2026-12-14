"""Bounded syntactic intervention traces, not resolved data flow or proof."""
import ast
from copy import deepcopy
from hashlib import sha256

from .binding_control import _bindings, _value
from .control_contrast import _parse, _embedded
from .grounded_revision import grounded_revision_context


def intervention_evidence(source, edit):
    result = {'target_sha256': sha256(source.encode()).hexdigest(), 'analysis_scope': 'Bounded direct syntax; aliases and dynamic data flow are unresolved.'}
    try:
        bindings = _bindings(source)
        leaf = edit.get('binding', '').split('/')[-1]
        matches = [b for b in bindings if b[0].split('/')[-1] == leaf]
        if len(matches) == 1:
            binding, inner, _, original, _ = matches[0]
            tree = _parse(inner)
            result['unique_same_leaf_binding'] = binding
            result['selector_matches_exactly'] = '/' not in edit['binding'] or binding == edit['binding']
            result['target_literal'] = repr(original)[:256]
            result['control_literal'] = repr(_value(edit['literal_type'],edit['value']))[:256]
            writes = [ast.get_source_segment(inner, n)[:800] for n in ast.walk(tree)
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'write_text'
                and any(isinstance(a, ast.Name) and isinstance(a.ctx, ast.Load) and a.id == leaf for a in ast.walk(n))]
            result['direct_write_consumers'] = writes[:8]
            result['direct_write_consumer_count'] = len(writes)
            if len(writes) > 1:
                result['multi_site_warning'] = ('The selected input is read in multiple file writes. A common replacement changes ALL these sites. '
                    'If the trigger is equality/collision between their inputs, the common edit can preserve it. '
                    'Use independent inputs for the participating sites and intervene on one while preserving intended behavior.')
            result['comparisons_reading_binding'] = [ast.get_source_segment(inner,n)[:400] for n in ast.walk(tree)
                if isinstance(n,ast.Compare) and any(isinstance(a,ast.Name) and a.id==leaf for a in ast.walk(n))][:8]
        inline=[]
        for node in ast.walk(_parse(source)):
            if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=='write_text' \
                    and node.args and isinstance(node.args[0],ast.Constant) and _embedded(node.args[0].value) is not None:
                inline.append(ast.get_source_segment(source,node)[:500])
        if inline:
            result['unsupported_inline_program_writes']=inline[:8]
            result['inline_repair']='Assign each child Python program to a named literal variable before write_text. Inline write_text literals have NO selectable nested binding. A Path variable is not a source-program variable.'
        result['marker_oracle_warning']='Diagnostic markers must be unconditional at the SAME method entry and observable in BOTH members. Never assert a marker printed only in the triggering branch; that demands the trigger in the control.'
    except (SyntaxError,ValueError,TypeError,RecursionError,MemoryError,UnicodeError,KeyError):
        result['unresolved']=True
    return result


def traced_revision_context(context, events, *, calls_remaining, generations_remaining, problem_statement):
    result=grounded_revision_context(context,events,calls_remaining=calls_remaining,
        generations_remaining=generations_remaining,problem_statement=problem_statement)
    if not isinstance(result,dict) or 'control_test' not in result.get('previous_candidate',{}):
        return result
    last=next((e for e in reversed(events) if e.get('kind')=='generation'),None)
    if last is None:return result
    edit=last['analysis'].get('pair_edit_proposal',{}).get('control_edit',{})
    result=deepcopy(result)
    result['feedback']['intervention_effects']=intervention_evidence(result['previous_candidate']['target_test'],edit)
    # Correct the inherited blanket advice: coupled data and relational sites
    # require different interventions. Preserve the catalog and original edit.
    if 'binding_control_repair' in result['feedback']:
        result['feedback']['binding_control_repair']['next_action']=('Select one unique literal binding in the returned target. '
            'For coupled operand types derive the related data from that input; for a relation between sites keep independent inputs and edit one site. '
            'Preserve operations and unconditional common oracles. Static bindings do not certify semantic validity.')
    return result


def branch_marker_oracle_codes(candidate, edit):
    """Reject assertions demanding a synthetic marker emitted only by one branch.

    Restricted to literal print markers and direct membership assertions. It does
    not interpret real project diagnostics or infer arbitrary program behavior.
    """
    try:
        source=candidate['target_test'];tree=_parse(source)
        assertions={n.left.value for statement in ast.walk(tree) if isinstance(statement,ast.Assert)
            for n in ast.walk(statement.test) if isinstance(n,ast.Compare)
            and isinstance(n.left,ast.Constant) and isinstance(n.left.value,str)
            and any(isinstance(op,ast.In) for op in n.ops)}
        leaf=edit.get('binding','').split('/')[-1]
        programs=[tree];seen=0
        for depth in range(5):
            following=[]
            for program in programs:
                seen+=1
                if seen>32:return ()
                conditional=set();all_prints={};both_branches=set()
                for n in ast.walk(program):
                    if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='print' \
                            and n.args and isinstance(n.args[0],ast.Constant) and isinstance(n.args[0].value,str):
                        all_prints.setdefault(n.args[0].value,[]).append(n)
                    if isinstance(n,ast.If) and any(isinstance(a,ast.Name) and a.id==leaf for a in ast.walk(n.test)):
                        branch_markers=[]
                        for branch in (n.body,n.orelse):
                            markers=set()
                            for statement in branch:
                                for a in ast.walk(statement):
                                    if isinstance(a,ast.Call):
                                        conditional.add(id(a))
                                        if isinstance(a.func,ast.Name) and a.func.id=='print' and a.args \
                                                and isinstance(a.args[0],ast.Constant) and isinstance(a.args[0].value,str):
                                            markers.add(a.args[0].value)
                            branch_markers.append(markers)
                        both_branches.update(branch_markers[0] & branch_markers[1])
                    if isinstance(n,ast.Constant) and isinstance(n.value,(str,bytes)):
                        embedded=_embedded(n.value)
                        if embedded is not None:following.append(embedded)
                if any(marker in assertions and marker not in both_branches and all(id(p) in conditional for p in prints) for marker,prints in all_prints.items()):
                    return ('trigger_only_marker_oracle',)
            programs=following
    except (SyntaxError,ValueError,TypeError,RecursionError,MemoryError,UnicodeError,KeyError):
        return ()
    return ()
