"""Revision-limited follow-up to the completed four-call, 100-issue experiment.

Preparation never calls a model. Separate final ledger, first-run-only selection,
strict reviewed V37 acceptance, and an all-generation barrier preserve the study.
"""
import argparse
from decimal import Decimal, ROUND_DOWN
import shutil
import run_final_lite100 as previous
from revision_study_ledger import RevisionStudyLedger
from revision_limited_workflow import run_reviewed_issue, audit_reviewed_run, revision_limits, MAX_REVISIONS, MAX_REQUESTS
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from differential_feedback.models import PairObservation
from differential_feedback.budget import BudgetLimits
from differential_feedback.container_plan import ContainerPlan
from differential_feedback.dataset import PublicIssueContext
from differential_feedback.openai_generation import OneShotConfig
from differential_feedback.openai_generation import analyze_response
from differential_feedback.alignment_review import analyze_alignment_response,evidence_bytes
from differential_feedback.contrast_review import build_review_evidence
from differential_feedback.run_records import _audited_execution
from differential_feedback.run_records import accepted_run_to_issue_result,rejected_run_to_issue_result
from differential_feedback.reviewed_workflow import _jsonable,final_generation_attempt
from differential_feedback.source_context import retrieve_buggy_source_context,validate_source_context
from differential_feedback.spend_ledger import SpendLedger,DurableSender
from differential_feedback.benchmark_adapters import run_member
from differential_feedback.container_plan import inspect_local_image
from run_v2_arm import _private_key
from prepare_final_lite100 import DIRECTORY,SELECTION,METADATA,declare,digest,save,adapter_digest

DIRECTORY=ROOT/'runs/final-evaluation/lite_mixed_100_revision_limited'
BUNDLE=DIRECTORY/'frozen-inputs.json'
GLOBAL_FINAL_CEILING=10.0
CONFIG=OneShotConfig('gpt-5.6-luna',60000,4000,.025,.25,1.2)
LIMITS=revision_limits(CONFIG)


def stopping_policy():
    return {'max_revisions':MAX_REVISIONS,'maximum_candidate_generations':MAX_REVISIONS+1,
        'per_issue_call_limit':None,'per_issue_cost_limit_usd':None,
        'review_format_repairs_per_candidate':1,'derived_maximum_calls_per_arm':MAX_REQUESTS,
        'limits_field_role':'derived accounting envelope, not a per-issue stopping budget',
        'combined_final_study_ceiling_usd':GLOBAL_FINAL_CEILING}


def _study_ledger(bundle):
    return RevisionStudyLedger(DIRECTORY/'ledger.jsonl',max_calls=bundle['maximum_calls'],max_cost_usd=bundle['study_spend_cap_usd'])


def run_baseline_with_callbacks(issue,initial,revision,schema,config,limits,*,execute_target,send_request,source_context,validation_profile):
    return run_reviewed_issue(issue,initial,revision,schema,config,limits,arm='baseline',execute=execute_target,
        send_request=send_request,source_context=source_context,validation_profile=validation_profile,max_revisions=MAX_REVISIONS)


def run_issue_with_callbacks(issue,initial,revision,schema,config,limits,*,execute_pair,send_request,source_context,validation_profile):
    return run_reviewed_issue(issue,initial,revision,schema,config,limits,arm='differential',execute=execute_pair,
        send_request=send_request,source_context=source_context,validation_profile=validation_profile,max_revisions=MAX_REVISIONS)


def prompts():
    result=previous.prompts()
    changes={
        'The same four-call total limit includes repair attempts.':'The initial candidate plus at most three candidate revisions is the stopping allowance; review calls do not consume candidate revision attempts.',
        'V13 generation and target-only alignment review share four total model calls.':'The initial candidate plus three revisions are allowed. Each candidate may receive semantic review and at most one review-format repair; reviews are separate from candidate revisions.',
        'Remaining budgets include generation AND review and do not promise a retry.':'Reviews do not consume candidate revision attempts. Stop after the initial candidate and at most three revisions, or earlier acceptance or a terminal error.',
        'Shared budgets include\ngeneration and review;':'Candidate revision allowance excludes review calls;'}
    prefix='Revision-limited follow-up: allow the initial candidate and up to three revisions. No independent per-issue spending or call cutoff is applied. Reviews do not count as candidate revisions.\n\n'
    for key,text in result.items():
        for old,new in changes.items():text=text.replace(old,new)
        if 'four-call' in text or 'four total model calls' in text:raise ValueError('stale four-call instruction')
        result[key]=prefix+text
    return result



def code_hashes():
    hashes=previous.code_hashes()
    for relative in ('scripts/run_revision_limited_lite100.py','scripts/revision_limited_workflow.py','scripts/revision_study_ledger.py'):
        hashes[relative]=digest(ROOT/relative)
    return hashes



def selected_environments(declaration):
    chosen=[]
    for item in declaration['candidate_order']:
        path=DIRECTORY/'environments'/f"{item['instance_id']}.json"
        if not path.exists():break
        report=json.loads(path.read_bytes())
        if report['selection_sha256']!=digest(SELECTION) or report['adapter_sha256']!=adapter_digest():
            raise ValueError('environment adapter/selection binding changed')
        if report['status']=='eligible':
            if not report.get('buggy_reference',{}).get('ready') or not report.get('fixed_reference',{}).get('ready'):
                raise ValueError('eligible issue lacks official reference verification')
            chosen.append((item,report,path))
        elif report['status']!='ineligible':raise ValueError('unfinished environment gate')
        if len(chosen)==100:break
    if len(chosen)!=100:raise ValueError(f'only {len(chosen)}/100 environments are eligible; final inputs not frozen')
    return chosen


def finish_freeze(bundle):
    for relative,expected in bundle['implementation_sha256'].items():
        source=ROOT/relative;dest=DIRECTORY/'frozen-source'/relative
        if digest(source)!=expected:raise ValueError('implementation changed during freeze')
        dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.exists() and dest.read_bytes()!=source.read_bytes():raise ValueError('archived follow-up source differs')
        if not dest.exists():dest.write_bytes(source.read_bytes())
    save(DIRECTORY/'ready.json',{'environment_cohort_ready':True,'ready_for_paid_final_evaluation':True,
        'issues':100,'arms':200,'frozen_inputs_sha256':digest(BUNDLE),'stopping_policy':stopping_policy(),
        'study_spend_cap_usd':bundle['study_spend_cap_usd'],'maximum_algorithm_cost_usd':200*LIMITS.max_cost_usd,
        'global_ceiling_can_stop_study_between_arms':True,'api_requests_sent_during_preparation':0})





def freeze():
    if BUNDLE.exists():
        load_bundle();print('Follow-up already frozen; original experiment unchanged.');return
    if list((DIRECTORY/'generation').glob('*.json')) or (DIRECTORY/'ledger.jsonl').exists():raise ValueError('cannot freeze after paid follow-up activity')
    parent=previous.load_bundle()
    summary=json.loads((previous.DIRECTORY/'summary.json').read_bytes())
    state=SpendLedger(previous.DIRECTORY/'ledger.jsonl',max_calls=800,max_cost_usd=10).state()
    if state.pending_id is not None or state.calls!=summary['integrity']['ledger_calls'] or abs(state.cost_usd-summary['integrity']['estimated_cost_usd'])>1e-9:
        raise ValueError('original paid usage is not settled/bound')
    available=float((Decimal(str(GLOBAL_FINAL_CEILING))-Decimal(str(state.cost_usd))).quantize(Decimal('.01'),rounding=ROUND_DOWN))
    if available<LIMITS.max_cost_usd:raise ValueError('overall allowance cannot cover one complete revision-limited arm')
    for source in (previous.DIRECTORY/'environments').glob('*.json'):
        destination=DIRECTORY/'environments'/source.name;destination.parent.mkdir(parents=True,exist_ok=True)
        if destination.exists() and destination.read_bytes()!=source.read_bytes():raise ValueError('reused environment differs')
        if not destination.exists():shutil.copyfile(source,destination)
    for item in parent['issues']:
        ident=item['public_issue']['instance_id'];source=previous.DIRECTORY/'contexts'/f'{ident}.json'
        destination=DIRECTORY/'contexts'/source.name;destination.parent.mkdir(parents=True,exist_ok=True)
        if destination.exists() and destination.read_bytes()!=source.read_bytes():raise ValueError('reused context differs')
        if not destination.exists():shutil.copyfile(source,destination)
    bundle={'version':1,'study_id':'lite_mixed_100_revision_limited','validation_profile':'v37',
        'adapter':parent['adapter'],'selection_sha256':digest(SELECTION),'metadata_sha256':digest(METADATA),
        'implementation_sha256':code_hashes(),'model_config':asdict(CONFIG),'limits':asdict(LIMITS),
        'prompts':prompts(),'issues':parent['issues'],'retrieval':parent['retrieval'],
        'stopping_policy':stopping_policy(),'maximum_calls':200*MAX_REQUESTS,
        'maximum_cost_usd':available,'maximum_algorithm_cost_usd':200*LIMITS.max_cost_usd,
        'study_spend_cap_usd':available,'parent_final_cost_usd':state.cost_usd,
        'parent_frozen_inputs_sha256':digest(previous.BUNDLE),
        'parent_summary_sha256':digest(previous.DIRECTORY/'summary.json'),
        'parent_ledger_sha256':digest(previous.DIRECTORY/'ledger.jsonl'),
        'analysis_label':'post-hoc revision-limit follow-up on the same cohort; original matched four-call result retained',
        'api_requests_sent':0}
    save(BUNDLE,bundle);finish_freeze(bundle)
    print(json.dumps({'prepared':True,'issues':100,'max_revisions':3,'per_issue_spend_limit':None,'study_spend_cap_usd':available,'api_requests_sent':0}))



def load_bundle():
    bundle=json.loads(BUNDLE.read_bytes())
    if bundle['selection_sha256']!=digest(SELECTION) or bundle['metadata_sha256']!=digest(METADATA) \
            or bundle['implementation_sha256']!=code_hashes() or bundle['prompts']!=prompts():
        raise ValueError('frozen final inputs changed; do not start/resume generation')
    if len(bundle['issues'])!=100 or bundle['model_config']!=asdict(CONFIG) or bundle['limits']!=asdict(LIMITS):
        raise ValueError('final cohort or budget differs')
    if bundle.get('stopping_policy')!=stopping_policy():raise ValueError('follow-up stopping policy differs')
    if bundle['parent_frozen_inputs_sha256']!=digest(previous.BUNDLE) or bundle['parent_summary_sha256']!=digest(previous.DIRECTORY/'summary.json') or bundle['parent_ledger_sha256']!=digest(previous.DIRECTORY/'ledger.jsonl'):
        raise ValueError('original experiment changed after follow-up declaration')
    parent=json.loads(previous.BUNDLE.read_bytes())
    summary=json.loads((previous.DIRECTORY/'summary.json').read_bytes())
    parent_cost=summary['integrity']['estimated_cost_usd']
    expected_cap=float((Decimal(str(GLOBAL_FINAL_CEILING))-Decimal(str(parent_cost))).quantize(Decimal('.01'),rounding=ROUND_DOWN))
    if bundle['issues']!=parent['issues'] or bundle['parent_final_cost_usd']!=parent_cost or bundle['study_spend_cap_usd']!=expected_cap:
        raise ValueError('follow-up cohort/context or combined spend accounting changed')
    if bundle['maximum_algorithm_cost_usd']!=200*LIMITS.max_cost_usd:
        raise ValueError('derived algorithm cost accounting changed')
    if not 0<bundle['study_spend_cap_usd']<=GLOBAL_FINAL_CEILING-bundle['parent_final_cost_usd']+1e-9:
        raise ValueError('follow-up exceeds combined final allowance')
    if bundle['maximum_calls']!=200*MAX_REQUESTS or bundle['maximum_cost_usd']!=bundle['study_spend_cap_usd']:
        raise ValueError('follow-up study accounting differs')
    chosen=selected_environments(json.loads(SELECTION.read_bytes()))
    metadata={row['instance_id']:row for row in json.loads(METADATA.read_bytes())}
    if [i['public_issue']['instance_id'] for i in bundle['issues']]!=[i['instance_id'] for i,_,_ in chosen]:
        raise ValueError('final issues differ from seeded eligibility order')
    for item,(_,environment,_) in zip(bundle['issues'],chosen):
        ident=item['public_issue']['instance_id'];path=DIRECTORY/'environments'/f'{ident}.json'
        if digest(path)!=item['environment_sha256']:raise ValueError('environment binding changed')
        row=metadata[ident];expected={k:row[k] for k in ('instance_id','repo','base_commit','problem_statement')}
        if item['public_issue']!=expected or item['image_id']!=environment['image_id'] \
                or item['production_patch_sha256']!=environment['production_patch_sha256'] \
                or item['source_context'].get('base_commit')!=row['base_commit']:
            raise ValueError('public issue/image/context/fix binding differs')
    ready=DIRECTORY/'ready.json'
    if ready.exists() and json.loads(ready.read_bytes())['frozen_inputs_sha256']!=digest(BUNDLE):
        raise ValueError('final input bytes changed after readiness declaration')
    return bundle


def order(bundle):
    return [(item,arm) for i,item in enumerate(bundle['issues']) for arm in
        (('baseline','differential') if i%2==0 else ('differential','baseline'))]


def run_path(item,arm):return DIRECTORY/'generation'/f"{item['public_issue']['instance_id']}-{arm}.json"


def repository_comparison(bundle,rows):
    """Keep every selected issue in its denominator, including rejected arms."""
    lookup={}
    for row in rows:
        key=(row['instance_id'],row['arm'])
        if key in lookup or row['arm'] not in {'baseline','differential'} or type(row['success']) is not bool:
            raise ValueError('duplicate or invalid repository result')
        lookup[key]=row['success']
    expected={(item['public_issue']['instance_id'],arm) for item in bundle['issues'] for arm in ('baseline','differential')}
    if set(lookup)!=expected:raise ValueError('incomplete repository results')
    groups={}
    for item in bundle['issues']:
        issue=item['public_issue'];group=groups.setdefault(issue['repo'],{'issues':0,
            'successes':{'baseline':0,'differential':0},'paired_comparison':{'both':0,'baseline_only':0,'paired_only':0,'neither':0}})
        group['issues']+=1;b=lookup[issue['instance_id'],'baseline'];p=lookup[issue['instance_id'],'differential']
        group['successes']['baseline']+=b;group['successes']['differential']+=p
        group['paired_comparison']['both' if b and p else 'baseline_only' if b else 'paired_only' if p else 'neither']+=1
    return groups


def audit_run(data):
    return audit_reviewed_run(data,accepted=data['status']=='accepted_on_buggy_revision')


def audit_bound_run(data,item,arm,bundle):
    prefix='target' if arm=='baseline' else 'pair'
    if data.get('max_revisions')!=MAX_REVISIONS:raise ValueError('candidate revision allowance changed')
    if data['public_issue']!=item['public_issue'] or data['configuration']!=arm \
            or data['buggy_source_context']!=item['source_context'] \
            or data['model_config']!=bundle['model_config'] or data['limits']!=bundle['limits'] \
            or data['generation_instructions']!=bundle['prompts'][prefix+'_generation'] \
            or data['revision_instructions']!=bundle['prompts'][prefix+'_revision']:
        raise ValueError('saved run differs from frozen final arm inputs')
    return audit_run(data)


def validate_cached_result(result,expected):
    if any(result.get(k)!=v for k,v in expected.items()):raise ValueError('result binding changed')
    execution=result.get('fixed_execution')
    if expected['accepted']:
        parsed=_audited_execution(execution,'target')
        success=parsed.outcome.value=='passed' and parsed.exit_code==0
    else:
        if execution is not None:raise ValueError('rejected arm has an unexpected fixed result')
        success=False
    if result.get('success') is not success:raise ValueError('saved final success differs from execution')


def audit_paid_runs(bundle,*,require_complete):
    """Bind saved model outputs to original provider replies and settled receipts."""
    ledger=_study_ledger(bundle)
    state=ledger.state()
    if state.pending_id is not None:raise RuntimeError('uncertain final charge')
    events=[json.loads(line) for line in ledger.path.read_text().splitlines()] if ledger.path.exists() else []
    settlements={e['request_id']:e for e in events if e['kind']=='settle'}
    receipts={(e['issue_id'],e['request_sha256'],settlements[e['request_id']]['response_id']):e['request_id']
        for e in events if e['kind']=='reserve' and e['request_id'] in settlements}
    seen=set();count=0
    for item,arm in order(bundle):
        path=run_path(item,arm)
        if not path.exists():
            if require_complete:raise ValueError('final generation is incomplete')
            continue
        data=json.loads(path.read_bytes());audit_bound_run(data,item,arm,bundle)
        for event in data['attempts']:
            saved=event['analysis'];key=(item['public_issue']['instance_id'],event['request_sha256'],saved['response_id'])
            request_id=receipts[key]
            if request_id in seen:raise ValueError('one paid response used for multiple final events')
            seen.add(request_id)
            archive=DIRECTORY/'request_records'
            request=json.loads((archive/f'{request_id}.request.json').read_bytes())
            response=json.loads((archive/f'{request_id}.response.json').read_bytes())
            if request['payload']!=event['request'] or request['request_sha256']!=event['request_sha256'] \
                    or response['request_sha256']!=event['request_sha256']:raise ValueError('provider archive binding differs')
            if event['kind']=='generation':
                rebuilt=analyze_response(response['response'],CONFIG,candidate_kind='target' if arm=='baseline' else 'pair_joint')
                if any(saved.get(k)!=rebuilt.get(k) for k in set(saved)|set(rebuilt) if k not in {'validation','error'}):
                    raise ValueError('raw generation does not reconstruct saved output')
            else:
                source=data['attempts'][event['source_attempt']-1]
                target=_audited_execution(source['execution'] if arm=='baseline' else source['observation']['target'],'target')
                control=None if arm=='baseline' else _audited_execution(source['observation']['control'],'control')
                evidence=build_review_evidence(PublicIssueContext(**item['public_issue']),source['analysis']['candidate'],target,
                    control=control,proposal=source['analysis'].get('pair_edit_proposal'),review_profile='v37')
                if sha256(evidence_bytes(evidence)).hexdigest()!=event['evidence_sha256'] \
                        or analyze_alignment_response(response['response'],CONFIG,evidence,saved['candidate'],review_profile='v37')!=saved:
                    raise ValueError('raw final review/evidence differs')
            count+=1
    if count!=state.calls:raise RuntimeError('final ledger contains an unattributed paid request; never resample it')
    return {'raw_responses_replayed':count,'ledger_calls':state.calls,'estimated_cost_usd':state.cost_usd,'pending_id':None}


def generate(bundle):
    ledger=_study_ledger(bundle)
    state=ledger.state()
    if state.pending_id is not None:raise RuntimeError('uncertain final API charge; reconcile independently before resuming')
    audit_paid_runs(bundle,require_complete=False)
    missing=[(item,arm) for item,arm in order(bundle) if not run_path(item,arm).exists()]
    # Refuse to resample any interrupted paid request without a saved run.
    events=[json.loads(line) for line in ledger.path.read_text().splitlines()] if ledger.path.exists() else []
    attributed=set()
    for item,arm in order(bundle):
        path=run_path(item,arm)
        if path.exists():
            data=json.loads(path.read_bytes());audit_bound_run(data,item,arm,bundle)
            attributed.update(e['analysis']['response_id'] for e in data['attempts'])
    settled={e['request_id']:e for e in events if e['kind']=='settle'}
    if any(e['request_id'] not in settled or settled[e['request_id']]['response_id'] not in attributed for e in events if e['kind']=='reserve'):
        raise RuntimeError('paid final request lacks an attributed run; recover the exact response, never resample')
    for item,arm in missing:
        if not inspect_local_image(item['image_id']).get('ok'):
            raise RuntimeError('a frozen final image is unavailable; no model request was sent')
    if missing and ledger.max_cost_usd-state.cost_usd+1e-9<LIMITS.max_cost_usd:
        raise RuntimeError('Overall study allowance cannot cover a complete remaining arm; no request sent')
    key=_private_key(ROOT/'.env') if missing else None
    for item,arm in missing:
        state=ledger.state()
        if ledger.max_cost_usd-state.cost_usd+1e-9<LIMITS.max_cost_usd:
            raise RuntimeError('Overall study allowance cannot cover a complete remaining arm; stopped between arms. No per-issue budget was used. Preserve partial records.')
        load_bundle()
        issue=PublicIssueContext(**item['public_issue']);plan=ContainerPlan(item['image_id'])
        sender=DurableSender(ledger,issue.instance_id,CONFIG,key,archive_requests=True)
        prefix='target' if arm=='baseline' else 'pair'
        schema=json.loads((ROOT/f"schemas/{'target' if arm=='baseline' else 'pair_joint'}_candidate.schema.json").read_bytes())
        function=run_baseline_with_callbacks if arm=='baseline' else run_issue_with_callbacks
        def execute_pair(candidate,number):
            return PairObservation(issue.instance_id,number,run_member(issue.repo,plan,candidate.target_test,issue.base_commit),
                run_member(issue.repo,plan,candidate.control_test,issue.base_commit,'control'))
        kwargs={'execute_target':lambda source,number:run_member(issue.repo,plan,source,issue.base_commit)} if arm=='baseline' else {'execute_pair':execute_pair}
        print(json.dumps({'generating':issue.instance_id,'arm':arm}),flush=True)
        run=function(issue,bundle['prompts'][prefix+'_generation'],bundle['prompts'][prefix+'_revision'],schema,CONFIG,LIMITS,
            send_request=sender,source_context=item['source_context'],validation_profile='v37',**kwargs)
        data=_jsonable(run.to_dict());audit_bound_run(data,item,arm,bundle);save(run_path(item,arm),data)
    audit_paid_runs(bundle,require_complete=True)
    barrier={'frozen_inputs_sha256':digest(BUNDLE),'runs':{p.relative_to(DIRECTORY).as_posix():digest(p)
        for item,arm in order(bundle) for p in [run_path(item,arm)]}}
    path=DIRECTORY/'generation-complete.json'
    if path.exists() and json.loads(path.read_bytes())!=barrier:raise ValueError('generation barrier changed')
    save(path,barrier)


def evaluate(bundle):
    integrity=audit_paid_runs(bundle,require_complete=True)
    barrier=json.loads((DIRECTORY/'generation-complete.json').read_bytes())
    if barrier['frozen_inputs_sha256']!=digest(BUNDLE) or len(barrier['runs'])!=200:raise ValueError('all-generation barrier missing')
    metadata={row['instance_id']:row for row in json.loads(METADATA.read_bytes())};rows=[]
    for item,arm in order(bundle):
        path=run_path(item,arm);relative=path.relative_to(DIRECTORY).as_posix()
        if digest(path)!=barrier['runs'][relative]:raise ValueError('generation source changed')
        data=json.loads(path.read_bytes());audited=audit_bound_run(data,item,arm,bundle);ident=item['public_issue']['instance_id']
        output=DIRECTORY/'results'/f'{ident}-{arm}.json'
        print(json.dumps({'evaluating':ident,'arm':arm,'completed':len(rows),'total':200}),flush=True)
        if output.exists():
            result=json.loads(output.read_bytes())
            expected={'instance_id':ident,'arm':arm,'source_run_sha256':digest(path),
                'frozen_inputs_sha256':digest(BUNDLE),'image_id':item['image_id'],
                'base_commit':item['public_issue']['base_commit'],'fixed_patch_sha256':item['production_patch_sha256'],
                'accepted':audited.generation_accepted}
            validate_cached_result(result,expected)
        else:
            result={'instance_id':ident,'arm':arm,'source_run_sha256':digest(path),'accepted':audited.generation_accepted,
                'frozen_inputs_sha256':digest(BUNDLE),'image_id':item['image_id'],
                'base_commit':item['public_issue']['base_commit'],'fixed_patch_sha256':item['production_patch_sha256'],
                'fixed_execution':None,'success':False}
            if audited.generation_accepted:
                source=final_generation_attempt(data)['analysis']['candidate']['target_test'];patch=metadata[ident]['patch']
                execution=run_member(item['public_issue']['repo'],ContainerPlan(item['image_id']),source,item['public_issue']['base_commit'],
                    fixed_patch=patch,fixed_patch_sha256=item['production_patch_sha256'])
                result.update(fixed_execution=_jsonable(asdict(execution)),success=execution.outcome.value=='passed' and execution.exit_code==0)
            save(output,result)
        rows.append(result)
        if result['success']:
            target=final_generation_attempt(data)['analysis']['candidate']['target_test'].encode('utf-8')
            export=DIRECTORY/'exports'/ident/arm/'test_generated.py'
            export.parent.mkdir(parents=True,exist_ok=True)
            if export.exists() and export.read_bytes()!=target:raise ValueError('exported final target differs')
            if not export.exists():export.write_bytes(target)
    by_id={item['public_issue']['instance_id']:{a:next(r for r in rows if r['instance_id']==item['public_issue']['instance_id'] and r['arm']==a)['success']
        for a in ('baseline','differential')} for item in bundle['issues']}
    comparison={'both':sum(r['baseline'] and r['differential'] for r in by_id.values()),
        'baseline_only':sum(r['baseline'] and not r['differential'] for r in by_id.values()),
        'paired_only':sum(not r['baseline'] and r['differential'] for r in by_id.values()),
        'neither':sum(not r['baseline'] and not r['differential'] for r in by_id.values())}
    metrics={}
    for arm in ('baseline','differential'):
        runs=[json.loads(run_path(item,arm).read_bytes()) for item in bundle['issues']]
        results=[r for r in rows if r['arm']==arm]
        executions=[(e.get('execution') if arm=='baseline' else e.get('observation',{}).get('target'))
            for run in runs for e in run['attempts'] if e['kind']=='generation']
        executions=[e for e in executions if e is not None]
        controls=[e['observation']['control']['outcome'] for run in runs for e in run['attempts'] if 'observation' in e] if arm=='differential' else []
        metrics[arm]={'accepted':sum(r['accepted'] for r in results),
            'fixed_still_fails':sum((r['fixed_execution'] or {}).get('outcome')=='failed' for r in results),
            'fixed_unresolved':sum(r['accepted'] and (r['fixed_execution'] or {}).get('outcome') not in {'passed','failed'} for r in results),
            'model_calls':sum(run['usage']['calls'] for run in runs),
            'input_tokens':sum(run['usage']['input_tokens'] for run in runs),'output_tokens':sum(run['usage']['output_tokens'] for run in runs),
            'estimated_cost_usd':sum(run['usage']['cost_usd'] for run in runs),
            'generation_calls':sum(e['kind']=='generation' for run in runs for e in run['attempts']),
            'review_calls':sum(e['kind']=='alignment_review' for run in runs for e in run['attempts']),
            'model_latency_seconds':sum(e['model_latency_seconds'] for run in runs for e in run['attempts']),
            'target_test_runtime_seconds':sum(e['duration_seconds'] for e in executions),
            'control_test_runtime_seconds':sum(e['observation']['control']['duration_seconds'] for run in runs for e in run['attempts'] if 'observation' in e),
            'fixed_test_runtime_seconds':sum((r['fixed_execution'] or {}).get('duration_seconds',0) for r in results),
            'issues_with_executable_target':sum(any((e.get('execution') if arm=='baseline' else e.get('observation',{}).get('target',{})).get('outcome') in {'passed','failed'}
                for e in run['attempts'] if e['kind']=='generation' and (e.get('execution') if arm=='baseline' else e.get('observation',{}).get('target'))) for run in runs),
            'target_execution_outcomes':dict(Counter(e['outcome'] for e in executions)),
            'control_execution_outcomes':dict(Counter(controls)),
            'stop_reasons':dict(Counter(run['status'] for run in runs)),
            'event_states':dict(Counter(e['state'] for run in runs for e in run['attempts']))}
    save(DIRECTORY/'summary.json',{'study_id':bundle['study_id'],'issues_per_arm':100,'integrity':integrity,
        'successes':{a:sum(r['success'] for r in rows if r['arm']==a) for a in ('baseline','differential')},
        'stopping_policy':bundle['stopping_policy'],'analysis_label':bundle['analysis_label'],'study_spend_cap_usd':bundle['study_spend_cap_usd'],'paired_comparison':comparison,'by_repository':repository_comparison(bundle,rows),'metrics':metrics,'rows':rows,'independent_quality_review':'not_supplied',
        'control_applicability':'Observed passing/reviewed controls only; failure to generate a control does not prove an issue admits none.'})


def main():
    parser=argparse.ArgumentParser(description='Revision-limited follow-up: initial candidate plus three revisions; original results preserved.')
    parser.add_argument('phase',choices=['preview','freeze','generate','evaluate','run'])
    parser.add_argument('--provider-limit-confirmed',action='store_true')
    args=parser.parse_args();DIRECTORY.mkdir(parents=True,exist_ok=True)
    if args.phase=='freeze':freeze();return
    if args.phase=='preview':
        prepared=BUNDLE.exists() and (DIRECTORY/'ready.json').exists()
        bundle=load_bundle() if prepared else None
        print(json.dumps({'prepared':prepared,'target_issues':100,'arms':200,'stopping_policy':stopping_policy(),
            'study_spend_cap_usd':bundle['study_spend_cap_usd'] if bundle else None,
            'maximum_algorithm_cost_usd':200*LIMITS.max_cost_usd,'new_api_requests_sent':0}));return
    bundle=load_bundle()
    if not (DIRECTORY/'ready.json').exists():raise ValueError('finish follow-up freezing first')
    if args.phase in {'generate','run'} and not args.provider_limit_confirmed:parser.error('paid generation requires provider-limit confirmation')
    lock=DIRECTORY/'execution.lock';handle=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    try:
        if args.phase in {'generate','run'}:generate(bundle)
        if args.phase in {'evaluate','run'}:evaluate(bundle)
    finally:os.close(handle);lock.unlink()



if __name__=='__main__':main()
