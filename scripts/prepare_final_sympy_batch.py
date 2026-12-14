"""Bounded parallel environment preparation; selection remains seeded and serial."""
import argparse
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
import json
from pathlib import Path
import subprocess
import sys
from prepare_final_sympy import ROOT,DIRECTORY,SELECTION,declare,digest,save,adapter_digest


def prepare(ident):
    path=DIRECTORY/'preparation-logs'/f'{ident}.txt';path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf-8') as log:
        result=subprocess.run([sys.executable,str(ROOT/'scripts/prepare_final_sympy.py'),
            '--provision','--pull','--only',ident],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,timeout=1500)
    if result.returncode:raise RuntimeError('environment preparation interrupted for '+ident+'; inspect '+str(path))
    report=json.loads((DIRECTORY/'environments'/f'{ident}.json').read_bytes())
    if report['adapter_sha256']!=adapter_digest() or report['selection_sha256']!=digest(SELECTION):
        raise ValueError('preparation inputs changed during batch')
    return report


def cohort_prefix(candidates,reports):
    selected=[];excluded=[]
    for item in candidates:
        ident=item['instance_id'];r=reports.get(ident)
        if r is None:break
        if r['status']=='eligible':selected.append(ident)
        elif r['status']=='ineligible':excluded.append(ident)
        else:raise ValueError('unfinished candidate cannot be skipped')
        if len(selected)==50:break
    return selected,excluded


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--workers',type=int,choices=[1,2],default=2);args=parser.parse_args()
    declaration,_=declare();candidates=declaration['candidate_order'];reports={};position=0;active={}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        while position<len(candidates) or active:
            selected,excluded=cohort_prefix(candidates,reports)
            while len(active)<args.workers and position<len(candidates) and len(selected)<50:
                ident=candidates[position]['instance_id'];position+=1
                active[pool.submit(prepare,ident)]=ident
            if not active:break
            done,_=wait(active,timeout=20,return_when=FIRST_COMPLETED)
            for future in done:
                ident=active.pop(future);reports[ident]=future.result()
            selected,excluded=cohort_prefix(candidates,reports)
            save(DIRECTORY/'preparation-status.json',{'selection_sha256':digest(SELECTION),
                'eligible':selected,'excluded':excluded,'completed_candidates':len(reports),'active_candidates':list(active.values()),
                'api_requests_sent':0,'environment_cohort_ready':len(selected)==50,'ready_for_paid_final_evaluation':False})
            print(json.dumps({'eligible_prefix':len(selected),'excluded_prefix':len(excluded),
                'completed_candidates':len(reports),'active':list(active.values()),'api_requests_sent':0}),flush=True)
        if len(selected)<50:raise RuntimeError('candidate pool exhausted before fifty eligible issues; no paid evaluation is ready')


if __name__=='__main__':main()
