"""One explicit transport-error recovery, without editing a frozen method.

The actual journal remains append-only. A read-only response-audit projection
omits only the specifically verified HTTP 503 request that returned no output.
Its full reservation remains debited in the real financial journal and reports.
No candidate, review, outcome, prompt or per-issue limit is replaced or relaxed.
"""
from decimal import Decimal,ROUND_DOWN
import argparse
import json
import os
from pathlib import Path
import shutil

from run_matched_repeats import Campaign,POLICIES,SOURCES,ROOT,digest,save
from revision_study_ledger import RevisionStudyLedger
from differential_feedback.spend_ledger import DurableSender

REQUEST_ID='50be92e5b6944cd09cb21e7489cc2e9a'
POLICY='revision_limited'
ISSUE='mwaskom__seaborn-3407'


class AuditOnlyLedger(RevisionStudyLedger):
    def reserve(self,*args,**kwargs):raise RuntimeError('audit view cannot send paid requests')
    def settle(self,*args,**kwargs):raise RuntimeError('audit view cannot settle requests')
    def reconcile_pending(self,*args,**kwargs):raise RuntimeError('audit view cannot reconcile charges')


class RecoveryCampaign(Campaign):
    @property
    def recovery(self):return self.directory/'recovery-503'

    def manifest(self):
        ready=json.loads((self.recovery/'ready.json').read_bytes())
        path=self.recovery/'manifest.json'
        if digest(path)!=ready['manifest_sha256']:raise RuntimeError('recovery manifest changed')
        m=json.loads(path.read_bytes())
        if digest(__file__)!=m['adapter_sha256']:raise RuntimeError('recovery adapter changed')
        return m

    def protocol(self):
        p=super().protocol();self.manifest();return p

    def validate_failed_request(self,m,*,require_reconciled=False):
        directory=self.child(POLICY);archive=directory/'request_records'
        for kind in ('request','failure'):
            if digest(archive/f'{REQUEST_ID}.{kind}.json')!=m[kind+'_archive_sha256']:
                raise RuntimeError('failed request archive changed')
        if (archive/f'{REQUEST_ID}.response.json').exists():raise RuntimeError('a response exists; never replace it')
        failure=json.loads((archive/f'{REQUEST_ID}.failure.json').read_bytes())
        request=json.loads((archive/f'{REQUEST_ID}.request.json').read_bytes())
        payload=json.loads(request['payload']['input'])
        if failure.get('http_status')!=503 or failure.get('issue_id')!=ISSUE \
                or request['request_sha256']!=m['request_sha256'] \
                or set(payload)!={'public_issue','buggy_source_context'} \
                or payload['public_issue'].get('instance_id')!=ISSUE:
            raise RuntimeError('recovery is restricted to the recorded initial-generation HTTP 503')
        path=directory/'ledger.jsonl';raw=path.read_bytes()
        if digest_bytes(raw[:m['ledger_prefix_bytes']])!=m['ledger_prefix_sha256']:
            raise RuntimeError('original journal prefix changed')
        events=[json.loads(line) for line in raw.decode('utf-8').splitlines()]
        reserves=[e for e in events if e['kind']=='reserve' and e['request_id']==REQUEST_ID]
        reconciled=[e for e in events if e['kind']=='manual_reconcile' and e['request_id']==REQUEST_ID]
        if len(reserves)!=1 or reserves[0]['estimated_cost_usd']!=m['conservative_debit_usd']:
            raise RuntimeError('failed-request reservation differs')
        if any(e['kind']=='settle' and e['request_id']==REQUEST_ID for e in events):
            raise RuntimeError('failure cannot be treated as a completed response')
        if len(reconciled)>1 or (require_reconciled and len(reconciled)!=1):raise RuntimeError('recovery charge not reconciled')
        if reconciled and (reconciled[0]['provider_charge_status']!='unknown' \
                or reconciled[0]['budget_debit_usd']!=m['conservative_debit_usd']):
            raise RuntimeError('unknown charge was not conservatively retained')
        for relative,expected in m['completed_generation_sha256'].items():
            if digest(self.directory/relative)!=expected:raise RuntimeError('a completed arm changed')
        for relative,expected in m['provider_evidence_sha256'].items():
            if digest(self.recovery/relative)!=expected:raise RuntimeError('provider evidence changed')
        return events

    def prepare_recovery(self,evidence_paths):
        # Preparation is read-only to the real financial journal and experiments.
        if (self.recovery/'ready.json').exists():self.manifest();return
        p=Campaign.protocol(self)
        if (self.directory/'execution.lock').exists():raise RuntimeError('campaign is still running')
        directory=self.child(POLICY);archive=directory/'request_records'
        state=Campaign.ledger(self,POLICY).state()
        if state.pending_id!=REQUEST_ID:raise RuntimeError('unexpected pending request')
        events=[json.loads(line) for line in (directory/'ledger.jsonl').read_text(encoding='utf-8').splitlines()]
        reservation=next(e for e in events if e['kind']=='reserve' and e['request_id']==REQUEST_ID)
        used={e['analysis']['response_id'] for path in (directory/'generation').glob('*.json')
            for e in json.loads(path.read_bytes())['attempts']}
        if any(e['kind']=='settle' and e['response_id'] not in used for e in events):
            raise RuntimeError('unattributed completed response; recover exact output instead')
        bundle=json.loads((directory/'frozen-inputs.json').read_bytes())
        missing=[(item,arm) for item,arm in SOURCES[POLICY].order(bundle)
            if not (directory/'generation'/f"{item['public_issue']['instance_id']}-{arm}.json").exists()]
        if not missing or missing[0][0]['public_issue']['instance_id']!=ISSUE or missing[0][1]!='differential':
            raise RuntimeError('failure is not the next missing arm')
        self.recovery.mkdir(parents=True,exist_ok=True);evidence={}
        for index,path in enumerate(evidence_paths,1):
            destination=self.recovery/'provider-evidence'/f'usage-{index}.png'
            destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,destination)
            evidence[destination.relative_to(self.recovery).as_posix()]=digest(destination)
        if len(evidence)!=2:raise ValueError('two reviewed provider screenshots are required')
        debit=reservation['estimated_cost_usd']
        # Display rounding and another full reservation are conservatively held
        # back; screenshot totals are aggregate evidence, not a zero-charge claim.
        future=float((Decimal('10')-Decimal('5.19')-Decimal('.005')-Decimal(str(debit))).quantize(Decimal('.01'),rounding=ROUND_DOWN))
        consumed=sum(Campaign.ledger(self,policy).state().cost_usd for policy in POLICIES)+debit
        cap=min(p['shared_repeat_ceiling_usd'],consumed+future)
        m={'version':1,'request_id':REQUEST_ID,'policy':POLICY,'issue_id':ISSUE,'arm':'differential',
            'request_sha256':reservation['request_sha256'],'request_archive_sha256':digest(archive/f'{REQUEST_ID}.request.json'),
            'failure_archive_sha256':digest(archive/f'{REQUEST_ID}.failure.json'),
            'ledger_prefix_sha256':digest(directory/'ledger.jsonl'),'ledger_prefix_bytes':(directory/'ledger.jsonl').stat().st_size,
            'conservative_debit_usd':debit,'provider_charge_status':'unknown',
            'independent_provider_review':'User supplied provider dashboards: November spend 5.19 of 10; Nov28-Nov29 selected range spend 2.59. Single failed request not identifiable.',
            'provider_month_spend_display_usd':5.19,'provider_selected_period_spend_display_usd':2.59,
            'additional_future_cost_ceiling_usd':future,'recovery_repeat_ceiling_usd':cap,
            'provider_evidence_sha256':evidence,'adapter_sha256':digest(__file__),
            'completed_generation_sha256':{path.relative_to(self.directory).as_posix():digest(path)
                for policy in POLICIES for path in (self.child(policy)/'generation').glob('*.json')},
            'policy':'One explicit retry of a failed initial transport with no returned model output. No completed answers replaced. No automatic retry of any further failure.'}
        save(self.recovery/'manifest.json',m)
        target=self.recovery/'frozen-source/scripts/recover_matched_repeats.py';target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(__file__,target)
        save(self.recovery/'ready.json',{'manifest_sha256':digest(self.recovery/'manifest.json')})
        self.validate_failed_request(m)
        print(json.dumps({'prepared':True,'completed_arms_protected':len(m['completed_generation_sha256']),
            'conservative_debit_usd':debit,'future_cost_ceiling_usd':future,'new_api_calls':0}),flush=True)

    def ledger(self,policy):
        campaign=self;m=self.manifest();cap=m['recovery_repeat_ceiling_usd']
        class FinancialLedger(RevisionStudyLedger):
            def reserve(self,issue_id,request_sha256,estimate):
                if sum(s.cost_usd for s in campaign.usage().values())+estimate>cap:
                    raise RuntimeError('recovery overall allowance exhausted')
                return super().reserve(issue_id,request_sha256,estimate)
        return FinancialLedger(self.child(policy)/'ledger.jsonl',max_calls=800 if policy=='limited' else 2400,max_cost_usd=cap)

    def runtime(self,policy):
        if policy in self._runtimes:return self._runtimes[policy]
        module=super().runtime(policy);original=module.audit_paid_runs
        if policy==POLICY:
            def audit(bundle,*,require_complete):
                m=self.manifest();events=self.validate_failed_request(m)
                state=self.ledger(policy).state()
                if state.pending_id not in (None,REQUEST_ID):raise RuntimeError('another uncertain request blocks recovery')
                projected=[e for e in events if e['request_id']!=REQUEST_ID]
                path=self.recovery/'response-audit-view.jsonl'
                temp=path.with_suffix('.tmp');temp.write_text(''.join(json.dumps(e)+'\n' for e in projected),encoding='utf-8');os.replace(temp,path)
                view=AuditOnlyLedger(path,max_calls=2400,max_cost_usd=m['recovery_repeat_ceiling_usd'])
                financial_factory=module._study_ledger
                module._study_ledger=lambda bundle:view
                try:return original(bundle,require_complete=require_complete)
                finally:module._study_ledger=financial_factory
            module.audit_paid_runs=audit
        return module

    def preflight(self):
        self.validate_failed_request(self.manifest(),require_reconciled=True)
        return super().preflight()

    def generate_arm(self,policy,item,arm,bundle,key):
        m=self.manifest()
        if m['recovery_repeat_ceiling_usd']-sum(s.cost_usd for s in self.usage().values())<self.runtime(policy).LIMITS.max_cost_usd+1e-6:
            raise RuntimeError('recovery overall allowance cannot cover next complete arm')
        failed_path=self.runtime(POLICY).DIRECTORY/'generation'/f'{ISSUE}-differential.json'
        if not failed_path.exists() and not getattr(self,'_retry_checked',False):
            if policy!=POLICY or arm!='differential' or item['public_issue']['instance_id']!=ISSUE:
                raise RuntimeError('recovery must first reproduce the interrupted initial request')
            def factory(ledger,ident,config,api_key,**options):
                sender=DurableSender(ledger,ident,config,api_key,**options)
                def send(payload):
                    if not self._retry_checked:
                        encoded=json.dumps(payload,ensure_ascii=False,separators=(',',':')).encode()
                        if digest_bytes(encoded)!=m['request_sha256']:raise RuntimeError('retry payload differs from the failed initial request')
                        self._retry_checked=True
                        save(self.recovery/'retry-verification.json',{'same_request_payload':True,'request_sha256':m['request_sha256'],'no_prior_answers_supplied':True})
                    return sender(payload)
                return send
            self._retry_checked=False;self.sender_factory=factory
        return super().generate_arm(policy,item,arm,bundle,key)

    def audit(self):
        report=super().audit();m=self.manifest();self.validate_failed_request(m,require_reconciled=True)
        financial=sum(s.cost_usd for s in self.usage().values())
        if financial>m['recovery_repeat_ceiling_usd']:raise RuntimeError('recovery financial ceiling exceeded')
        report.update(response_only_estimated_repeat_cost_usd=report['repeat_estimated_cost_usd'],
            conservative_failed_request_debit_usd=m['conservative_debit_usd'],conservative_repeat_budget_consumed_usd=financial,
            provider_charge_status='unknown for the HTTP503; full reservation debited',
            all_final_studies_conservative_budget_consumed_usd=super().protocol()['prior_final_cost_usd']+financial,
            recovery_manifest_sha256=digest(self.recovery/'manifest.json'))
        save(self.directory/'summary.json',report)
        module=self.runtime(POLICY);path=module.DIRECTORY/'summary.json';summary=json.loads(path.read_bytes())
        summary['transport_recovery']={'http_status':503,'conservative_debit_usd':m['conservative_debit_usd'],
            'charge_status':'unknown','actual_ledger_reservations':self.ledger(POLICY).state().calls,
            'response_audit_excludes_only_failed_transport':True,'original_journal_preserved':True}
        save(path,summary)
        print(json.dumps({'recovery_audited':True,'conservative_repeat_budget_consumed_usd':financial}),flush=True)
        return report


def digest_bytes(value):
    from hashlib import sha256
    return sha256(value).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['prepare','verify','resume','audit'])
    parser.add_argument('--evidence',action='append',default=[])
    parser.add_argument('--provider-limit-confirmed',action='store_true')
    args=parser.parse_args();campaign=RecoveryCampaign()
    if args.phase=='prepare':campaign.prepare_recovery(args.evidence);return
    campaign.protocol();m=campaign.manifest()
    if args.phase=='verify':
        for policy in POLICIES:
            print(json.dumps({'policy':policy,'audit':campaign.runtime(policy).audit_paid_runs(campaign.load_child(policy),require_complete=False)}))
        return
    if args.phase=='resume' and not args.provider_limit_confirmed:parser.error('provider-limit confirmation required')
    lock=campaign.directory/'execution.lock';handle=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    try:
        if args.phase=='resume':
            campaign.validate_failed_request(m)
            ledger=campaign.ledger(POLICY);state=ledger.state()
            if state.pending_id==REQUEST_ID:
                ledger.reconcile_pending(REQUEST_ID,budget_debit_usd=m['conservative_debit_usd'],
                    evidence='Independent user provider dashboard review: month $5.19/$10, selected range $2.59; exact failed-request charge unknown. Retain full reservation. Evidence bound in recovery-503/manifest.json.')
            campaign.validate_failed_request(m,require_reconciled=True)
            campaign.generate();campaign.evaluate()
        else:campaign.audit()
    finally:os.close(handle);lock.unlink()


if __name__=='__main__':main()
