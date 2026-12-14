"""Frozen development validation of control-only repair on all thirteen targets."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from differential_feedback.approved_issues import load_approved_issue
from differential_feedback.budget import BudgetLimits
from differential_feedback.container_executor import run_pair_in_container,run_fixed_target_in_container
from differential_feedback.container_plan import ContainerPlan
from differential_feedback.control_repair_workflow import run_control_repair,replay_control_repair
from differential_feedback.control_sites import catalog,repair_schema
from differential_feedback.dataset import PublicIssueContext,benchmark_metadata_path
from differential_feedback.fixed_verification import load_fixed_patch,verify_fixed_binding
from differential_feedback.live_guard import paid_generation_lock
from differential_feedback.openai_generation import OneShotConfig
from differential_feedback.spend_ledger import SpendLedger,DurableSender
from differential_feedback.reviewed_workflow import _jsonable
from run_v2_arm import _private_key

D=ROOT/'runs/validation/control-repair-v1-r2'
READ=lambda p:json.loads(p.read_bytes())
SHA=lambda p:sha256(p.read_bytes()).hexdigest()
CONFIG=OneShotConfig('gpt-5.6-luna',60000,4000,.025,.25,1.2)
LIMITS=BudgetLimits(4,120000,16000,.05)


def save(path,data):
    raw=(json.dumps(_jsonable(data),ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
    path.parent.mkdir(exist_ok=True,parents=True)
    if path.exists():
        assert path.read_bytes()==raw;return
    with path.open('xb') as h:h.write(raw)


def code_hashes():
    paths=[*sorted((ROOT/'src/differential_feedback').glob('*.py')),Path(__file__)]
    return {p.relative_to(ROOT).as_posix():SHA(p) for p in paths}


def freeze():
    assert not (D/'inputs.json').exists()
    previous=ROOT/'runs/validation/final-feedback-diagnostic-r2'
    old=READ(previous/'inputs.json');generation=READ(previous/'generation-summary.json');rows=[]
    for ident in old['issues']:
        row=next(x for x in generation['rows'] if x['issue_id']==ident and x['arm']=='target_only')
        path=ROOT/row['final_artifact'];assert SHA(path)==row['final_sha256'];event=READ(path)
        source=event['analysis']['candidate']['target_test'];menu=catalog(source)
        if menu:repair_schema(source)
        approved=load_approved_issue(ROOT/'config/approved_issues.json',ident)
        rows.append({'instance_id':ident,'parent_artifact':row['final_artifact'],'parent_sha256':row['final_sha256'],
            'target_test':source,'target_sha256':sha256(source.encode()).hexdigest(),'public_issue':old['public_issues'][ident],
            'source_context':old['source_contexts'][ident],'capabilities':old['capabilities'][ident],
            'approved':asdict(approved),'metadata_sha256':SHA(benchmark_metadata_path(ROOT,ident))})
    assert len(rows)==13
    save(D/'inputs.json',{'version':1,'purpose':'Development functionality testing, not a matched baseline comparison or unseen evaluation.',
        'selection':'All thirteen prior target_only final drafts, regardless of fixed outcomes; target bytes never change.',
        'limits':asdict(LIMITS),'config':asdict(CONFIG),'maximum_new_calls':52,'maximum_cost_usd':.65,
        'implementation_sha256':code_hashes(),'rows':rows,
        'acceptance':'Fresh target fail/control pass plus grounded target-and-control review. No target-only fallback.',
        'fixed':'Only after every control repair finishes and raw replay passes; evaluate all strictly accepted targets, not best-of candidates.'})
    save(D/'freeze.json',{'inputs_sha256':SHA(D/'inputs.json'),'api_requests_sent':0})
    print(json.dumps({'issues':13,'maximum_new_calls':52,'maximum_cost_usd':.65,'api_requests_sent':0}))


def inputs():
    data=READ(D/'inputs.json');assert SHA(D/'inputs.json')==READ(D/'freeze.json')['inputs_sha256']
    assert data['implementation_sha256']==code_hashes()
    for row in data['rows']:
        assert SHA(ROOT/row['parent_artifact'])==row['parent_sha256']
        assert SHA(benchmark_metadata_path(ROOT,row['instance_id']))==row['metadata_sha256']
        assert asdict(load_approved_issue(ROOT/'config/approved_issues.json',row['instance_id']))==row['approved']
    return data


def run(data):
    assert not (D/'started.json').exists(),'already started; do not resample an interrupted run'
    with paid_generation_lock(ROOT/'runs/generation/batch.lock',None):
        ledger=SpendLedger(ROOT/'runs/generation/ledger.jsonl',max_calls=1000,max_cost_usd=5)
        before=ledger.state();assert before.pending_id is None and before.calls+52<=1000 and before.cost_usd+.65<=5
        save(D/'started.json',{'inputs_sha256':SHA(D/'inputs.json'),'ledger_before':vars(before)})
        key=_private_key(ROOT/'.env');rows=[]
        for row in data['rows']:
            ident=row['instance_id'];approved=load_approved_issue(ROOT/'config/approved_issues.json',ident)
            result=run_control_repair(PublicIssueContext(**row['public_issue']),row['target_test'],CONFIG,LIMITS,
                send_request=DurableSender(ledger,ident,CONFIG,key,archive_requests=True),
                execute_pair=lambda pair,number:run_pair_in_container(ContainerPlan(approved.image_id),pair,ident,number,approved.base_commit,evidence_profile='v13'),
                source_context=row['source_context'],capabilities=row['capabilities'])
            assert result['target_test']==row['target_test'] and result['target_sha256']==row['target_sha256']
            result.update(base_commit=approved.base_commit,image_id=approved.image_id)
            path=D/'runs'/f'{ident}.json';save(path,result)
            rows.append({'instance_id':ident,'status':result['status'],'usage':result['usage'],
                         'artifact':path.relative_to(ROOT).as_posix(),'sha256':SHA(path)})
            print(json.dumps(rows[-1]),flush=True)
        after=ledger.state();assert after.pending_id is None
        save(D/'generation-summary.json',{'rows':rows,'ledger_before':vars(before),'ledger_after':vars(after),
            'new_calls':after.calls-before.calls,'new_cost_usd':after.cost_usd-before.cost_usd})


def audit(data):
    summary=READ(D/'generation-summary.json');assert len(summary['rows'])==13
    receipts={}
    for p in (ROOT/'runs/generation/request_records').glob('*.response.json'):
        item=READ(p);response=item.get('response')
        if isinstance(response,dict):receipts[response['id']]=(p,item)
    ledger=SpendLedger(ROOT/'runs/generation/ledger.jsonl',max_calls=1000,max_cost_usd=5)
    assert ledger.state().pending_id is None
    count=0;seen=set()
    for row in summary['rows']:
        path=ROOT/row['artifact'];assert SHA(path)==row['sha256'];record=READ(path)
        def read_response(event):
            nonlocal count
            ident=event['analysis']['response_id'];assert ident not in seen;seen.add(ident)
            p,item=receipts[ident];request=READ(p.with_name(item['request_id']+'.request.json'))
            assert request['payload']==event['request'] and request['request_sha256']==item['request_sha256']==event['request_sha256']
            assert request['issue_id']==item['issue_id']==row['instance_id']
            u=item['response']['usage'];cost=(u['input_tokens']*.25+u['output_tokens']*1.2)/1000000
            assert ledger.has_settled_response(row['instance_id'],event['request_sha256'],ident,cost)
            count+=1;return item['response']
        replay_control_repair(record,read_response)
    assert count==summary['new_calls']
    save(D/'raw-audit.json',{'generation_summary_sha256':SHA(D/'generation-summary.json'),'raw_responses_replayed':count,
                           'targets_unchanged':True,'settlements_verified':True,'api_requests_sent':0})
    print(json.dumps({'raw_responses_replayed':count,'targets_unchanged':True}))


def fixed(data):
    summary=READ(D/'generation-summary.json');assert READ(D/'raw-audit.json')['generation_summary_sha256']==SHA(D/'generation-summary.json')
    accepted=[row for row in summary['rows'] if row['status']=='accepted_on_buggy_revision']
    save(D/'fixed-started.json',{'generation_summary_sha256':SHA(D/'generation-summary.json'),'accepted':accepted,'api_requests_sent':0})
    rows=[]
    for row in summary['rows']:
        result={**row,'fixed_outcome':None,'success':False}
        if row in accepted:
            record=READ(ROOT/row['artifact']);approved=load_approved_issue(ROOT/'config/approved_issues.json',row['instance_id'])
            path=D/'fixed'/f"{row['instance_id']}.json"
            if not path.exists():
                patch_hash=verify_fixed_binding(approved);patch=load_fixed_patch(benchmark_metadata_path(ROOT,approved.instance_id),approved)
                execution=run_fixed_target_in_container(ContainerPlan(approved.image_id),record['target_test'],approved.base_commit,patch,patch_hash,evidence_profile='v13')
                save(path,{'target_sha256':record['target_sha256'],'fixed_patch_sha256':patch_hash,'execution':asdict(execution)})
            tested=READ(path);result['fixed_outcome']=tested['execution']['outcome'];result['success']=result['fixed_outcome']=='passed' and tested['execution']['exit_code']==0
        rows.append(result)
    save(D/'fixed-summary.json',{'rows':rows,'api_requests_sent':0})
    print(json.dumps({'strictly_accepted':len(accepted),'fixed_passing':sum(x['success'] for x in rows),'denominator':13}))


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('phase',choices=['freeze','run','audit','fixed'])
    parser.add_argument('--live',action='store_true');parser.add_argument('--provider-limit-confirmed',action='store_true');args=parser.parse_args()
    if args.phase=='freeze':freeze();return
    data=inputs()
    if args.phase=='run':
        if not(args.live and args.provider_limit_confirmed):parser.error('paid mode requires both live and provider-limit-confirmed')
        run(data)
    elif args.phase=='audit':audit(data)
    else:fixed(data)


if __name__=='__main__':main()
