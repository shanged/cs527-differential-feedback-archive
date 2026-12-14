"""Declare and provision a large held-out Lite cohort; never call an LLM."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from differential_feedback.container_plan import ContainerPlan
from differential_feedback.sympy_executor import run_sympy_member
from differential_feedback.sympy_reference import reference_check

DIRECTORY=ROOT/'runs/final-evaluation/sympy_lite_50'
SELECTION=ROOT/'config/cohorts/final_sympy_lite_50.selection.json'
METADATA=ROOT.parent/'research/issue2test/issue_to_test_generation/results/swt_lite_instances.json'


def digest(path):return sha256(path.read_bytes()).hexdigest()


def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix('.pending')
    temp.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8');temp.replace(path)


def adapter_digest():
    return sha256(b''.join((ROOT/p).read_bytes() for p in ['src/differential_feedback/sympy_executor.py',
        'src/differential_feedback/sympy_reference.py','scripts/prepare_final_sympy.py'])).hexdigest()


def declare():
    rows=json.loads(METADATA.read_bytes())
    used={json.loads(line)['issue_id'] for line in (ROOT/'runs/generation/ledger.jsonl').read_text().splitlines()
        if json.loads(line).get('kind')=='reserve'}
    population=sorted([r for r in rows if r['repo']=='sympy/sympy' and r['instance_id'] not in used],key=lambda r:r['instance_id'])
    random.Random(20261125).shuffle(population)
    declaration={'version':1,'study_id':'final_sympy_lite_50','dataset':'SWT-Bench Lite',
        'metadata_sha256':digest(METADATA),'seed':20261125,'target_eligible_issues':50,
        'repository':'sympy/sympy','population_size':len(population),'development_exclusions':sorted(used),
        'scope':'Fifty held-out issues from one additional pure-Python repository; no claim of full-benchmark coverage.',
        'selection_rule':'First fifty environment/reference-eligible issues in this seeded order; all exclusions and infrastructure failures recorded. Never use generated baseline/paired performance for selection.',
        'eligibility':['Official pinned Linux x86_64 image has exact clean buggy source and a working pytest/SymPy import.',
            'Production fix is at most 20000 UTF-8 bytes and touches existing normal Python files under sympy/; fixed-source import guard passes.',
            'Reference FAIL_TO_PASS tests execute on original/fixed code with the official test patch; buggy fails and fixed passes.'],
        'budget':{'arms':['baseline','differential'],'max_calls_per_arm':4,'max_input_tokens_per_arm':60000,
            'max_output_tokens_per_arm':16000,'max_usd_per_arm':.05,'maximum_total_calls':400,'maximum_total_usd':5,
            'allowance':'Separate user-authorized final-evaluation allowance; no model calls during preparation.'},
        'protocol':'Freeze eligible list, generic prompts, source retrieval, image/patch hashes and controller before generation. Both arms receive identical context and limits; alternate arm order. All generation precedes official-fix evaluation. Keep every selected issue in the denominator; no outcome-driven reruns.',
        'candidate_order':[{'instance_id':r['instance_id'],'repo':r['repo'],'base_commit':r['base_commit']} for r in population]}
    if SELECTION.exists():
        if json.loads(SELECTION.read_bytes())!=declaration:raise ValueError('existing selection changed')
    else:save(SELECTION,declaration)
    return declaration,{r['instance_id']:r for r in population}


def image_for(ident,pull):
    tag='swebench/sweb.eval.x86_64.'+ident.replace('__','_1776_')+':latest'
    def inspect():return subprocess.run(['docker','image','inspect',tag,'--format','{{json .}}'],capture_output=True,text=True,timeout=20)
    result=inspect()
    if result.returncode:
        if not pull:raise RuntimeError('image_not_local')
        if shutil.disk_usage(ROOT).free<15*1024**3:raise RuntimeError('host_disk_reserve_reached')
        print(json.dumps({'pulling':ident,'tag':tag}),flush=True)
        pulled=subprocess.run(['docker','pull','--platform','linux/amd64',tag],capture_output=True,text=True,timeout=600)
        if pulled.returncode:raise RuntimeError('image_pull_failed: '+pulled.stderr[-600:])
        result=inspect()
    if result.returncode:raise RuntimeError('image_inspect_failed')
    image=json.loads(result.stdout)
    if image['Os']!='linux' or image['Architecture']!='amd64':raise RuntimeError('unsupported_image_architecture')
    base_id=image['Id']
    derived_tag='cs527-final-sympy:'+ident.split('__')[1]+'-'+base_id[7:19]+'-pytest744-py111'
    derived=subprocess.run(['docker','image','inspect',derived_tag,'--format','{{json .}}'],capture_output=True,text=True,timeout=20)
    if derived.returncode:
        if not pull:raise RuntimeError('derived_pytest_image_not_local')
        context=DIRECTORY/'image-recipes'/ident/'pytest744-py111';context.mkdir(parents=True,exist_ok=True)
        digests=[d for d in image.get('RepoDigests',[]) if d.startswith(tag.rsplit(':',1)[0]+'@sha256:')]
        if len(digests)!=1:raise RuntimeError('official_base_manifest_digest_missing')
        recipe='FROM '+digests[0]+'\nUSER root\nRUN /opt/miniconda3/envs/testbed/bin/python -m pip install --no-cache-dir pytest==7.4.4 py==1.11.0 pluggy==1.5.0 iniconfig==2.0.0 packaging==24.0 exceptiongroup==1.2.2 tomli==2.0.1\n'
        (context/'Dockerfile').write_text(recipe,encoding='utf-8')
        print(json.dumps({'installing_pinned_pytest':ident}),flush=True)
        built=subprocess.run(['docker','build','--pull=false','-t',derived_tag,str(context)],capture_output=True,text=True,timeout=600)
        (context/'build.log').write_text(built.stdout+'\n'+built.stderr,encoding='utf-8')
        if built.returncode:raise RuntimeError('pytest_image_build_failed: '+built.stderr[-600:])
        derived=subprocess.run(['docker','image','inspect',derived_tag,'--format','{{json .}}'],capture_output=True,text=True,timeout=20)
    if derived.returncode:raise RuntimeError('derived_image_inspect_failed')
    ready=json.loads(derived.stdout)
    return {'image_id':ready['Id'],'tag':derived_tag,'base_image_id':base_id,
        'base_tag':tag,'base_repo_digests':image.get('RepoDigests',[]),'size_bytes':ready['Size']}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--provision',action='store_true');p.add_argument('--pull',action='store_true')
    p.add_argument('--limit',type=int,default=71);p.add_argument('--only');args=p.parse_args()
    selection,rows=declare();print(json.dumps({'declared_candidates':len(rows),'target':50,'api_requests_sent':0}),flush=True)
    if not args.provision:return
    if args.only and args.only not in rows:raise ValueError('candidate is outside the declared population')
    adapter_hash=adapter_digest()
    eligible=[];excluded=[];processed=0
    for item in selection['candidate_order']:
        if args.only and item['instance_id']!=args.only:continue
        if processed>=args.limit:break
        ident=item['instance_id'];row=rows[ident];path=DIRECTORY/'environments'/f'{ident}.json'
        if path.exists():
            report=json.loads(path.read_bytes())
            if report['selection_sha256']!=digest(SELECTION):raise ValueError('environment declaration changed')
            if report.get('adapter_sha256')!=adapter_hash:
                previous=DIRECTORY/'environment-history'/ident/(digest(path)+'.json')
                previous.parent.mkdir(parents=True,exist_ok=True)
                if not previous.exists():previous.write_bytes(path.read_bytes())
                report=None
        else:report=None
        if report is None:
            report={'instance_id':ident,'base_commit':item['base_commit'],'selection_sha256':digest(SELECTION),
                'status':'pending','api_requests_sent':0,'adapter_sha256':adapter_hash}
            patch=row['patch'];paths=[line.split(' b/',1)[1] for line in patch.splitlines() if line.startswith('diff --git ') and ' b/' in line]
            if not 0<len(patch.encode())<=20000 or not paths or any(not x.startswith('sympy/') or not x.endswith('.py') or '/tests/' in x or '..' in x.split('/') for x in paths):
                report.update(status='ineligible',reason='production_fix_outside_declared_adapter')
            else:
                image=image_for(ident,args.pull);report.update(image)
                plan=ContainerPlan(image['image_id'])
                smoke='def test_environment():\n    import sympy\n    assert sympy.Integer(2) + 1 == 3\n    assert sympy.__file__.startswith("/testbed/sympy/")\n'
                buggy=run_sympy_member(plan,smoke,row['base_commit'])
                # Fixed smoke verifies imports of every production-patched module
                # from a disposable patched checkout, not installed buggy code.
                fixed_smoke='def test_environment():\n    import sympy\n    assert sympy.Integer(2) + 1 == 3\n    assert "/fixed_testbed/sympy/" in sympy.__file__\n'
                fixed=run_sympy_member(plan,fixed_smoke,row['base_commit'],fixed_patch=patch,fixed_patch_sha256=sha256(patch.encode()).hexdigest())
                report.update(buggy_smoke=asdict(buggy),fixed_smoke=asdict(fixed),production_patch_sha256=sha256(patch.encode()).hexdigest())
                good=buggy.outcome.value=='passed' and fixed.outcome.value=='passed'
                report.update(status='reference_pending' if good else 'ineligible',reason=None if good else 'environment_or_fixed_binding_check_failed')
                # Reference validation is intentionally a distinct gate. A smoke
                # pass is never labeled ready for final model generation.
            save(path,json.loads(json.dumps(report,default=lambda v:v.value)))
        if report['status']=='reference_pending':
            plan=ContainerPlan(report['image_id'])
            buggy_reference=reference_check(plan,row,fixed=False)
            fixed_reference=reference_check(plan,row,fixed=True) if buggy_reference['ready'] else None
            good=buggy_reference['ready'] and fixed_reference is not None and fixed_reference['ready']
            report.update(buggy_reference=buggy_reference,fixed_reference=fixed_reference,
                status='eligible' if good else 'ineligible',reason=None if good else 'reference_applicability_failed')
            save(path,report)
        if report['status']=='eligible':eligible.append(ident)
        elif report['status']=='ineligible':excluded.append(ident)
        processed+=1
        print(json.dumps({'prepared':ident,'status':report['status'],'reason':report.get('reason')}),flush=True)
        if len(eligible)>=50:break
    if not args.only:
        save(DIRECTORY/'preparation-status.json',{'selection_sha256':digest(SELECTION),'eligible':eligible,'excluded':excluded,
            'api_requests_sent':0,'environment_cohort_ready':len(eligible)==50,
            'ready_for_paid_final_evaluation':False})


if __name__=='__main__':main()
