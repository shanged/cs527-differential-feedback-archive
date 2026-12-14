"""Fresh repaired-profile, 20-issue matched development study.

The reviewed three-revision engine, paid-response audit and evaluation rules
are reused from the completed revision-limited study. Old study entry points,
source files and outputs remain unchanged. Preparation sends no model requests.
"""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'development/implementation_repairs/src'))
sys.path.insert(1, str(ROOT/'src'))
import differential_feedback as active_profile
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from hashlib import sha256
import importlib
import json
import math
import os
import shutil
import run_final_lite100 as previous
from revision_study_ledger import RevisionStudyLedger
from revision_limited_workflow import run_reviewed_issue, audit_reviewed_run, revision_limits, MAX_REVISIONS, MAX_REQUESTS
from differential_feedback.models import PairObservation
from differential_feedback.dataset import PublicIssueContext
from differential_feedback.openai_generation import OneShotConfig, analyze_response, prepare_request
from differential_feedback.alignment_review import analyze_alignment_response, evidence_bytes
from differential_feedback.contrast_review import build_review_evidence
from differential_feedback.run_records import _audited_execution
from differential_feedback.reviewed_workflow import _jsonable, final_generation_attempt
from differential_feedback.source_context import validate_source_context
from differential_feedback.spend_ledger import DurableSender as _DurableSender
from differential_feedback.benchmark_adapters import run_member as _execute_member
from differential_feedback.container_plan import ContainerPlan, inspect_local_image
from run_v2_arm import _private_key
from run_matched_repeats import save, digest
from audit_fresh_swt_batch import audit as audit_preparation

ISSUE_COUNT = 20
ARM_COUNT = 40
STUDY_CAP_USD = 3.0
ANALYSIS_LABEL = 'Fresh repository-matched development cohort after implementation repairs; not a causal comparison with previous 100-issue scores.'
AUTHORIZED_DEVELOPMENT_USD = 5.0
AUTHORIZED_COMBINED_USD = 10.0
DIRECTORY = ROOT/'runs/development-evaluation/fresh_swt20_20261129_v1'
BUNDLE = DIRECTORY/'frozen-inputs.json'
METADATA = DIRECTORY/'reference-metadata.json'
COHORT = ROOT/'config/cohorts/fresh_swt_development20.selection.json'
PREPARATION = ROOT/'runs/benchmark-intake/fresh_swt_20261129/development20_v2'
CONFIG = OneShotConfig('gpt-5.6-luna',60000,4000,.025,.25,1.2)
LIMITS = revision_limits(CONFIG)


class DurableSender(_DurableSender):
    """Progress only; one POST, journal, archive and settlement stay inherited."""
    def __call__(self, payload):
        print(json.dumps(dict(phase='request_start',issue=self.issue_id,
                              kind=payload['text']['format']['name'])),flush=True)
        result = super().__call__(payload)
        state = self.ledger.state()
        print(json.dumps(dict(phase='request_complete',issue=self.issue_id,
                              total_calls=state.calls,local_budget_consumed_usd=state.cost_usd)),flush=True)
        return result


def run_member(repo, plan, source, commit, name='target', *, fixed_patch=None, fixed_patch_sha256=None):
    print(json.dumps(dict(phase='execution_start',repo=repo,member=name,fixed=fixed_patch is not None)),flush=True)
    result = _execute_member(repo,plan,source,commit,name,
                             fixed_patch=fixed_patch,fixed_patch_sha256=fixed_patch_sha256)
    print(json.dumps(dict(phase='execution_complete',repo=repo,member=name,fixed=fixed_patch is not None,
                          outcome=result.outcome.value,duration_seconds=result.duration_seconds)),flush=True)
    return result


def stopping_policy():
    return dict(max_revisions=MAX_REVISIONS, maximum_candidate_generations=MAX_REVISIONS+1,
                per_issue_call_limit=None, per_issue_cost_limit_usd=None,
                review_format_repairs_per_candidate=1, derived_maximum_calls_per_arm=MAX_REQUESTS,
                limits_field_role='derived accounting envelope, not a per-issue stopping budget',
                study_spend_cap_usd=STUDY_CAP_USD,
                global_stop='Reserve the full arm envelope before starting; retain partial batch if the study allowance is insufficient.')


def _study_ledger(bundle):
    return RevisionStudyLedger(DIRECTORY/'ledger.jsonl', max_calls=ARM_COUNT*MAX_REQUESTS,
                               max_cost_usd=bundle['study_spend_cap_usd'])


def effective_profile():
    if getattr(active_profile, 'IMPLEMENTATION_PROFILE', None) != 'implementation-repairs-v1':
        raise RuntimeError('Fresh study must load the repaired package before legacy runners')
    paths = {}
    for name in ('candidate','joint_revision','container_executor','alignment_review','runtime_diagnosis','sympy_reference'):
        module = importlib.import_module('differential_feedback.'+name)
        path = Path(module.__file__).resolve()
        expected = ROOT/'development/implementation_repairs/src/differential_feedback'/f'{name}.py'
        if path != expected:
            raise RuntimeError('Wrong effective implementation for '+name)
        paths[name] = path.relative_to(ROOT).as_posix()
    return paths


def code_hashes():
    effective_profile()
    hashes = previous.code_hashes()
    paths = list((ROOT/'development/implementation_repairs/src/differential_feedback').glob('*.py'))
    paths += [ROOT/'scripts'/name for name in (
        'run_fresh_swt20.py','run_fresh_swt20.ps1','run_revision_limited_lite100.py','revision_limited_workflow.py',
        'revision_study_ledger.py','run_matched_repeats.py','audit_fresh_swt_batch.py')]
    paths += [ROOT/f'prompts/{arm}_{phase}_issue_only_v37.txt'
              for arm in ('target','pair') for phase in ('generation','revision')]
    hashes.update({p.relative_to(ROOT).as_posix():digest(p) for p in paths})
    return hashes


def prior_finances():
    result = {}
    for path in sorted((ROOT/'runs').rglob('ledger.jsonl')):
        if path.parent == DIRECTORY:
            continue
        state = RevisionStudyLedger(path, max_calls=2400, max_cost_usd=10).state()
        if state.pending_id is not None:
            raise RuntimeError('A prior request has an unreconciled charge; no paid testing may start')
        result[path.relative_to(ROOT).as_posix()] = dict(sha256=digest(path), **asdict(state))
    total = sum(s['cost_usd'] for s in result.values())
    development = result.get('runs/generation/ledger.jsonl', {}).get('cost_usd', 0.)
    if total+STUDY_CAP_USD > AUTHORIZED_COMBINED_USD+1e-9:
        raise RuntimeError('New allowance exceeds the authorized combined testing amount')
    if development+STUDY_CAP_USD > AUTHORIZED_DEVELOPMENT_USD+1e-9:
        raise RuntimeError('New allowance exceeds the authorized development testing amount')
    return dict(ledgers=result, prior_local_budget_consumed_usd=total,
                prior_development_budget_consumed_usd=development,
                combined_authorization_usd=AUTHORIZED_COMBINED_USD,
                development_authorization_usd=AUTHORIZED_DEVELOPMENT_USD,
                note='Local conservative accounting, not provider-billed usage; prior HTTP503 allowance remains included.')


def initial_requests(bundle):
    checks = []
    for item, arm in order(bundle):
        prefix = 'target' if arm == 'baseline' else 'pair'
        schema = json.loads((ROOT/f"schemas/{'target' if arm=='baseline' else 'pair_joint'}_candidate.schema.json").read_bytes())
        payload, preview = prepare_request(PublicIssueContext(**item['public_issue']),
            bundle['prompts'][prefix+'_generation'], schema, CONFIG,
            source_context=item['source_context'],
            format_name='target_candidate' if arm=='baseline' else 'pair_candidate')
        if set(json.loads(payload['input'])) != {'public_issue','buggy_source_context'}:
            raise RuntimeError('Initial request includes unexpected history or private metadata')
        if any(k in payload for k in ('previous_response_id','conversation','messages')):
            raise RuntimeError('Initial request includes conversation linkage')
        checks.append(dict(instance_id=item['public_issue']['instance_id'], arm=arm,
                           request_sha256=preview['request_sha256'],
                           conservative_input_token_estimate=preview['conservative_input_token_estimate']))
    return checks


def immutable_save(path, value):
    if path.exists():
        if json.loads(path.read_bytes()) != value:
            raise RuntimeError('Existing frozen preparation differs: '+str(path))
        return
    save(path, value)


def freeze():
    if BUNDLE.exists() and (DIRECTORY/'ready.json').exists():
        load_bundle()
        print(json.dumps({'prepared':True,'already_frozen':True,'api_calls':0})); return
    if (DIRECTORY/'ledger.jsonl').exists() or list((DIRECTORY/'generation').glob('*.json')):
        raise RuntimeError('Cannot freeze after paid activity')
    if not audit_preparation()['environment_ready']:
        raise RuntimeError('Finish environment qualification first')
    cohort = json.loads(COHORT.read_bytes())
    readiness = json.loads((PREPARATION/'readiness.json').read_bytes())
    if len(cohort['issues']) != ISSUE_COUNT or cohort['readiness_sha256'] != digest(PREPARATION/'readiness.json'):
        raise RuntimeError('Cohort/readiness binding differs')
    source_metadata = PREPARATION.parent/'canonical-candidates.json'
    metadata = {r['instance_id']:r for r in json.loads(source_metadata.read_bytes())}
    issues = []
    selected_rows = []
    for selected in cohort['issues']:
        ident = selected['instance_id']; row = metadata[ident]
        report_path = PREPARATION/'environments'/f'{ident}.json'
        report = json.loads(report_path.read_bytes())
        context_path = PREPARATION/'contexts'/f'{ident}.json'
        context = json.loads(context_path.read_bytes())
        public = {k:row[k] for k in ('instance_id','repo','base_commit','problem_statement')}
        validate_source_context(context, PublicIssueContext(**public))
        if digest(report_path) != selected['report_sha256'] or digest(context_path) != selected['context_sha256']:
            raise RuntimeError('Selected environment/context differs')
        issues.append(dict(public_issue=public, image_id=selected['image_id'], source_context=context,
                           environment_sha256=digest(report_path), context_sha256=digest(context_path),
                           production_patch_sha256=report['production_patch_sha256']))
        selected_rows.append(row)
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    immutable_save(METADATA, selected_rows)
    bundle = dict(study_id='fresh_swt20_20261129_v1', issues=issues, analysis_label=ANALYSIS_LABEL,
                  model_config=asdict(CONFIG), limits=asdict(LIMITS), prompts=prompts(),
                  validation_profile='v37', implementation_profile=effective_profile(),
                  stopping_policy=stopping_policy(), implementation_sha256=code_hashes(),
                  cohort_sha256=digest(COHORT), preparation_readiness_sha256=digest(PREPARATION/'readiness.json'),
                  metadata_sha256=digest(METADATA), source_metadata_sha256=digest(source_metadata),
                  study_spend_cap_usd=STUDY_CAP_USD, maximum_calls=ARM_COUNT*MAX_REQUESTS,
                  maximum_algorithm_cost_usd=ARM_COUNT*LIMITS.max_cost_usd,
                  financial_snapshot=prior_finances(),
                  evaluation_barrier='All 40 new arm generations finish and audit before any fixed evaluation.',
                  qualification='Development cohort; fresh requests, not an independent held-out final study.')
    checks = initial_requests(bundle)
    if len(checks) != ARM_COUNT:
        raise RuntimeError('Wrong number of initial request checks')
    for relative, expected in bundle['implementation_sha256'].items():
        path = ROOT/relative; destination = DIRECTORY/'frozen-source'/relative
        if digest(path) != expected:
            raise RuntimeError('Source changed during freeze')
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists() and destination.read_bytes() != path.read_bytes():
            raise RuntimeError('Frozen source already differs')
        if not destination.exists():
            destination.write_bytes(path.read_bytes())
    immutable_save(BUNDLE, bundle)
    immutable_save(DIRECTORY/'initial-request-checks.json', checks)
    immutable_save(DIRECTORY/'ready.json', dict(frozen_inputs_sha256=digest(BUNDLE), issues=ISSUE_COUNT,
         arms=ARM_COUNT, initial_request_checks_sha256=digest(DIRECTORY/'initial-request-checks.json'),
         api_calls_during_preparation=0, stopping_policy=stopping_policy(), study_spend_cap_usd=STUDY_CAP_USD))
    load_bundle()
    print(json.dumps({'prepared':True,'issues':ISSUE_COUNT,'arms':ARM_COUNT,'study_cap_usd':STUDY_CAP_USD,'api_calls':0}))


def load_bundle():
    effective_profile()
    ready = json.loads((DIRECTORY/'ready.json').read_bytes())
    if digest(BUNDLE) != ready['frozen_inputs_sha256']:
        raise RuntimeError('Frozen study inputs changed')
    bundle = json.loads(BUNDLE.read_bytes())
    if (bundle['cohort_sha256'] != digest(COHORT) or bundle['metadata_sha256'] != digest(METADATA)
            or bundle['preparation_readiness_sha256'] != digest(PREPARATION/'readiness.json')
            or bundle['source_metadata_sha256'] != digest(PREPARATION.parent/'canonical-candidates.json')):
        raise RuntimeError('Frozen cohort/reference metadata changed')
    if bundle['implementation_sha256'] != code_hashes() or bundle['prompts'] != prompts():
        raise RuntimeError('Frozen implementation/prompts changed; preserve this study')
    for relative, expected in bundle['implementation_sha256'].items():
        if digest(DIRECTORY/'frozen-source'/relative) != expected:
            raise RuntimeError('Archived implementation changed')
    if (len(bundle['issues']) != ISSUE_COUNT or bundle['model_config'] != asdict(CONFIG)
            or bundle['limits'] != asdict(LIMITS) or bundle['stopping_policy'] != stopping_policy()
            or bundle['study_spend_cap_usd'] != STUDY_CAP_USD
            or bundle['maximum_calls'] != ARM_COUNT*MAX_REQUESTS
            or bundle['maximum_algorithm_cost_usd'] != ARM_COUNT*LIMITS.max_cost_usd
            or bundle['analysis_label'] != ANALYSIS_LABEL):
        raise RuntimeError('Study model/stopping configuration differs')
    if bundle['financial_snapshot'] != prior_finances():
        raise RuntimeError('Prior spending changed; review combined accounting before proceeding')
    if digest(DIRECTORY/'initial-request-checks.json') != ready['initial_request_checks_sha256']:
        raise RuntimeError('Initial-request checks changed')
    if json.loads((DIRECTORY/'initial-request-checks.json').read_bytes()) != initial_requests(bundle):
        raise RuntimeError('Fresh initial requests differ')
    cohort = json.loads(COHORT.read_bytes())
    metadata = {r['instance_id']:r for r in json.loads(METADATA.read_bytes())}
    if [i['public_issue']['instance_id'] for i in bundle['issues']] != [i['instance_id'] for i in cohort['issues']]:
        raise RuntimeError('Frozen issue order differs from the selected cohort')
    for item, selected in zip(bundle['issues'], cohort['issues']):
        ident = item['public_issue']['instance_id']
        if digest(PREPARATION/'environments'/f'{ident}.json') != item['environment_sha256']:
            raise RuntimeError('Prepared environment binding changed')
        row = metadata[ident]
        if (item['public_issue'] != {k:row[k] for k in ('instance_id','repo','base_commit','problem_statement')}
                or item['image_id'] != selected['image_id']
                or item['production_patch_sha256'] != sha256(row['patch'].encode()).hexdigest()
                or item['source_context'] != json.loads((PREPARATION/'contexts'/f'{ident}.json').read_bytes())
                or item['context_sha256'] != selected['context_sha256']):
            raise RuntimeError('Frozen public/context/image/reference binding differs')
        validate_source_context(item['source_context'], PublicIssueContext(**item['public_issue']))
    return bundle

# Reused helper bodies below remain identical to the revision-limited runner,
# except explicit cohort denominators in evaluate and added generation progress.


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
        print(json.dumps({'phase':'progress','completed_arms':sum(run_path(i,a).exists() for i,a in order(bundle)),'total_arms':ARM_COUNT,'local_budget_consumed_usd':state.cost_usd,'study_cap_usd':ledger.max_cost_usd}),flush=True)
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
    if barrier['frozen_inputs_sha256']!=digest(BUNDLE) or len(barrier['runs'])!=ARM_COUNT:raise ValueError('all-generation barrier missing')
    metadata={row['instance_id']:row for row in json.loads(METADATA.read_bytes())};rows=[]
    for item,arm in order(bundle):
        path=run_path(item,arm);relative=path.relative_to(DIRECTORY).as_posix()
        if digest(path)!=barrier['runs'][relative]:raise ValueError('generation source changed')
        data=json.loads(path.read_bytes());audited=audit_bound_run(data,item,arm,bundle);ident=item['public_issue']['instance_id']
        output=DIRECTORY/'results'/f'{ident}-{arm}.json'
        print(json.dumps({'evaluating':ident,'arm':arm,'completed':len(rows),'total':ARM_COUNT}),flush=True)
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
    save(DIRECTORY/'summary.json',{'study_id':bundle['study_id'],'issues_per_arm':ISSUE_COUNT,'integrity':integrity,
        'successes':{a:sum(r['success'] for r in rows if r['arm']==a) for a in ('baseline','differential')},
        'stopping_policy':bundle['stopping_policy'],'analysis_label':bundle['analysis_label'],'study_spend_cap_usd':bundle['study_spend_cap_usd'],'paired_comparison':comparison,'by_repository':repository_comparison(bundle,rows),'metrics':metrics,'rows':rows,'independent_quality_review':'not_supplied',
        'control_applicability':'Observed passing/reviewed controls only; failure to generate a control does not prove an issue admits none.'})


# Additional independence checks wrap, rather than alter, the inherited replay.
_inherited_paid_audit = audit_paid_runs


def audit_paid_runs(bundle, *, require_complete):
    integrity = _inherited_paid_audit(bundle, require_complete=require_complete)
    ledger_path = DIRECTORY/'ledger.jsonl'
    events = [json.loads(line) for line in ledger_path.read_bytes().splitlines()] if ledger_path.exists() else []
    response_ids = [e['response_id'] for e in events if e['kind']=='settle']
    if len(response_ids) != len(set(response_ids)):
        raise RuntimeError('Provider response ID reused within the fresh study')
    prior_ids = set()
    for relative in bundle['financial_snapshot']['ledgers']:
        for line in (ROOT/relative).read_bytes().splitlines():
            event = json.loads(line)
            if event['kind']=='settle':
                prior_ids.add(event['response_id'])
    if set(response_ids) & prior_ids:
        raise RuntimeError('Provider response ID reused from a prior study')
    checks = {(c['instance_id'],c['arm']):c['request_sha256'] for c in
              json.loads((DIRECTORY/'initial-request-checks.json').read_bytes())}
    for item, arm in order(bundle):
        path = run_path(item, arm)
        if path.exists():
            data = json.loads(path.read_bytes())
            first = next(e for e in data['attempts'] if e['kind']=='generation')
            if first['request_sha256'] != checks[item['public_issue']['instance_id'],arm]:
                raise RuntimeError('Actual initial request differs from the frozen fresh request')
    return integrity


def preflight(bundle):
    ids = sorted({i['image_id'] for i in bundle['issues']})
    with ThreadPoolExecutor(max_workers=4) as pool:
        checks = list(pool.map(inspect_local_image, ids))
    if len(ids) != ISSUE_COUNT or not all(c.get('ok') for c in checks):
        raise RuntimeError('A pinned Linux environment is unavailable; no requests sent')
    audit_paid_runs(bundle, require_complete=False)
    return dict(images=len(ids), all_available=True, api_calls=0)


def audit_results(bundle):
    integrity = audit_paid_runs(bundle, require_complete=True)
    barrier = json.loads((DIRECTORY/'generation-complete.json').read_bytes())
    if barrier['frozen_inputs_sha256'] != digest(BUNDLE) or len(barrier['runs']) != ARM_COUNT:
        raise RuntimeError('All-generation barrier differs')
    summary = json.loads((DIRECTORY/'summary.json').read_bytes())
    rows = []
    for item, arm in order(bundle):
        path = run_path(item,arm); ident = item['public_issue']['instance_id']
        if digest(path) != barrier['runs'][path.relative_to(DIRECTORY).as_posix()]:
            raise RuntimeError('Generation record changed after the barrier')
        data = json.loads(path.read_bytes())
        audited = audit_bound_run(data,item,arm,bundle)
        expected = dict(instance_id=ident,arm=arm,source_run_sha256=digest(path),
                        frozen_inputs_sha256=digest(BUNDLE),image_id=item['image_id'],
                        base_commit=item['public_issue']['base_commit'],fixed_patch_sha256=item['production_patch_sha256'],
                        accepted=audited.generation_accepted)
        row = json.loads((DIRECTORY/'results'/f'{ident}-{arm}.json').read_bytes())
        validate_cached_result(row,expected); rows.append(row)
        if row['success']:
            target = final_generation_attempt(data)['analysis']['candidate']['target_test'].encode('utf-8')
            if (DIRECTORY/'exports'/ident/arm/'test_generated.py').read_bytes() != target:
                raise RuntimeError('Export differs from accepted final target')
    successes = {a:sum(r['success'] for r in rows if r['arm']==a) for a in ('baseline','differential')}
    by_repo = repository_comparison(bundle,rows)
    comparison = {k:sum(group['paired_comparison'][k] for group in by_repo.values())
                  for k in ('both','baseline_only','paired_only','neither')}
    if (summary['rows'] != rows or summary['successes'] != successes or summary['integrity'] != integrity
            or summary['by_repository'] != by_repo or summary['paired_comparison'] != comparison
            or summary['issues_per_arm'] != ISSUE_COUNT):
        raise RuntimeError('Summary differs from bound results')
    for arm in ('baseline','differential'):
        runs = [json.loads(run_path(i,arm).read_bytes()) for i in bundle['issues']]
        if summary['metrics'][arm]['model_calls'] != sum(r['usage']['calls'] for r in runs):
            raise RuntimeError('Summary model calls differ')
        if abs(summary['metrics'][arm]['estimated_cost_usd']-sum(r['usage']['cost_usd'] for r in runs))>1e-9:
            raise RuntimeError('Summary cost differs')
    return dict(audit_passed=True,issues=ISSUE_COUNT,arms=ARM_COUNT,successes=successes,
                paired_comparison=comparison,integrity=integrity)


def preview(bundle):
    state = _study_ledger(bundle).state()
    return dict(prepared=True,issues=ISSUE_COUNT,arms=ARM_COUNT,
                completed_arms=sum(run_path(i,a).exists() for i,a in order(bundle)),
                completed_evaluations=len(list((DIRECTORY/'results').glob('*.json'))),
                stopping_policy=stopping_policy(),study_cap_usd=STUDY_CAP_USD,
                maximum_algorithm_cost_usd=bundle['maximum_algorithm_cost_usd'],
                worst_case_completion_funded=bundle['maximum_algorithm_cost_usd']<=STUDY_CAP_USD,
                budget_note='The $3 global cap is a safety ceiling, not a completion guarantee; no separate per-issue spending/call cutoff.',
                current_local_budget_consumed_usd=state.cost_usd,pending_id=state.pending_id,
                ledger_calls=state.calls,api_calls_this_preview=0)


def main():
    if (ROOT / "runs/storage-recovery/cancel-fresh-20261129/CANCELLED.json").exists():
        raise SystemExit("Fresh 20/100 batches were cancelled by the user; use the original 100-issue study.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['freeze','preview','preflight','generate','evaluate','run','audit'])
    parser.add_argument('--provider-limit-confirmed',action='store_true')
    args = parser.parse_args()
    if args.phase in {'generate','run'} and not args.provider_limit_confirmed:
        parser.error('Paid execution requires the confirmed provider-limit flag; no request sent')
    if args.phase=='freeze':
        freeze(); return
    bundle = load_bundle()
    if args.phase=='preview':
        print(json.dumps(preview(bundle),indent=2)); return
    if args.phase=='preflight':
        print(json.dumps(preflight(bundle),indent=2)); return
    if args.phase=='audit':
        result = audit_results(bundle) if (DIRECTORY/'summary.json').exists() else dict(
            prepared=True,integrity=audit_paid_runs(bundle,require_complete=False),api_calls=0)
        print(json.dumps(result,indent=2)); return
    lock = DIRECTORY/'execution.lock'
    handle = os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    try:
        save(DIRECTORY/'status.json',dict(phase=args.phase,state='running'))
        if args.phase in {'generate','run'}:
            preflight(bundle)
            generate(bundle)
        if args.phase in {'evaluate','run'}:
            evaluate(bundle)
            result = audit_results(bundle)
            save(DIRECTORY/'postrun-verification.json',result)
            print(json.dumps(result,indent=2),flush=True)
        save(DIRECTORY/'status.json',dict(phase=args.phase,state='finished',
             generation_complete=(DIRECTORY/'generation-complete.json').exists(),
             evaluation_complete=(DIRECTORY/'postrun-verification.json').exists()))
    except BaseException as exc:
        save(DIRECTORY/'status.json',dict(phase=args.phase,state='stopped',error=str(exc)[-1800:],
             note='Preserve records. Unknown charges or unattributed replies block paid resumption; no automatic retries.'))
        raise
    finally:
        os.close(handle); lock.unlink()


if __name__=='__main__':
    main()
