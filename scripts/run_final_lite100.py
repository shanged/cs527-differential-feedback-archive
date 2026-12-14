"""Freeze/preview the held-out multi-repository Lite evaluation, or execute explicitly requested phases.

Preparation never calls a model. Separate final ledger, first-run-only selection,
strict reviewed V37 acceptance, and an all-generation barrier preserve the study.
"""
import argparse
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
from differential_feedback.baseline import run_baseline_with_callbacks
from differential_feedback.workflow import run_issue_with_callbacks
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

BUNDLE=DIRECTORY/'frozen-inputs.json'
CONFIG=OneShotConfig('gpt-5.6-luna',60000,4000,.025,.25,1.2)
LIMITS=BudgetLimits(4,60000,16000,.05)


def prompts():
    prefix=('The public_issue.repo identifies the Python library under test. pytest is the test framework. '
        'Exercise that library using its public API and the issue-supported invariant. '
        'Use Python 3.7-compatible syntax and installed dependencies. Execution is isolated Linux/offline; '
        'graphics use the headless Agg backend. Both approaches have identical context and resource limits. '
        'Use direct library APIs unless the issue requires CLI behavior or crash isolation. '
        'Guidance about pytest CLI, INI, JUnit or child test programs applies only to issues involving those features.\n\n')
    result={f'{arm}_{phase}':prefix+(ROOT/f'prompts/{arm}_{phase}_issue_only_v37.txt').read_text(encoding='utf-8')
        for arm in ('target','pair') for phase in ('generation','revision')}
    # Preserve archived V37 files, but remove a legacy unconditional child-test
    # instruction that contradicts V37's direct-API joint-revision contract.
    old='Keep pytest/_pytest imports and crash-prone objects INSIDE the named child test program, not outer locals. Write it to a temporary file and invoke sys.executable -m pytest without a shell.'
    if result['pair_revision'].count(old)!=1:raise ValueError('legacy execution guidance marker changed')
    result['pair_revision']=result['pair_revision'].replace(old,
        'For a direct library API test, import the library inside the outer test function. '
        'If a child pytest process is needed, write a named test program to a temporary file and invoke '
        'sys.executable -m pytest without a shell; keep its imports and crash-prone objects inside that child.')
    return result


def code_hashes():
    paths=list((ROOT/'src/differential_feedback').glob('*.py'))+[
        ROOT/'scripts/run_final_lite100.py',ROOT/'scripts/prepare_final_lite100.py',
        ROOT/'scripts/prepare_final_sympy.py',ROOT/'scripts/run_v2_arm.py',
        ROOT/'schemas/target_candidate.schema.json',ROOT/'schemas/pair_joint_candidate.schema.json']
    return {p.relative_to(ROOT).as_posix():digest(p) for p in sorted(paths)}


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
        if dest.exists() and dest.read_bytes()!=source.read_bytes():raise ValueError('archived final source differs')
        if not dest.exists():dest.write_bytes(source.read_bytes())
    save(DIRECTORY/'ready.json',{'environment_cohort_ready':True,'ready_for_paid_final_evaluation':False,'budget_increase_required':True,'authorized_final_usd':5,'issues':100,'arms':200,
        'frozen_inputs_sha256':digest(BUNDLE),'maximum_calls':800,'maximum_cost_usd':10,'api_requests_sent':0})


def freeze_issue_context(selected,rows):
    item,report,path=selected;row=rows[item['instance_id']]
    public={k:row[k] for k in ('instance_id','repo','base_commit','problem_statement')}
    context_path=DIRECTORY/'contexts'/f"{item['instance_id']}.json"
    if context_path.exists():context=json.loads(context_path.read_bytes())
    else:
        context=retrieve_buggy_source_context(ContainerPlan(report['image_id']),PublicIssueContext(**public),
            validation_profile='v37',corpus_limit_bytes=60_000_000)
        save(context_path,context)
    if context.get('base_commit')!=item['base_commit']:raise ValueError('source context commit differs')
    validate_source_context(context,PublicIssueContext(**public))
    print(json.dumps({'frozen_context':item['instance_id']}),flush=True)
    return {'public_issue':public,'image_id':report['image_id'],'environment_sha256':digest(path),
        'production_patch_sha256':report['production_patch_sha256'],'source_context':context}


def freeze():
    declaration,rows=declare()
    if BUNDLE.exists():
        finish_freeze(load_bundle());print('Final inputs already frozen; no model calls.');return
    if any((DIRECTORY/'generation').glob('*.json')):raise ValueError('generation already exists; cannot freeze afterwards')
    chosen=selected_environments(declaration)
    # Completion order never changes the declared cohort order or arm context.
    with ThreadPoolExecutor(max_workers=2) as pool:
        issues=list(pool.map(lambda selected:freeze_issue_context(selected,rows),chosen))
    bundle={'version':1,'study_id':'final_lite_mixed_100','validation_profile':'v37','adapter':'multi_repository_standalone_v1',
        'selection_sha256':digest(SELECTION),'metadata_sha256':digest(METADATA),'implementation_sha256':code_hashes(),
        'model_config':asdict(CONFIG),'limits':asdict(LIMITS),'prompts':prompts(),'issues':issues,
        'retrieval':{'profile':'v37','corpus_limit_bytes':60000000,'maximum_files':3,'maximum_snippet_bytes':1800},
        'maximum_calls':800,'maximum_cost_usd':10,'api_requests_sent':0}
    save(BUNDLE,bundle)
    finish_freeze(bundle)


def load_bundle():
    bundle=json.loads(BUNDLE.read_bytes())
    if bundle['selection_sha256']!=digest(SELECTION) or bundle['metadata_sha256']!=digest(METADATA) \
            or bundle['implementation_sha256']!=code_hashes() or bundle['prompts']!=prompts():
        raise ValueError('frozen final inputs changed; do not start/resume generation')
    if len(bundle['issues'])!=100 or bundle['model_config']!=asdict(CONFIG) or bundle['limits']!=asdict(LIMITS):
        raise ValueError('final cohort or budget differs')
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
    return (accepted_run_to_issue_result if data['status']=='accepted_on_buggy_revision' else rejected_run_to_issue_result)(data)


def audit_bound_run(data,item,arm,bundle):
    prefix='target' if arm=='baseline' else 'pair'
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
    ledger=SpendLedger(DIRECTORY/'ledger.jsonl',max_calls=800,max_cost_usd=10)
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
    ledger=SpendLedger(DIRECTORY/'ledger.jsonl',max_calls=800,max_cost_usd=10)
    state=ledger.state()
    if state.pending_id is not None:raise RuntimeError('uncertain final API charge; reconcile independently before resuming')
    audit_paid_runs(bundle,require_complete=False)
    missing=[(item,arm) for item,arm in order(bundle) if not run_path(item,arm).exists()]
    if 800-state.calls<len(missing)*4 or 10-state.cost_usd<len(missing)*.05:raise ValueError('cannot reserve remaining worst-case final budgets')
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
    key=_private_key(ROOT/'.env') if missing else None
    for item,arm in missing:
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
        'paired_comparison':comparison,'by_repository':repository_comparison(bundle,rows),'metrics':metrics,'rows':rows,'independent_quality_review':'not_supplied',
        'control_applicability':'Observed passing/reviewed controls only; failure to generate a control does not prove an issue admits none.'})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['preview','freeze','generate','evaluate'])
    parser.add_argument('--provider-limit-confirmed',action='store_true')
    parser.add_argument('--final-budget-usd',type=int,choices=[5,10],default=5)
    args=parser.parse_args()
    DIRECTORY.mkdir(parents=True,exist_ok=True)
    if args.phase=='freeze':freeze();return
    if args.phase=='preview':
        ready=(DIRECTORY/'ready.json').exists()
        if ready:load_bundle()
        print(json.dumps({'prepared':ready,'ready_for_paid_final_evaluation':ready and args.final_budget_usd>=10,'budget_increase_required':args.final_budget_usd<10,'target_issues':100,'arms':200,'maximum_api_cost_usd':10,'api_requests_sent':0}));return
    bundle=load_bundle()
    if not (DIRECTORY/'ready.json').exists():raise ValueError('finish input freezing before final execution')
    if args.phase=='generate' and args.final_budget_usd<10:
        parser.error('100 matched issues require a declared $10 worst-case final ceiling; the current $5 allowance is unchanged and no API request was sent')
    if args.phase=='generate' and not args.provider_limit_confirmed:parser.error('paid generation requires provider-limit confirmation')
    lock=DIRECTORY/'execution.lock'
    handle=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    try:(generate if args.phase=='generate' else evaluate)(bundle)
    finally:
        os.close(handle);lock.unlink()


if __name__=='__main__':main()
