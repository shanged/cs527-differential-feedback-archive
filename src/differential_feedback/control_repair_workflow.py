"""Opt-in control-only revision stage with a byte-identical target.

This is a component of paired generation, not a target-only fallback. Successful
completion still requires fresh target-fail/control-pass execution and grounded
target-and-control review. A target needing refactoring is returned unresolved.
"""
from dataclasses import asdict
from hashlib import sha256
import json

from .alignment_review import prepare_alignment_request,analyze_alignment_response,review_contract_findings
from .budget import BudgetLimits,BudgetUsage,reserve_call
from .candidate import TargetCandidate,parse_candidate_object
from .contrast_review import build_review_evidence
from .control_sites import catalog,repair_schema,construct_control,canonical_edit
from .feedback_diagnostic import execution_feedback
from .models import Outcome
from .openai_generation import prepare_request,extract_structured_response
from .quality_policy import validate_target_v29
from .reviewed_workflow import _jsonable


INSTRUCTIONS='''Repair only the control for this frozen target and public issue. Return decision, control_edit, intended_delta and expected_buggy_behavior only. Use decision propose_control for a concrete edit. If the target requires shared refactoring or no defensible control is supported, set decision target_refactor_required or no_supported_control and control_edit null; explain the limitation without claiming no control could ever exist. Abstention is unresolved, never acceptance. The service supplies the unchanged target; you cannot rewrite or replace it. Select an exact binding ID from the supplied source-bound menu, including @literal IDs for inline data. Never invent a selector. The control must preserve setup, operation and the SAME requirement/oracle, removing only the public trigger. Menu entries are syntax, not semantic approval. Never change expected answers, skip the operation, suppress exceptions or replace a child program. Use bool values "true"/"false", none "null", integer/float text, actual string data or hexadecimal bytes. pytest_ini is only for an existing supported config assignment with direct write and pytest -c consumption. Keep related operands compatible. Inspect observed execution and prior rejected edits; do not repeat a failed edit or disguise it by spelling. No fix or fixed outcome is supplied. If the frozen target has no defensible intervention, do not manufacture a contrast. A failed control is not evidence that the target should be weakened.'''


def analyze_control_response(response,config,source,*,path_inputs=False):
    analysis,text=extract_structured_response(response,config)
    analysis['control_reply']=None;analysis['pair_edit_proposal']=None
    if text is None:return analysis
    try:
        raw=json.loads(text)
        if not isinstance(raw,dict) or set(raw)!={'decision','control_edit','intended_delta','expected_buggy_behavior'}:
            raise ValueError('control reply must not contain or rewrite target_test')
        analysis['control_reply']=raw
        if not isinstance(raw['intended_delta'],str) or not raw['intended_delta'].strip():raise ValueError('repair rationale missing')
        if not isinstance(raw['expected_buggy_behavior'],dict) or set(raw['expected_buggy_behavior'])!={'target','control'}:
            raise ValueError('repair behavior fields')
        if any(not isinstance(x,str) or not x.strip() for x in raw['expected_buggy_behavior'].values()):
            raise ValueError('repair behavior descriptions missing')
        if raw['decision'] not in {'propose_control','no_supported_control','target_refactor_required'}:
            raise ValueError('invalid repair decision')
        analysis['repair_decision']=raw['decision']
        if raw['decision']!='propose_control':
            if raw['control_edit'] is not None:raise ValueError('abstention requires null edit')
            analysis['validation']={'valid':True,'findings':[]};return analysis
        if isinstance(raw['control_edit'],dict) and raw['control_edit'].get('literal_type')=='path_component' and not path_inputs:
            raise ValueError('path input policy is not enabled')
        proposal={'target_test':source,**{k:raw[k] for k in ('control_edit','intended_delta','expected_buggy_behavior')}}
        pair,edit,_=construct_control(proposal)
        analysis['candidate']=pair
        analysis['pair_edit_proposal']={**proposal,'control_edit':edit}
        analysis['canonicalization_applied']=edit!=raw['control_edit']
        analysis['validation']={'valid':True,'findings':[]};analysis['error']=None
    except (ValueError,TypeError,KeyError,SyntaxError,UnicodeError,RecursionError,MemoryError) as exc:
        analysis['validation']={'valid':False,'findings':[str(exc)[:500]]}
        analysis['error']='control construction rejected'
    return analysis


def run_control_repair(issue,source,config,limits,*,send_request,execute_pair,source_context=None,capabilities=None,review_format_repair=True,path_inputs=True):
    if type(review_format_repair) is not bool:raise ValueError('review format policy must be boolean')
    if type(path_inputs) is not bool:raise ValueError('path input policy must be boolean')
    if not validate_target_v29(TargetCandidate(source,'Reported bug reproduction')).valid:
        raise ValueError('control repair requires a statically valid target')
    if limits.max_calls<2 or limits.max_calls>8:raise ValueError('control repair requires two to eight total calls including review')
    target_hash=sha256(source.encode()).hexdigest();events=[];used=BudgetUsage();history=[];seen=set()
    def result(status):
        return _jsonable({'version':1,'configuration':'frozen_target_control_repair_v1_2' if path_inputs else 'frozen_target_control_repair_v1_1' if review_format_repair else 'frozen_target_control_repair_v1','instance_id':issue.instance_id,
            'target_test':source,'target_sha256':target_hash,'status':status,'events':events,'usage':asdict(used),
            'limits':asdict(limits),'model_config':asdict(config),'public_issue':issue.to_dict(),
            'source_context':source_context,'capabilities':capabilities or {},'independent_semantic_quality_review':'not performed',
            **({'review_format_repair':True} if review_format_repair else {}),**({'path_inputs':True} if path_inputs else {})})
    def reserve(preview):
        reserve_call(limits,used,input_tokens=preview['conservative_input_token_estimate'],output_tokens=config.max_output_tokens,
            estimated_cost_usd=(preview['conservative_input_token_estimate']*config.input_usd_per_million+config.max_output_tokens*config.output_usd_per_million)/1000000)
    def charge(analysis):
        nonlocal used
        u=analysis.get('usage')
        if not isinstance(u,dict) or any(type(u.get(k)) is not int or u[k]<0 for k in ('input_tokens','output_tokens')):
            raise ValueError('unknown response usage')
        if u['input_tokens']>config.max_input_tokens or u['output_tokens']>config.max_output_tokens:
            raise ValueError('response exceeded per-call limits')
        used=BudgetUsage(used.calls+1,used.input_tokens+u['input_tokens'],used.output_tokens+u['output_tokens'],
            used.cost_usd+(u['input_tokens']*config.input_usd_per_million+u['output_tokens']*config.output_usd_per_million)/1000000)
        if used.input_tokens>limits.max_input_tokens or used.output_tokens>limits.max_output_tokens or used.cost_usd>limits.max_cost_usd:
            raise ValueError('response exceeded declared budget')
    try:menu=catalog(source,path_inputs=path_inputs);schema=repair_schema(source,path_inputs=path_inputs)
    except (ValueError,SyntaxError,TypeError,RecursionError,MemoryError):return result('target_refactor_required')
    while used.calls<limits.max_calls-1:
        context={'frozen_target':source,'target_sha256':target_hash,'available_control_sites':menu,
                 'previous_control_attempts':history[-4:],'environment_capabilities':capabilities or {}}
        if path_inputs:context['path_input_contract']='path_component edits one filename in a tmp_path-derived creation call. No separators/traversal; method, data body, assertions and actual target bytes stay unchanged. Static normalization is for validation only, never executed.'
        try:
            payload,preview=prepare_request(issue,INSTRUCTIONS,schema,config,revision_context=context,source_context=source_context,format_name='control_repair')
            reserve(preview)
        except (ValueError,RuntimeError):return result('budget_or_request_stop')
        response=send_request(payload);analysis=analyze_control_response(response,config,source,path_inputs=path_inputs)
        event={'number':len(events)+1,'kind':'control_repair','request':payload,'request_sha256':preview['request_sha256'],'analysis':analysis}
        events.append(event)
        try:charge(analysis)
        except ValueError:return result('usage_or_budget_stop')
        if analysis['status']!='completed' or analysis['served_model']!=config.model or analysis.get('error') not in {None,'control construction rejected'}:
            return result('model_response_unusable')
        raw=analysis.get('control_reply') or {}
        if analysis.get('validation',{}).get('valid') and analysis.get('repair_decision') in {'no_supported_control','target_refactor_required'}:
            event['state']=analysis['repair_decision'];return result(analysis['repair_decision'])
        edit=raw.get('control_edit')
        try:identity=canonical_edit(edit)
        except (ValueError,TypeError):identity=edit
        fingerprint=sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()
        if fingerprint in seen:
            event['state']='repeated_control_stop';return result('control_repair_stalled')
        seen.add(fingerprint)
        if not analysis.get('candidate'):
            event['state']='static_rejected'
            history.append({'edit':identity,'state':'static_rejected','findings':analysis['validation']})
            continue
        candidate=analysis['candidate']
        assert candidate['target_test']==source and sha256(candidate['target_test'].encode()).hexdigest()==target_hash
        observed=execute_pair(parse_candidate_object(candidate),event['number'])
        if observed.instance_id!=issue.instance_id or observed.iteration!=event['number'] or observed.target.name!='target' or observed.control.name!='control':
            raise ValueError('control repair executor binding mismatch')
        event['observation']=_jsonable(asdict(observed))
        target,control=observed.target,observed.control
        if target.outcome is not Outcome.FAILED or target.exit_code!=1:
            event['state']='target_not_reproducing';return result('target_requires_revision')
        if control.outcome not in {Outcome.PASSED,Outcome.FAILED}:
            event['state']='control_unresolved';return result('control_execution_inconclusive')
        if control.outcome is not Outcome.PASSED or control.exit_code!=0:
            event['state']='control_failed'
            history.append({'edit':identity,'state':'control_failed','target':execution_feedback(target),'control':execution_feedback(control)})
            continue
        event['state']='mechanical_pair'
        evidence=build_review_evidence(issue,candidate,target,control=control,proposal=analysis['pair_edit_proposal'],review_profile='v36')
        repair_codes=None
        while True:
            try:
                request,review_preview=prepare_alignment_request(issue,evidence,config,review_profile='v36',repair_findings=repair_codes);reserve(review_preview)
            except (ValueError,RuntimeError):return result('review_budget_or_request_stop')
            response=send_request(request);review=analyze_alignment_response(response,config,evidence,candidate,review_profile='v36')
            events.append({'number':len(events)+1,'kind':'alignment_review','source_attempt':event['number'],'request':request,
                           'request_sha256':review_preview['request_sha256'],'analysis':review,
                           **({'review_repair_findings':repair_codes} if repair_codes else {})})
            try:charge(review)
            except ValueError:return result('usage_or_budget_stop')
            verdict=review.get('review') or {}
            if review.get('error') is None and verdict.get('verdict')=='aligned' and verdict.get('control_verdict')=='valid':
                return result('accepted_on_buggy_revision')
            if review_format_repair and review.get('error') is not None:
                findings=review_contract_findings(review,evidence,review_profile='v36')
                if repair_codes is None and findings and used.calls<limits.max_calls:
                    repair_codes=findings;continue
                return result('review_invalid')
            break
        history.append({'edit':identity,'state':'review_unaccepted','review':verdict,'findings':review.get('validation')})
    return result('control_unresolved')


def replay_control_repair(record,read_response):
    """Reconstruct all requests/decisions from raw replies, without model calls."""
    from .dataset import PublicIssueContext
    from .openai_generation import OneShotConfig
    from .run_records import _audited_execution
    from .models import PairObservation
    cursor=0
    def send(payload):
        nonlocal cursor
        event=record['events'][cursor];cursor+=1
        if payload!=event['request']:raise ValueError('control repair request reconstruction differs')
        response=read_response(event)
        if response.get('id')!=event['analysis']['response_id']:raise ValueError('control repair response binding differs')
        return response
    def execute(candidate,number):
        event=record['events'][number-1]
        if candidate!=parse_candidate_object(event['analysis']['candidate']):raise ValueError('control repair candidate differs')
        observed=event['observation']
        return PairObservation(observed['instance_id'],observed['iteration'],
            _audited_execution(observed['target'],'target'),_audited_execution(observed['control'],'control'))
    replayed=run_control_repair(PublicIssueContext(**record['public_issue']),record['target_test'],OneShotConfig(**record['model_config']),
        BudgetLimits(**record['limits']),send_request=send,execute_pair=execute,source_context=record['source_context'],capabilities=record['capabilities'],
        review_format_repair=record.get('review_format_repair',False),path_inputs=record.get('path_inputs',False))
    if cursor!=len(record['events']) or any(replayed[k]!=record[k] for k in replayed):
        raise ValueError('control repair record reconstruction differs')
    return replayed
