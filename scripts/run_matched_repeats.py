"""Fresh repeats of the two frozen protocols; no prior answers enter requests.

Only output routing and study-wide accounting are adapted. Candidate generation,
revision, review, schemas and per-issue stopping remain the source protocols.
Complete every new generation before evaluating any repeated target on a fix.
"""
import argparse
from copy import deepcopy
from dataclasses import asdict
from decimal import Decimal, ROUND_DOWN
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'scripts'))
import run_final_lite100 as limited
import run_revision_limited_lite100 as revision
from revision_study_ledger import RevisionStudyLedger
from differential_feedback.container_plan import inspect_local_image,ContainerPlan
from differential_feedback.dataset import PublicIssueContext
from differential_feedback.models import PairObservation
from differential_feedback.spend_ledger import DurableSender,SpendLedger

POLICIES=('limited','revision_limited')
SOURCES={'limited':limited,'revision_limited':revision}
CEILING=10.0
DEFAULT_ID='matched_repeat_20261128_r2'


def digest(path):return sha256(Path(path).read_bytes()).hexdigest()


def save(path,value):
    """A process interruption cannot leave a half-written completed run."""
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_name(path.name+'.tmp')
    with temporary.open('w',encoding='utf-8',newline='\n') as handle:
        handle.write(json.dumps(value,indent=2,ensure_ascii=False)+'\n');handle.flush();os.fsync(handle.fileno())
    os.replace(temporary,path)


class Campaign:
    def __init__(self,repeat_id=DEFAULT_ID,*,directory=None,sender_factory=DurableSender):
        if not re.fullmatch(r'matched_repeat_[A-Za-z0-9_-]+',repeat_id):raise ValueError('invalid repeat identifier')
        self.ident=repeat_id
        self.directory=Path(directory) if directory is not None else ROOT/'runs/final-evaluation'/repeat_id
        self.sender_factory=sender_factory;self._runtimes={}

    def child(self,policy):
        if policy not in POLICIES:raise ValueError('unknown repeat policy')
        return self.directory/policy

    def hashes(self):
        hashes={}
        for policy in POLICIES:hashes.update(SOURCES[policy].code_hashes())
        hashes[Path(__file__).resolve().relative_to(ROOT).as_posix()]=digest(__file__)
        return hashes

    def prepare(self):
        if (self.directory/'ready.json').exists():
            self.protocol()
            for policy in POLICIES:self.load_child(policy)
            print('Repeat inputs already frozen; no model calls.');return
        if any((self.child(p)/'ledger.jsonl').exists() or list((self.child(p)/'generation').glob('*.json')) for p in POLICIES):
            raise RuntimeError('cannot prepare after paid repeat activity')
        parents={p:SOURCES[p].load_bundle() for p in POLICIES}
        assert parents['limited']['issues']==parents['revision_limited']['issues']
        prior=0.;bindings={};preserved={}
        for policy in POLICIES:
            source=SOURCES[policy]
            if (source.DIRECTORY/'execution.lock').exists():raise RuntimeError('source experiment is still running')
            ledger=(SpendLedger(source.DIRECTORY/'ledger.jsonl',max_calls=800,max_cost_usd=10)
                if policy=='limited' else source._study_ledger(parents[policy]))
            state=ledger.state();summary=json.loads((source.DIRECTORY/'summary.json').read_bytes())
            if state.pending_id is not None or state.calls!=summary['integrity']['ledger_calls'] \
                    or abs(state.cost_usd-summary['integrity']['estimated_cost_usd'])>1e-9:
                raise RuntimeError('source usage is not settled and bound')
            prior+=state.cost_usd
            bindings[policy]={name:digest(source.DIRECTORY/name) for name in ('frozen-inputs.json','summary.json','ledger.jsonl')}
            preserved[policy]={p.relative_to(source.DIRECTORY).as_posix():digest(p)
                for p in source.DIRECTORY.rglob('*') if p.is_file()}
        available=float((Decimal(str(CEILING))-Decimal(str(prior))).quantize(Decimal('.01'),rounding=ROUND_DOWN))
        if available<=0:raise RuntimeError('existing final-study allowance is exhausted')
        hashes=self.hashes()
        protocol={'version':1,'repeat_id':self.ident,'repeat_index':2,'issues_per_policy':100,'arms_per_policy':200,
            'policies':list(POLICIES),'generation_order':'limited batch then revision-limited batch; original alternating arm order within each batch',
            'fresh_generation':True,'reuse_prior_candidates':False,'prior_final_cost_usd':prior,
            'combined_final_ceiling_usd':CEILING,'shared_repeat_ceiling_usd':available,
            'accounting':'One shared repeat allowance across two separate ledgers; check full-arm envelope before starting each arm.',
            'evaluation_barrier':'All 400 new arm generations must complete and audit before any new fixed evaluation.',
            'sources':bindings,'implementation_sha256':hashes,
            'qualification':'Replications on the same cohort after prior outcomes were known; not a new unseen cohort.'}
        self.directory.mkdir(parents=True,exist_ok=True)
        save(self.directory/'source-preservation.json',preserved)
        protocol['source_preservation_sha256']=digest(self.directory/'source-preservation.json')
        save(self.directory/'protocol.json',protocol)
        inputs={}
        for policy,parent in parents.items():
            child=self.child(policy);source=SOURCES[policy]
            for subdir in ('environments','contexts'):
                for path in (source.DIRECTORY/subdir).glob('*.json'):
                    target=child/subdir/path.name;target.parent.mkdir(parents=True,exist_ok=True)
                    if target.exists() and target.read_bytes()!=path.read_bytes():raise RuntimeError('repeat setup differs')
                    if not target.exists():shutil.copyfile(path,target)
            bundle=deepcopy(parent)
            bundle.update(study_id=self.ident+'_'+policy,implementation_sha256=hashes,
                maximum_cost_usd=available,study_spend_cap_usd=available,
                repeat={'policy':policy,'protocol_sha256':digest(self.directory/'protocol.json'),
                    'source_inputs_sha256':bindings[policy]['frozen-inputs.json'],
                    'accounting_override':'Shared campaign allowance only; original per-issue protocol unchanged.'})
            save(child/'frozen-inputs.json',bundle)
            inputs[policy]=digest(child/'frozen-inputs.json')
            for relative,expected in hashes.items():
                path=ROOT/relative;target=child/'frozen-source'/relative
                if digest(path)!=expected:raise RuntimeError('code changed while freezing repeats')
                target.parent.mkdir(parents=True,exist_ok=True)
                if target.exists() and target.read_bytes()!=path.read_bytes():raise RuntimeError('repeat archive differs')
                if not target.exists():shutil.copyfile(path,target)
            save(child/'ready.json',{'frozen_inputs_sha256':inputs[policy],'issues':100,'arms':200,
                'shared_repeat_ceiling_usd':available,'fresh_generation':True,'api_calls_during_preparation':0})
        save(self.directory/'ready.json',{'protocol_sha256':digest(self.directory/'protocol.json'),'inputs':inputs})
        print(json.dumps({'prepared':True,'repeat_id':self.ident,'new_arm_runs':400,'prior_final_cost_usd':prior,
            'shared_repeat_ceiling_usd':available,'new_api_calls':0}),flush=True)

    def protocol(self):
        ready=json.loads((self.directory/'ready.json').read_bytes())
        if digest(self.directory/'protocol.json')!=ready['protocol_sha256']:raise RuntimeError('repeat protocol changed')
        protocol=json.loads((self.directory/'protocol.json').read_bytes())
        if protocol['repeat_id']!=self.ident or protocol['combined_final_ceiling_usd']!=CEILING \
                or protocol['implementation_sha256']!=self.hashes():raise RuntimeError('repeat protocol/code binding changed')
        if digest(self.directory/'source-preservation.json')!=protocol['source_preservation_sha256']:
            raise RuntimeError('source preservation manifest changed')
        for policy in POLICIES:
            for name,expected in protocol['sources'][policy].items():
                if digest(SOURCES[policy].DIRECTORY/name)!=expected:raise RuntimeError('source experiment changed')
        return protocol

    def load_child(self,policy):
        protocol=self.protocol();path=self.child(policy)/'frozen-inputs.json'
        ready=json.loads((self.directory/'ready.json').read_bytes())
        if digest(path)!=ready['inputs'][policy]:raise RuntimeError('repeat inputs changed')
        bundle=json.loads(path.read_bytes());source=SOURCES[policy]
        parent=json.loads(source.BUNDLE.read_bytes())
        if digest(source.METADATA)!=bundle['metadata_sha256'] or digest(source.SELECTION)!=bundle['selection_sha256']:
            raise RuntimeError('benchmark metadata or declared cohort changed')
        for key in ('issues','model_config','limits','prompts','selection_sha256','metadata_sha256','validation_profile'):
            if bundle[key]!=parent[key]:raise RuntimeError('repeat changed frozen method inputs: '+key)
        if bundle['implementation_sha256']!=protocol['implementation_sha256'] or bundle['study_spend_cap_usd']!=protocol['shared_repeat_ceiling_usd']:
            raise RuntimeError('repeat accounting/code binding changed')
        for item in bundle['issues']:
            ident=item['public_issue']['instance_id']
            if digest(self.child(policy)/'environments'/f'{ident}.json')!=item['environment_sha256']:
                raise RuntimeError('repeat environment binding changed')
        return bundle

    def usage(self):
        states={policy:self.ledger(policy).state() for policy in POLICIES}
        if any(s.pending_id is not None for s in states.values()):raise RuntimeError('uncertain repeat charge; no further requests')
        return states

    def ledger(self,policy):
        campaign=self
        protocol=json.loads((self.directory/'protocol.json').read_bytes())
        cap=protocol['shared_repeat_ceiling_usd']
        maximum=800 if policy=='limited' else 2400
        class SharedLedger(RevisionStudyLedger):
            def reserve(self,issue_id,request_sha256,estimate):
                states=campaign.usage()
                if sum(s.cost_usd for s in states.values())+estimate>cap:
                    raise RuntimeError('shared repeat spending allowance exhausted; do not retry')
                return super().reserve(issue_id,request_sha256,estimate)
        return SharedLedger(self.child(policy)/'ledger.jsonl',max_calls=maximum,max_cost_usd=cap)

    def runtime(self,policy):
        if policy in self._runtimes:return self._runtimes[policy]
        source=SOURCES[policy];name='_matched_repeat_'+policy
        spec=importlib.util.spec_from_file_location(name,source.__file__)
        module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
        module.DIRECTORY=self.child(policy);module.BUNDLE=module.DIRECTORY/'frozen-inputs.json'
        module.load_bundle=lambda:self.load_child(policy)
        module.code_hashes=self.hashes
        def ledger_factory(path,**options):
            if Path(path)!=module.DIRECTORY/'ledger.jsonl':raise RuntimeError('wrong repeat ledger path')
            if options.get('max_calls')!=(800 if policy=='limited' else 2400):raise RuntimeError('unexpected source journal envelope')
            return self.ledger(policy)
        module.SpendLedger=ledger_factory
        if policy=='revision_limited':module._study_ledger=lambda bundle:self.ledger(policy)
        self._runtimes[policy]=module
        return module

    def preflight(self):
        ids={item['image_id'] for policy in POLICIES for item in self.load_child(policy)['issues']}
        with ThreadPoolExecutor(max_workers=4) as pool:checks=list(pool.map(inspect_local_image,sorted(ids)))
        if not all(check.get('ok') for check in checks):raise RuntimeError('missing frozen Docker image; no requests sent')
        self.usage()
        return len(ids)

    def generate_arm(self,policy,item,arm,bundle,key):
        module=self.runtime(policy);protocol=self.protocol()
        remaining=protocol['shared_repeat_ceiling_usd']-sum(s.cost_usd for s in self.usage().values())
        if remaining<module.LIMITS.max_cost_usd+1e-6:
            raise RuntimeError('Shared allowance cannot cover the next complete arm; stopped between arms. Preserve partial data.')
        issue=PublicIssueContext(**item['public_issue']);plan=ContainerPlan(item['image_id'])
        sender=self.sender_factory(self.ledger(policy),issue.instance_id,module.CONFIG,key,archive_requests=True)
        prefix='target' if arm=='baseline' else 'pair'
        schema=json.loads((ROOT/f"schemas/{'target' if arm=='baseline' else 'pair_joint'}_candidate.schema.json").read_bytes())
        def execute_pair(candidate,number):
            return PairObservation(issue.instance_id,number,
                module.run_member(issue.repo,plan,candidate.target_test,issue.base_commit),
                module.run_member(issue.repo,plan,candidate.control_test,issue.base_commit,'control'))
        callbacks={'execute_target':lambda source,number:module.run_member(issue.repo,plan,source,issue.base_commit)} \
            if arm=='baseline' else {'execute_pair':execute_pair}
        function=module.run_baseline_with_callbacks if arm=='baseline' else module.run_issue_with_callbacks
        run=function(issue,bundle['prompts'][prefix+'_generation'],bundle['prompts'][prefix+'_revision'],schema,
            module.CONFIG,module.LIMITS,send_request=sender,source_context=item['source_context'],validation_profile='v37',**callbacks)
        data=module._jsonable(run.to_dict());module.audit_bound_run(data,item,arm,bundle)
        save(module.run_path(item,arm),data)

    def generate(self):
        self.preflight()
        bundles={p:self.load_child(p) for p in POLICIES}
        # The original paid-response audit refuses lost/unattributed calls.
        # A restarted process never replaces an interrupted paid sample.
        for policy in POLICIES:self.runtime(policy).audit_paid_runs(bundles[policy],require_complete=False)
        missing=[(p,item,arm) for p in POLICIES for item,arm in self.runtime(p).order(bundles[p])
            if not self.runtime(p).run_path(item,arm).exists()]
        key=limited._private_key(ROOT/'.env') if missing else None
        for number,(policy,item,arm) in enumerate(missing,1):
            bundle=self.load_child(policy)
            print(json.dumps({'phase':'generation','policy':policy,'issue':item['public_issue']['instance_id'],
                'arm':arm,'remaining_at_start':len(missing),'new_run_number':number}),flush=True)
            self.generate_arm(policy,item,arm,bundle,key)
        barriers={}
        for policy in POLICIES:
            module=self.runtime(policy);bundle=bundles[policy]
            module.audit_paid_runs(bundle,require_complete=True)
            barrier={'frozen_inputs_sha256':digest(module.BUNDLE),'runs':{
                module.run_path(item,arm).relative_to(module.DIRECTORY).as_posix():digest(module.run_path(item,arm))
                for item,arm in module.order(bundle)}}
            if len(barrier['runs'])!=200:raise RuntimeError('repeat generation incomplete')
            path=module.DIRECTORY/'generation-complete.json'
            if path.exists() and json.loads(path.read_bytes())!=barrier:raise RuntimeError('generation barrier changed')
            save(path,barrier);barriers[policy]=digest(path)
        save(self.directory/'all-generation-complete.json',{'protocol_sha256':digest(self.directory/'protocol.json'),'barriers':barriers})

    def evaluate(self):
        barrier=json.loads((self.directory/'all-generation-complete.json').read_bytes())
        if barrier['protocol_sha256']!=digest(self.directory/'protocol.json'):raise RuntimeError('campaign generation barrier changed')
        for policy in POLICIES:
            if digest(self.child(policy)/'generation-complete.json')!=barrier['barriers'][policy]:raise RuntimeError('repeat barrier changed')
        for policy in POLICIES:
            print(json.dumps({'phase':'evaluation','policy':policy}),flush=True)
            self.runtime(policy).evaluate(self.load_child(policy))
        self.audit()

    def audit(self):
        results={};response_sets={};first=0
        for policy in POLICIES:
            module=self.runtime(policy);bundle=self.load_child(policy)
            integrity=module.audit_paid_runs(bundle,require_complete=True)
            summary=json.loads((module.DIRECTORY/'summary.json').read_bytes())
            if summary['integrity']!=integrity:raise RuntimeError('repeat summary usage differs')
            rows=[];responses=set()
            barrier=json.loads((module.DIRECTORY/'generation-complete.json').read_bytes())
            for item,arm in module.order(bundle):
                path=module.run_path(item,arm)
                if digest(path)!=barrier['runs'][path.relative_to(module.DIRECTORY).as_posix()]:raise RuntimeError('saved generation changed')
                data=json.loads(path.read_bytes());audited=module.audit_bound_run(data,item,arm,bundle)
                initial=next(e for e in data['attempts'] if e['kind']=='generation')
                payload=json.loads(initial['request']['input'])
                if set(payload)!={'public_issue','buggy_source_context'}:raise RuntimeError('initial repeat request was not fresh')
                first+=1
                for event in data['attempts']:
                    if any(k in event['request'] for k in ('previous_response_id','conversation','messages')):raise RuntimeError('conversation linkage in repeat')
                    responses.add(event['analysis']['response_id'])
                ident=item['public_issue']['instance_id'];result=json.loads((module.DIRECTORY/'results'/f'{ident}-{arm}.json').read_bytes())
                expected={'instance_id':ident,'arm':arm,'source_run_sha256':digest(path),'frozen_inputs_sha256':digest(module.BUNDLE),
                    'image_id':item['image_id'],'base_commit':item['public_issue']['base_commit'],
                    'fixed_patch_sha256':item['production_patch_sha256'],'accepted':audited.generation_accepted}
                module.validate_cached_result(result,expected);rows.append(result)
                if result['success'] and (module.DIRECTORY/'exports'/ident/arm/'test_generated.py').read_bytes()!=module.final_generation_attempt(data)['analysis']['candidate']['target_test'].encode():
                    raise RuntimeError('repeat target export differs')
            if rows!=summary['rows'] or module.repository_comparison(bundle,rows)!=summary['by_repository']:raise RuntimeError('repeat summary differs')
            if {a:sum(r['success'] for r in rows if r['arm']==a) for a in ('baseline','differential')}!=summary['successes']:raise RuntimeError('repeat success counts differ')
            for relative,expected in bundle['implementation_sha256'].items():
                if digest(module.DIRECTORY/'frozen-source'/relative)!=expected:raise RuntimeError('repeat archive changed')
            results[policy]={'successes':summary['successes'],'paired_comparison':summary['paired_comparison'],'integrity':integrity}
            response_sets[policy]=responses
        prior_ids=set()
        for source in SOURCES.values():
            for path in (source.DIRECTORY/'generation').glob('*.json'):
                prior_ids.update(e['analysis']['response_id'] for e in json.loads(path.read_bytes())['attempts'])
        if response_sets[POLICIES[0]]&response_sets[POLICIES[1]] or any(ids&prior_ids for ids in response_sets.values()):raise RuntimeError('paid response reused across batches')
        preserved=json.loads((self.directory/'source-preservation.json').read_bytes())
        for policy in POLICIES:
            current={p.relative_to(SOURCES[policy].DIRECTORY).as_posix():digest(p) for p in SOURCES[policy].DIRECTORY.rglob('*') if p.is_file()}
            if current!=preserved[policy]:raise RuntimeError('an earlier experiment changed')
        protocol=self.protocol();cost=sum(r['integrity']['estimated_cost_usd'] for r in results.values())
        if cost>protocol['shared_repeat_ceiling_usd']:raise RuntimeError('shared allowance exceeded')
        report={'verified':True,'repeat_id':self.ident,'new_initial_requests_without_history':first,'results':results,
            'repeat_estimated_cost_usd':cost,'all_final_studies_estimated_cost_usd':protocol['prior_final_cost_usd']+cost,
            'prior_files_unchanged':True,'provider_responses_reused':0,'independent_quality_review':'not_supplied'}
        save(self.directory/'summary.json',report)
        print(json.dumps(report),flush=True)
        return report

    def status(self):
        print(json.dumps({'repeat_id':self.ident,'counts':{p:{'generation':len(list((self.child(p)/'generation').glob('*.json'))),
            'evaluation':len(list((self.child(p)/'results').glob('*.json')))} for p in POLICIES},
            'complete':(self.directory/'summary.json').exists(),'running':(self.directory/'execution.lock').exists()}))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['prepare','preflight','run','audit','status'])
    parser.add_argument('--repeat-id',default=DEFAULT_ID)
    parser.add_argument('--provider-limit-confirmed',action='store_true')
    args=parser.parse_args();campaign=Campaign(args.repeat_id)
    if args.phase=='prepare':campaign.prepare();return
    if args.phase=='status':campaign.status();return
    if args.phase=='preflight':print(json.dumps({'local_images':campaign.preflight(),'new_api_calls':0}));return
    if args.phase=='run' and not args.provider_limit_confirmed:parser.error('paid repeats require provider-limit confirmation')
    campaign.protocol()
    lock=campaign.directory/'execution.lock';handle=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    try:
        if args.phase=='run':campaign.generate();campaign.evaluate()
        else:campaign.audit()
    finally:os.close(handle);lock.unlink()


if __name__=='__main__':main()
