"""Post-generation, zero-API final-target diagnostic; never changes study scores."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from differential_feedback.approved_issues import load_approved_issue
from differential_feedback.candidate import parse_target_candidate_object
from differential_feedback.container_executor import run_member_in_container,run_fixed_target_in_container
from differential_feedback.container_plan import ContainerPlan
from differential_feedback.dataset import benchmark_metadata_path
from differential_feedback.feedback_diagnostic import primary_success
from differential_feedback.fixed_verification import load_fixed_patch,verify_fixed_binding
from differential_feedback.quality_policy import validate_target_v29
from differential_feedback.reviewed_workflow import _jsonable
from differential_feedback.run_records import accepted_run_to_issue_result,rejected_run_to_issue_result
from differential_feedback.study_collection import collect_study


def final_target(run):
    """Final generation only; a later rejection never selects an earlier success."""
    events=[e for e in run['attempts'] if e.get('kind')=='generation']
    if not events:return None
    event=events[-1]
    candidate=event.get('analysis',{}).get('candidate')
    return candidate.get('target_test') if isinstance(candidate,dict) else None


def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_suffix('.pending')
    temporary.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    temporary.replace(path)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest',type=Path)
    parser.add_argument('--execute',action='store_true')
    args=parser.parse_args()
    manifest=json.loads(args.manifest.read_text())
    if manifest['validation_profile']!='v37':raise ValueError('V37 manifest required')
    # This authenticates first runs, settled ledger receipts and fixed results.
    collected=collect_study(ROOT,args.manifest)
    study=manifest['study_id']
    barrier_path=ROOT/'runs/generation/batch_plans'/f'{study}.generation_complete.json'
    barrier=json.loads(barrier_path.read_text())
    barrier_hash=sha256(barrier_path.read_bytes()).hexdigest()
    directory=ROOT/'runs/comparison'/study/'target-diagnostic'
    rows=[]
    for binding in barrier['generation_artifacts']:
        ident,arm=binding['instance_id'],binding['arm']
        source_path=(ROOT/binding['path']).resolve(strict=True)
        if source_path.parent!=(ROOT/'runs/generation').resolve(strict=True):raise ValueError('invalid generation path')
        raw=source_path.read_bytes()
        if sha256(raw).hexdigest()!=binding['sha256']:raise ValueError('generation artifact changed')
        run=json.loads(raw)
        audit=accepted_run_to_issue_result if run['status']=='accepted_on_buggy_revision' else rejected_run_to_issue_result
        audit(run)
        source=final_target(run)
        path=directory/f'{ident}-{arm}.json'
        expected={'instance_id':ident,'arm':arm,'source_run_sha256':binding['sha256'],
            'target_sha256':sha256(source.encode()).hexdigest() if isinstance(source,str) else None,
            'generation_barrier_sha256':barrier_hash}
        if path.exists():
            row=json.loads(path.read_text())
            if any(row.get(k)!=v for k,v in expected.items()):raise ValueError('diagnostic binding changed')
        else:
            valid=False
            if source:
                valid=validate_target_v29(parse_target_candidate_object({'target_test':source,
                    'expected_buggy_behavior':'Observe the public invariant.'})).valid
            row={**expected,'target_statically_valid':valid,'buggy_execution':None,'fixed_execution':None,'success':False}
        if args.execute and row['target_statically_valid']:
            approved=load_approved_issue(ROOT/'config/approved_issues.json',ident)
            if row['buggy_execution'] is None:
                row['buggy_execution']=_jsonable(asdict(run_member_in_container(ContainerPlan(approved.image_id),
                    source,approved.base_commit,'target',evidence_profile='v13')))
                save(path,row)
            if row['buggy_execution']['outcome']=='failed' and row['fixed_execution'] is None:
                patch_hash=verify_fixed_binding(approved)
                patch=load_fixed_patch(benchmark_metadata_path(ROOT,ident),approved)
                row['fixed_patch_sha256']=patch_hash
                row['fixed_execution']=_jsonable(asdict(run_fixed_target_in_container(ContainerPlan(approved.image_id),
                    source,approved.base_commit,patch,patch_hash,evidence_profile='v13')))
            row['success']=primary_success(row['buggy_execution'],row['fixed_execution']) if row['fixed_execution'] else False
        if args.execute:save(path,row)
        rows.append(row)
        print(json.dumps({'instance_id':ident,'arm':arm,'success':row['success'],
            'buggy':(row['buggy_execution'] or {}).get('outcome'),'fixed':(row['fixed_execution'] or {}).get('outcome')}),flush=True)
    summary={'study_id':study,'generation_barrier_sha256':barrier_hash,'api_requests_sent':0,
        'description':'Final-generation targets only; mechanically fail/pass, without independent semantic quality approval.',
        'rows':rows,'counts':{arm:sum(r['success'] for r in rows if r['arm']==arm) for arm in ('baseline','differential')},
        'denominator_per_arm':len(manifest['instance_ids']) if 'instance_ids' in manifest else len(rows)//2,
        'primary_workflow_summary':collected['summary']}
    if args.execute:save(directory/'summary.json',summary)


if __name__=='__main__':main()
