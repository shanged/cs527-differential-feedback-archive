"""Preview or repair a control for an approved issue and a frozen target file."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from uuid import uuid4
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from differential_feedback.approved_issues import load_approved_issue
from differential_feedback.budget import BudgetLimits
from differential_feedback.container_executor import run_member_in_container,run_pair_in_container
from differential_feedback.container_plan import ContainerPlan
from differential_feedback.control_sites import catalog,repair_schema
from differential_feedback.control_repair_workflow import run_control_repair
from differential_feedback.dataset import benchmark_metadata_path,load_public_issue_context
from differential_feedback.live_guard import paid_generation_lock
from differential_feedback.models import Outcome
from differential_feedback.openai_generation import OneShotConfig
from differential_feedback.spend_ledger import SpendLedger,DurableSender
from differential_feedback.source_context import retrieve_buggy_source_context
from run_v2_arm import _private_key


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('instance_id');parser.add_argument('--target',type=Path,required=True)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--live',action='store_true');parser.add_argument('--provider-limit-confirmed',action='store_true')
    args=parser.parse_args()
    if args.live!=args.provider_limit_confirmed:parser.error('paid mode requires --live --provider-limit-confirmed')
    if args.target.is_symlink() or not args.target.is_file() or args.target.stat().st_size>80000:parser.error('target must be a small regular UTF-8 file')
    source=args.target.read_bytes().decode('utf-8');approved=load_approved_issue(ROOT/'config/approved_issues.json',args.instance_id)
    issue=load_public_issue_context(benchmark_metadata_path(ROOT,args.instance_id),args.instance_id)
    menu=catalog(source,path_inputs=True)
    preview={'instance_id':args.instance_id,'target_sha256':sha256(source.encode()).hexdigest(),
             'control_sites':menu,'schema':repair_schema(source,path_inputs=True) if menu else None,'maximum_calls':4,'arm_cap_usd':.05,'api_requests_sent':0}
    if not args.live:print(json.dumps(preview,indent=2));return
    if not menu:print(json.dumps({'status':'target_refactor_required','api_requests_sent':0}));return
    output=(args.output or ROOT/'runs/control-repairs'/f'{args.instance_id}-{uuid4().hex}').resolve()
    if not output.is_relative_to(ROOT) or output.exists():parser.error('output must be a new directory inside this project; existing runs cannot be resampled')
    config=OneShotConfig('gpt-5.6-luna',60000,4000,.025,.25,1.2);limits=BudgetLimits(4,120000,16000,.05)
    with paid_generation_lock(ROOT/'runs/generation/batch.lock',None):
        ledger=SpendLedger(ROOT/'runs/generation/ledger.jsonl',max_calls=1000,max_cost_usd=5)
        state=ledger.state()
        if state.pending_id is not None or state.calls+4>1000 or state.cost_usd+.05>5:parser.error('development spend guard blocks this run')
        plan=ContainerPlan(approved.image_id)
        preflight=run_member_in_container(plan,source,approved.base_commit,'target',evidence_profile='v13')
        if preflight.outcome is not Outcome.FAILED or preflight.exit_code!=1:parser.error('frozen target must demonstrate an ordinary buggy failure before paid repair')
        context=retrieve_buggy_source_context(plan,issue,validation_profile='v36')
        output.mkdir(parents=True,exist_ok=False)
        frozen={**preview,'issue':issue.to_dict(),'source_context':context,'image_id':approved.image_id,'base_commit':approved.base_commit,
                'model_config':asdict(config),'limits':asdict(limits),'ledger_before':vars(state),'target_test':source}
        (output/'prepared.json').write_text(json.dumps(frozen,indent=2),encoding='utf-8')
        sender=DurableSender(ledger,args.instance_id,config,_private_key(ROOT/'.env'),archive_requests=True)
        result=run_control_repair(issue,source,config,limits,send_request=sender,
            execute_pair=lambda pair,number:run_pair_in_container(plan,pair,args.instance_id,number,approved.base_commit,evidence_profile='v13'),source_context=context)
        result.update(image_id=approved.image_id,base_commit=approved.base_commit,prepared_sha256=sha256((output/'prepared.json').read_bytes()).hexdigest())
        raw=(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode();(output/'run.json').write_bytes(raw)
        (output/'run.sha256').write_text(sha256(raw).hexdigest()+'\n')
        if result['status']=='accepted_on_buggy_revision':(output/'target.py').write_bytes(source.encode('utf-8'))
        print(json.dumps({'status':result['status'],'usage':result['usage'],'artifact':str(output/'run.json')}))


if __name__=='__main__':main()
