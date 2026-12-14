"""Prepare 100 unused SWT issues; never call a model or modify earlier studies.

Repository quotas follow the old hundred. Tested release labels are preferred;
fallback stays in previously tested major release families. Pure-Python cached
dependency environments require equal version and setup commit, exact source
checkout, and full reference/source requalification. Native projects always
use their own official images. Selection never uses generated-test outcomes.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'development/implementation_repairs/src'))
sys.path.insert(1, str(ROOT/'src'))
sys.path.insert(2, str(ROOT/'scripts'))
from differential_feedback.benchmark_adapters import config
from differential_feedback.container_plan import inspect_local_image
from prepare_fresh_swt_pool import save_once, digest
from run_matched_repeats import save

PARENT = ROOT/'runs/benchmark-intake/fresh_swt_20261129'
OUT = ROOT/'runs/benchmark-intake/fresh_swt100_20261129_v1'
SELECTION = OUT/'selection.json'
SEED = 2026112901


def release_distance(version, tested):
    def parts(value):
        if not re.fullmatch(r'[0-9]+(?:\.[0-9]+){0,2}',value):
            raise ValueError('Unsupported release label')
        return tuple(int(x) for x in value.split('.'))+(0,)*(3-len(value.split('.')))
    value=parts(version)
    return min(tuple(abs(a-b) for a,b in zip(value,parts(other))) for other in tested)


def inputs():
    pool = json.loads((PARENT/'selection.json').read_bytes())
    if digest(PARENT/'canonical-candidates.json') != pool['canonical_candidates_sha256']:
        raise RuntimeError('Pinned parent metadata changed')
    candidates = json.loads((PARENT/'canonical-candidates.json').read_bytes())
    old = json.loads((ROOT.parent/'research/issue2test/issue_to_test_generation/results/swt_lite_instances.json').read_bytes())
    all_rows = {r['instance_id']:r for r in old+candidates}
    previous = json.loads((ROOT/'runs/final-evaluation/lite_mixed_100/frozen-inputs.json').read_bytes())
    twenty = json.loads((ROOT/'config/cohorts/fresh_swt_development20.selection.json').read_bytes())
    excluded = set(pool['used_issue_ids']) | set(pool['additional_local_catalogue_exclusions'])
    excluded.update(i['instance_id'] for i in twenty['issues'])
    for path in (ROOT/'runs').rglob('ledger.jsonl'):
        for line in path.read_bytes().splitlines():
            if line.strip():
                event = json.loads(line)
                if event.get('kind') == 'reserve':
                    excluded.add(event['issue_id'])
    versions = {repo:set() for repo in pool['repository_targets']}
    for item in previous['issues']:
        row = all_rows[item['public_issue']['instance_id']]
        versions[row['repo']].add(row['version'])
    for item in twenty['issues']:
        versions[item['repo']].add(all_rows[item['instance_id']]['version'])
    groups = {repo:[] for repo in versions}; reasons = Counter()
    for row in candidates:
        ident = row['instance_id']; repo = row['repo']
        if ident in excluded:
            reasons['previously_used_or_catalogued'] += 1; continue
        if row['version'].split('.')[0] not in {v.split('.')[0] for v in versions[repo]}:
            reasons['outside_previously_tested_release_families'] += 1; continue
        groups[repo].append(ident)
    rng = random.Random(SEED)
    for repo in sorted(groups):
        same = sorted(i for i in groups[repo] if all_rows[i]['version'] in versions[repo])
        nearby = sorted(i for i in groups[repo] if all_rows[i]['version'] not in versions[repo])
        rng.shuffle(same); rng.shuffle(nearby)
        nearby.sort(key=lambda ident:release_distance(all_rows[ident]['version'],versions[repo]))
        groups[repo] = same+nearby
    declaration = dict(version=1, study_id='fresh_swt100_20261129_v1', target_eligible_issues=100,
        seed=SEED, repository_targets=pool['repository_targets'], candidate_queues=groups,
        tested_versions={k:sorted(v) for k,v in versions.items()}, excluded_issue_ids=sorted(excluded),
        parent_selection_sha256=digest(PARENT/'selection.json'), metadata_sha256=digest(PARENT/'canonical-candidates.json'),
        sources=pool['sources'], retained_issues=[], setup_exclusion_counts=dict(reasons),
        policy='First setup-qualified cases per seeded repository queue, tested versions first, then nearest labels in the same tested major families with seeded ties. No generated outcomes used.',
        quota_shortfalls='Report any unfilled repository quota; no silent substitution or model-performance filtering.',
        image_policy='Own official image for native projects. Pure-Python reuse only for identical version/setup commit; exact source and references requalified; official fallback after cached failure.',
        api_calls=0)
    return declaration, all_rows, previous, twenty


def source_hashes():
    files = list((ROOT/'src/differential_feedback').glob('*.py'))
    files += list((ROOT/'development/implementation_repairs/src/differential_feedback').glob('*.py'))
    files += [Path(__file__), ROOT/'scripts/prepare_final_lite100.py', ROOT/'scripts/prepare_final_sympy.py',
              ROOT/'scripts/prepare_fresh_swt_pool.py', ROOT/'scripts/run_matched_repeats.py']
    return {p.relative_to(ROOT).as_posix():digest(p) for p in sorted(files)}


def setup():
    declaration, rows, old, twenty = inputs()
    OUT.mkdir(parents=True, exist_ok=True)
    for name in ('environments','contexts','image-recipes','cached-build-failures'):
        (OUT/name).mkdir(exist_ok=True)
    save_once(SELECTION, declaration)
    hashes = source_hashes(); stamp = sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()
    save_once(OUT/'implementation.json',dict(implementation_sha256=hashes,stamp=stamp))
    for relative, expected in hashes.items():
        path = OUT/'frozen-source'/relative; path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists() and digest(path) != expected:
            raise RuntimeError('Archived preparation source changed')
        if not path.exists():path.write_bytes((ROOT/relative).read_bytes())
    donors = []
    for item in old['issues']:
        ident = item['public_issue']['instance_id']
        report = ROOT/'runs/final-evaluation/lite_mixed_100/environments'/f'{ident}.json'
        donors.append(dict(row=rows[ident],image_id=item['image_id'],report=report.relative_to(ROOT).as_posix(),report_sha256=digest(report)))
    for item in twenty['issues']:
        ident = item['instance_id']; report=PARENT/'development20_v2/environments'/f'{ident}.json'
        donors.append(dict(row=rows[ident],image_id=item['image_id'],report=report.relative_to(ROOT).as_posix(),report_sha256=digest(report)))
    donors.sort(key=lambda d:(d['row'].get('created_at',''),d['row']['instance_id']),reverse=True)
    save_once(OUT/'donors.json',donors)
    return declaration, rows, donors, stamp


def command(argv, log, timeout=180):
    if log.exists():
        archive=log.with_name(log.name+'.'+digest(log)[:16])
        if not archive.exists():archive.write_bytes(log.read_bytes())
    result=subprocess.run(argv,capture_output=True,timeout=timeout,check=False)
    log.write_bytes(result.stdout+b'\n'+result.stderr)
    if result.returncode:raise RuntimeError('Command failed; see '+str(log))
    return result.stdout


def cached_image(ident,row,donors):
    if config(row['repo'])['native']:
        return None
    matches=[d for d in donors if d['row']['repo']==row['repo']
             and d['row']['version']==row['version']
             and d['row'].get('environment_setup_commit')==row.get('environment_setup_commit')
             and isinstance(row.get('environment_setup_commit'),str)
             and re.fullmatch(r'[0-9a-f]{40}',row['environment_setup_commit'])]
    donor=next((d for d in matches if inspect_local_image(d['image_id']).get('ok')),None)
    if donor is None:return None
    directory=OUT/'image-recipes'/ident;directory.mkdir(parents=True,exist_ok=True)
    inspected=json.loads(command(['docker','image','inspect',donor['image_id']],directory/'donor.json'))[0]
    tags=sorted(inspected.get('RepoTags') or [])
    if not tags or inspected['Id']!=donor['image_id']:raise RuntimeError('Unbound donor image')
    tag=tags[0];commit=row['base_commit'];repo=row['repo']
    if not re.fullmatch(r'[A-Za-z0-9_./:@-]+',tag) or not re.fullmatch(r'[0-9a-f]{40}',commit):
        raise ValueError('Unsafe image or source binding')
    if shutil.disk_usage(ROOT).free<10_000_000_000:raise RuntimeError('Cached-build disk reserve reached')
    dockerfile=directory/'Dockerfile'
    dockerfile.write_text(f'FROM {tag}\nUSER root\n'
        f'RUN git -C /testbed config --global --add safe.directory /testbed '
        f'&& (git -C /testbed cat-file -e {commit}^{{commit}} '
        f'|| git -C /testbed -c http.lowSpeedLimit=1024 -c http.lowSpeedTime=30 '
        f'fetch --no-tags --depth=1 https://github.com/{repo}.git {commit}) '
        f'&& git -C /testbed reset --hard {commit}\n',encoding='utf-8')
    derived=f'cs527-fresh100:{ident.replace("__","-")}-{commit[:12]}-{donor["image_id"][7:19]}'
    iid=directory/'image-id.txt'
    command(['docker','build','--pull=false','--iidfile',str(iid),'-t',derived,'-f',str(dockerfile),str(directory)],directory/'build.log')
    after=json.loads(command(['docker','image','inspect',tag],directory/'donor-after.json'))[0]
    if after['Id']!=donor['image_id']:raise RuntimeError('Donor tag changed')
    image_id=iid.read_text().strip()
    if not re.fullmatch(r'sha256:[0-9a-f]{64}',image_id):raise ValueError('Invalid built image ID')
    receipt=dict(instance_id=ident,image_id=image_id,base_commit=commit,repo=repo,
                 version=row['version'],environment_setup_commit=row['environment_setup_commit'],
                 donor=donor,dockerfile_sha256=digest(dockerfile),preparation_source_sha256=digest(Path(__file__)),
                 network='Preparation may fetch only the exact public Git commit; test execution stays offline.',api_calls=0)
    save_once(directory/'provenance.json',receipt)
    return dict(image_id=image_id,tag=derived,base_image_id=donor['image_id'],base_tag=tag,
                source_checkout_commit=commit,cached_source_provenance=(directory/'provenance.json').relative_to(OUT).as_posix(),
                cached_source_provenance_sha256=digest(directory/'provenance.json'))


def attempt(ident,row,rows,declaration,stamp,mode,image=None):
    directory=OUT/'attempts'/ident/mode
    spec=importlib.util.spec_from_file_location('_fresh100_'+ident.replace('-','_')+'_'+mode,ROOT/'scripts/prepare_final_lite100.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.DIRECTORY=directory;module.SELECTION=SELECTION
    mode_stamp=sha256((stamp+':'+mode).encode()).hexdigest();module.adapter_digest=lambda:mode_stamp
    if image is not None:
        def image_for(instance,repo,commit=None):
            if (instance,repo,commit)!=(ident,row['repo'],row['base_commit']):raise ValueError('Wrong cached image binding')
            return image,None
        module.image_for=image_for
    report=module.prepare(ident,declaration,rows)
    path=directory/'environments'/f'{ident}.json'
    return report,path


def qualify(ident,declaration,rows,donors,stamp):
    row=rows[ident];attempts=[];image=None
    try:
        image=cached_image(ident,row,donors)
    except Exception as exc:
        save(OUT/'cached-build-failures'/f'{ident}.json',dict(error=str(exc)[-1200:],api_calls=0))
    if image is not None:
        report,path=attempt(ident,row,rows,declaration,stamp,'cached',image)
        attempts.append(dict(path=path.relative_to(OUT).as_posix(),sha256=digest(path),status=report['status'],reason=report.get('reason')))
    if image is None or report['status']!='eligible':
        report,path=attempt(ident,row,rows,declaration,stamp,'official')
        attempts.append(dict(path=path.relative_to(OUT).as_posix(),sha256=digest(path),status=report['status'],reason=report.get('reason')))
    final=dict(report,preparation_stamp=stamp,attempts=attempts)
    if report['status']=='eligible':
        source=path.parent.parent/'contexts'/f'{ident}.json';target=OUT/'contexts'/source.name
        target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists() and target.read_bytes()!=source.read_bytes():raise RuntimeError('Context changed')
        if not target.exists():target.write_bytes(source.read_bytes())
        if digest(target)!=report['context_sha256']:raise RuntimeError('Context hash differs')
    save_once(OUT/'environments'/f'{ident}.json',final)
    return final


def summarize(declaration):
    counts=Counter();chosen=[];excluded=[];pending={};shortfalls={}
    for repo,queue in declaration['candidate_queues'].items():
        target=declaration['repository_targets'][repo]
        for ident in queue:
            if counts[repo]>=target:break
            path=OUT/'environments'/f'{ident}.json'
            if not path.exists():pending[repo]=ident;break
            report=json.loads(path.read_bytes())
            if report['selection_sha256']!=digest(SELECTION):raise RuntimeError('Selection changed')
            if report['status']=='eligible':
                chosen.append(dict(instance_id=ident,repo=repo,base_commit=report['base_commit'],image_id=report['image_id'],
                                   report_sha256=digest(path),context_sha256=report['context_sha256']))
                counts[repo]+=1
            elif report['status']=='ineligible':excluded.append(dict(instance_id=ident,repo=repo,reason=report.get('reason')))
            else:raise RuntimeError('Nonterminal final qualification record')
        if counts[repo]<target and repo not in pending:shortfalls[repo]=target-counts[repo]
    state=dict(target_issues=100,qualified=len(chosen),issues=chosen,by_repository=dict(counts),
               repository_targets=declaration['repository_targets'],exclusions=excluded,next_candidates=pending,
               repository_shortfalls=shortfalls,environment_ready=len(chosen)==100,
               selection_sha256=digest(SELECTION),api_calls=0)
    save(OUT/'readiness.json',state)
    return state


def main():
    if (ROOT / "runs/storage-recovery/cancel-fresh-20261129/CANCELLED.json").exists():
        raise SystemExit("Fresh 20/100 batches were cancelled by the user; use the original 100-issue study.")
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--provision',action='store_true')
    parser.add_argument('--max-new-candidates',type=int,default=240);args=parser.parse_args()
    if not 1<=args.max_new_candidates<=500:parser.error('candidate bound must be in 1..500')
    declaration,rows,donors,stamp=setup()
    if not args.provision:
        state=summarize(declaration)
        print(json.dumps(dict(qualified=state['qualified'],targets=state['repository_targets'],candidate_counts={k:len(v) for k,v in declaration['candidate_queues'].items()},api_calls=0),indent=2));return
    lock=OUT/'preparation.lock';handle=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    started=0;active={};finished=0
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            while True:
                state=summarize(declaration)
                busy={repo for repo in active.values()}
                for repo,ident in state['next_candidates'].items():
                    if len(active)>=2 or started>=args.max_new_candidates:break
                    if repo in busy:continue
                    print(json.dumps(dict(phase='qualify',issue=ident,qualified=state['qualified'])),flush=True)
                    active[pool.submit(qualify,ident,declaration,rows,donors,stamp)]=repo;started+=1
                if not active:break
                done,_=wait(active,return_when=FIRST_COMPLETED,timeout=30)
                if not done:
                    print(json.dumps(dict(phase='working',qualified=state['qualified'],active_repositories=sorted(active.values()))),flush=True)
                for future in done:
                    active.pop(future);future.result();finished+=1
                    print(json.dumps(dict(phase='progress',qualified=summarize(declaration)['qualified'],checked=finished)),flush=True)
    finally:
        os.close(handle);lock.unlink();state=summarize(declaration)
        print(json.dumps(dict(qualified=state['qualified'],environment_ready=state['environment_ready'],shortfalls=state['repository_shortfalls'],api_calls=0)),flush=True)


if __name__=='__main__':main()
