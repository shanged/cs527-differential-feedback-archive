"""Prepare 100 held-out Lite issues with fixed, bounded setup eligibility; zero LLM calls."""
import argparse
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from differential_feedback.benchmark_adapters import SPECS,config,supported_patch,run_member,check_reference
from differential_feedback.container_plan import ContainerPlan
from differential_feedback.container_transport import run_fixed_python_container
from differential_feedback.source_context import retrieve_buggy_source_context,validate_source_context
from differential_feedback.dataset import PublicIssueContext
from prepare_final_sympy import METADATA,save,digest

DIRECTORY=ROOT/'runs/final-evaluation/lite_mixed_100'
SELECTION=ROOT/'config/cohorts/final_lite_mixed_100.selection.json'
OLD=ROOT/'runs/final-evaluation/sympy_lite_50'
EASY=['psf/requests','pallets/flask','pydata/xarray','mwaskom/seaborn','pylint-dev/pylint','sphinx-doc/sphinx','pytest-dev/pytest']


def adapter_digest():
    return sha256(b''.join((ROOT/p).read_bytes() for p in ['src/differential_feedback/benchmark_adapters.py',
        'src/differential_feedback/sympy_executor.py','src/differential_feedback/sympy_reference.py',
        'scripts/prepare_final_lite100.py'])).hexdigest()


def declare():
    metadata=json.loads(METADATA.read_bytes());old=json.loads((OLD/'frozen-inputs.json').read_bytes())
    used={json.loads(line)['issue_id'] for line in (ROOT/'runs/generation/ledger.jsonl').read_text().splitlines() if json.loads(line).get('kind')=='reserve'}
    retained=[i['public_issue']['instance_id'] for i in old['issues']]
    if len(retained)!=50 or set(retained)&used:raise ValueError('retained cohort has development overlap')
    rows={r['instance_id']:r for r in metadata};groups={}
    for row in metadata:
        ident=row['instance_id']
        if ident in used or ident in retained:continue
        if not re.fullmatch(r'[a-zA-Z0-9_-]+__[a-zA-Z0-9_-]+-[0-9]+',ident):raise ValueError('invalid benchmark identifier')
        if row['repo'] in SPECS:groups.setdefault(row['repo'],[]).append(ident)
    rng=random.Random(20261126)
    for repo in sorted(groups):groups[repo].sort();rng.shuffle(groups[repo])
    additional=[]
    for tier in [EASY,['matplotlib/matplotlib','scikit-learn/scikit-learn'],['sympy/sympy']]:
        queues={repo:list(groups.get(repo,[])) for repo in tier}
        while any(queues.values()):
            for repo in tier:
                if queues[repo]:additional.append(queues[repo].pop(0))
    declaration={'version':1,'study_id':'final_lite_mixed_100','target_eligible_issues':100,'dataset':'SWT-Bench Lite',
        'metadata_sha256':digest(METADATA),'seed':20261126,'retained_fifty_inputs_sha256':digest(OLD/'frozen-inputs.json'),
        'development_exclusions':sorted(used),'retained_issues':retained,
        'policy':'Keep the fifty prepared held-out SymPy cases. Add the first fifty eligible cases in the declared tiered seeded order: low-setup Python repositories, prebuilt native-library images, then unused SymPy reserves. No generated test performance or control applicability guides selection.',
        'setup_limits':{'image_pull_seconds':240,'image_build_seconds':180,'reference_seconds':65,'maximum_fix_bytes':20000,
            'no_project_compilation':True,'no_issue_specific_dependency_repairs':True,'minimum_host_free_bytes':15000000000},
        'repository_exclusions':{'django/django':'Requires a separate database/settings/native unittest harness; skip high setup cost.',
            'astropy/astropy':'Requires additional compiled/project pytest plugin support outside this bounded setup.'},
        'planned_budget':{'runs':200,'max_calls_per_run':4,'max_usd_per_run':.05,'maximum_calls':800,'maximum_usd':10,
            'currently_authorized_final_usd':5,'paid_generation_requires_budget_increase':True},
        'candidate_order':[{'instance_id':i,'repo':rows[i]['repo'],'base_commit':rows[i]['base_commit']} for i in retained+additional]}
    if SELECTION.exists():
        if json.loads(SELECTION.read_bytes())!=declaration:raise ValueError('declared 100-issue selection changed')
    else:save(SELECTION,declaration)
    return declaration,rows


def image_for(ident,repo,commit=None):
    tag='swebench/sweb.eval.x86_64.'+ident.replace('__','_1776_')+':latest'
    def inspect(name):return subprocess.run(['docker','image','inspect',name,'--format','{{json .}}'],capture_output=True,text=True,timeout=15)
    result=inspect(tag)
    if result.returncode:
        if 'permission denied' in result.stderr.lower() or 'connect' in result.stderr.lower():raise RuntimeError('Docker engine unavailable')
        if shutil.disk_usage(ROOT).free<15000000000:raise RuntimeError('disk reserve reached; no automatic cleanup')
        try:pull=subprocess.run(['docker','pull','--platform','linux/amd64',tag],capture_output=True,text=True,timeout=240)
        except subprocess.TimeoutExpired:return None,'image_pull_setup_budget_exceeded'
        if pull.returncode:
            message=pull.stderr.lower()
            if any(x in message for x in ['toomanyrequests','rate limit','unauthorized','connect','tls handshake']):raise RuntimeError('registry infrastructure/authentication interrupted')
            return None,'official_image_unavailable'
        result=inspect(tag)
    if result.returncode:raise RuntimeError('image inspection failed')
    image=json.loads(result.stdout)
    if image['Os']!='linux' or image['Architecture']!='amd64':return None,'unsupported_image_architecture'
    info={'base_image_id':image['Id'],'base_tag':tag,'base_repo_digests':image.get('RepoDigests',[])}
    if repo=='sphinx-doc/sphinx':
        # Official Sphinx images modify tox.ini during environment installation.
        # Restore the exact public base revision in a small immutable layer;
        # installed dependencies and untracked runtime artifacts stay intact.
        if not isinstance(commit,str) or not re.fullmatch(r'[0-9a-f]{40}',commit):raise ValueError('source checkout needs bound commit')
        derived='cs527-final-lite:'+ident.replace('__','-')+'-'+image['Id'][7:19]+'-source-'+commit[:12]
        restored=inspect(derived)
        if restored.returncode:
            manifests=[v for v in image.get('RepoDigests',[]) if v.startswith(tag.rsplit(':',1)[0]+'@sha256:')]
            if len(manifests)!=1:raise RuntimeError('official manifest digest missing')
            context=DIRECTORY/'image-recipes'/(ident+'-source');context.mkdir(parents=True,exist_ok=True)
            recipe='FROM '+manifests[0]+'\nUSER root\nRUN git -C /testbed -c safe.directory=/testbed reset --hard '+commit+'\n'
            (context/'Dockerfile').write_text(recipe,encoding='utf-8')
            try:built=subprocess.run(['docker','build','--pull=false','--network=none','-t',derived,str(context)],capture_output=True,text=True,timeout=180)
            except subprocess.TimeoutExpired:return None,'source_checkout_setup_budget_exceeded'
            (context/'build.log').write_text(built.stdout+'\n'+built.stderr,encoding='utf-8')
            if built.returncode:return None,'exact_source_checkout_failed_no_manual_repair'
            restored=inspect(derived)
        if restored.returncode:raise RuntimeError('source image inspection failed')
        image=json.loads(restored.stdout);tag=derived
        info['source_checkout_commit']=commit
    if repo=='pytest-dev/pytest':return {**info,'image_id':image['Id'],'tag':tag},None
    # Preserve an already installed, compatible official test framework instead
    # of reinstalling packages in every image. Its exact version is image-bound.
    probe=run_fixed_python_container(ContainerPlan(image['Id']),
        'import json,sys\ntry:\n import pytest\n print(json.dumps({"version":pytest.__version__,"python":list(sys.version_info[:2])}))\nexcept ImportError:\n print(json.dumps({"version":None}))',b'').process
    try:framework=json.loads(probe.stdout)
    except ValueError:framework={}
    version=framework.get('version')
    python_version=framework.get('python')
    if isinstance(python_version,list) and tuple(python_version)<(3,7):
        return None,'official_python_older_than_adapter_minimum_3_7_no_environment_upgrade'
    if isinstance(version,str):
        numbers=re.match(r'(\d+)\.(\d+)',version)
        if numbers and (4,6)<=tuple(map(int,numbers.groups()))<(9,0):
            return {**info,'image_id':image['Id'],'tag':tag,'official_pytest_version':version},None
    legacy='cs527-final-sympy:'+ident.split('__')[1]+'-'+image['Id'][7:19]+'-pytest744-py111'
    if repo=='sympy/sympy':
        cached=inspect(legacy)
        if cached.returncode==0:return {**info,'image_id':json.loads(cached.stdout)['Id'],'tag':legacy},None
    derived='cs527-final-lite:'+ident.replace('__','-')+'-'+image['Id'][7:19]+'-pytest744-py111'
    built_image=inspect(derived)
    if built_image.returncode:
        manifests=[v for v in image.get('RepoDigests',[]) if v.startswith(tag.rsplit(':',1)[0]+'@sha256:')]
        if len(manifests)!=1:raise RuntimeError('official manifest digest missing')
        context=DIRECTORY/'image-recipes'/ident;context.mkdir(parents=True,exist_ok=True)
        recipe='FROM '+manifests[0]+'\nUSER root\nRUN /opt/miniconda3/envs/testbed/bin/python -m pip install --no-cache-dir pytest==7.4.4 py==1.11.0 pluggy==1.5.0 iniconfig==2.0.0 packaging==24.0 exceptiongroup==1.2.2 tomli==2.0.1\n'
        (context/'Dockerfile').write_text(recipe,encoding='utf-8')
        try:built=subprocess.run(['docker','build','--pull=false','-t',derived,str(context)],capture_output=True,text=True,timeout=180)
        except subprocess.TimeoutExpired:return None,'image_build_setup_budget_exceeded'
        (context/'build.log').write_text(built.stdout+'\n'+built.stderr,encoding='utf-8')
        if built.returncode:return None,'pinned_framework_install_failed_no_manual_repair'
        built_image=inspect(derived)
    if built_image.returncode:raise RuntimeError('derived image inspection failed')
    return {**info,'image_id':json.loads(built_image.stdout)['Id'],'tag':derived},None


def prepare(ident,declaration,rows):
    row=rows[ident];repo=row['repo'];path=DIRECTORY/'environments'/f'{ident}.json';stamp=adapter_digest()
    if path.exists():
        report=json.loads(path.read_bytes())
        if report['selection_sha256']!=digest(SELECTION):raise ValueError('environment selection changed')
        if report.get('adapter_sha256')==stamp:return report
        archive=DIRECTORY/'environment-history'/ident/(digest(path)+'.json');archive.parent.mkdir(parents=True,exist_ok=True)
        if not archive.exists():archive.write_bytes(path.read_bytes())
    report={'instance_id':ident,'repo':repo,'base_commit':row['base_commit'],'selection_sha256':digest(SELECTION),
        'adapter_sha256':stamp,'api_requests_sent':0,'status':'pending'}
    if ident in declaration['retained_issues']:
        oldpath=OLD/'environments'/f'{ident}.json';old=json.loads(oldpath.read_bytes())
        if old['status']!='eligible' or old['base_commit']!=row['base_commit'] or old['production_patch_sha256']!=sha256(row['patch'].encode()).hexdigest():
            raise ValueError('retained environment binding differs')
        report.update({k:v for k,v in old.items() if k not in {'selection_sha256','adapter_sha256'}})
        report.update(selection_sha256=digest(SELECTION),adapter_sha256=stamp,reused_environment=str(oldpath.relative_to(ROOT)),reused_environment_sha256=digest(oldpath))
    elif not supported_patch(repo,row['patch']):report.update(status='ineligible',reason='production_fix_outside_bounded_python_adapter')
    else:
        image,reason=image_for(ident,repo,row['base_commit'])
        if image is None:report.update(status='ineligible',reason=reason)
        else:
            report.update(image);plan=ContainerPlan(image['image_id']);module=config(repo)['module']
            buggy_source='def test_environment():\n    import '+module+'\n    assert '+module+'.__file__.startswith("/testbed/")\n'
            fixed_source='def test_environment():\n    import '+module+'\n    assert "/fixed_testbed/" in '+module+'.__file__\n'
            patch=row['patch'];patch_hash=sha256(patch.encode()).hexdigest()
            buggy=run_member(repo,plan,buggy_source,row['base_commit'])
            fixed=run_member(repo,plan,fixed_source,row['base_commit'],fixed_patch=patch,fixed_patch_sha256=patch_hash)
            report.update(buggy_smoke=asdict(buggy),fixed_smoke=asdict(fixed),production_patch_sha256=patch_hash)
            if buggy.outcome.value!='passed' or fixed.outcome.value!='passed':report.update(status='ineligible',reason='environment_or_fixed_import_check_failed_no_manual_repair')
            else:
                b=check_reference(repo,plan,row,fixed=False);f=check_reference(repo,plan,row,fixed=True) if b['ready'] else None
                report.update(buggy_reference=b,fixed_reference=f,status='eligible' if b['ready'] and f is not None and f['ready'] else 'ineligible',
                    reason=None if b['ready'] and f is not None and f['ready'] else 'reference_applicability_failed_no_manual_repair')
    if report['status']=='eligible':
        context_path=DIRECTORY/'contexts'/f'{ident}.json'
        public=PublicIssueContext(**{k:row[k] for k in ('instance_id','repo','base_commit','problem_statement')})
        if context_path.exists():context=json.loads(context_path.read_bytes())
        elif ident in declaration['retained_issues']:
            old=json.loads((OLD/'frozen-inputs.json').read_bytes())
            if digest(OLD/'frozen-inputs.json')!=declaration['retained_fifty_inputs_sha256']:raise ValueError('retained input archive changed')
            context=next(i['source_context'] for i in old['issues'] if i['public_issue']['instance_id']==ident)
            save(context_path,context)
        else:
            try:
                context=retrieve_buggy_source_context(ContainerPlan(report['image_id']),public,validation_profile='v37',corpus_limit_bytes=60000000)
                save(context_path,context)
            except RuntimeError as exc:
                health=subprocess.run(['docker','info','--format','{{.OSType}}'],capture_output=True,text=True,timeout=15)
                if health.returncode:raise RuntimeError('Docker interrupted source-context preparation') from exc
                report.update(status='ineligible',reason='source_retrieval_outside_bounded_setup',context_error=str(exc)[-500:])
                context=None
        if context is not None:
            validate_source_context(context,public);report['context_sha256']=digest(context_path)
    save(path,json.loads(json.dumps(report,default=lambda x:x.value)))
    print(json.dumps({'prepared':ident,'repo':repo,'status':report['status'],'reason':report.get('reason')}),flush=True)
    return report


def prefix(candidates,reports):
    good=[];bad=[]
    for c in candidates:
        report=reports.get(c['instance_id'])
        if report is None:break
        if report['status']=='eligible':good.append(c['instance_id'])
        elif report['status']=='ineligible':bad.append(c['instance_id'])
        else:raise ValueError('cannot skip an unfinished setup')
        if len(good)==100:break
    return good,bad


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--provision',action='store_true');p.add_argument('--only');args=p.parse_args()
    declaration,rows=declare();candidates=declaration['candidate_order']
    print(json.dumps({'target':100,'candidates':len(candidates),'api_requests_sent':0}),flush=True)
    if not args.provision:return
    if args.only:
        if args.only not in {c['instance_id'] for c in candidates}:raise ValueError('unknown candidate')
        prepare(args.only,declaration,rows);return
    position=0;active={};reports={}
    with ThreadPoolExecutor(max_workers=2) as pool:
        while position<len(candidates) or active:
            good,bad=prefix(candidates,reports)
            while len(active)<2 and position<len(candidates) and len(good)<100:
                item=candidates[position];position+=1
                active[pool.submit(prepare,item['instance_id'],declaration,rows)]=item['instance_id']
            if not active:break
            completed,_=wait(active,timeout=20,return_when=FIRST_COMPLETED)
            for future in completed:reports[active.pop(future)]=future.result()
            good,bad=prefix(candidates,reports)
            save(DIRECTORY/'preparation-status.json',{'target_issues':100,'eligible':good,'excluded':bad,'active':list(active.values()),
                'completed_candidates':len(reports),'api_requests_sent':0,'environment_cohort_ready':len(good)==100,
                'ready_for_paid_final_evaluation':False,'planned_maximum_usd':10,'authorized_final_usd':5})
            print(json.dumps({'eligible_prefix':len(good),'excluded_prefix':len(bad),'active':list(active.values()),'api_requests_sent':0}),flush=True)
        if len(good)<100:raise RuntimeError('bounded candidate pool exhausted; no claim of 100 prepared issues')


if __name__=='__main__':main()
