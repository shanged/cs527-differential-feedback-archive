"""Frozen, resumable three-arm feedback diagnostic; separate from study scores."""
import argparse
from copy import deepcopy
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from differential_feedback.alignment_review import build_alignment_evidence, prepare_alignment_request, analyze_alignment_response
from differential_feedback.approved_issues import load_approved_issue
from differential_feedback.budget import BudgetLimits, BudgetUsage, reserve_call
from differential_feedback.container_executor import run_member_in_container, run_fixed_target_in_container
from differential_feedback.container_plan import ContainerPlan
from differential_feedback.dataset import benchmark_metadata_path, load_public_issue_context, PublicIssueContext
from differential_feedback.feedback_diagnostic import ARMS, validate_analysis, revision_feedback, primary_success
from differential_feedback.fixed_verification import load_fixed_patch, verify_fixed_binding
from differential_feedback.openai_generation import OneShotConfig, prepare_request, analyze_response
from differential_feedback.reviewed_workflow import _jsonable
from differential_feedback.run_records import _audited_execution
from differential_feedback.source_context import retrieve_buggy_source_context
from differential_feedback.spend_ledger import SpendLedger, DurableSender
from run_v2_arm import _private_key

DIRECTORY = ROOT / 'runs/validation/final-feedback-diagnostic-r2'
CONFIG = OneShotConfig('gpt-5.6-luna', 60000, 4000, .025, .25, 1.2)
LIMITS = BudgetLimits(4, 120000, 16000, .05)
LEDGER = ROOT / 'runs/generation/ledger.jsonl'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    raw = (json.dumps(_jsonable(value), ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        assert path.read_bytes() == raw, f'conflicting immutable artifact: {path.name}'
        return
    temporary = path.with_name(path.name + '.pending')
    with temporary.open('xb') as handle:
        handle.write(raw); handle.flush(); os.fsync(handle.fileno())
    os.replace(temporary, path)


def implementation():
    paths = [*sorted((ROOT / 'src/differential_feedback').glob('*.py')), Path(__file__)]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def freeze():
    if (DIRECTORY / 'inputs.json').exists():
        raise ValueError('protocol already frozen; no overwriting')
    issues = sorted((x['instance_id'] for x in read(ROOT / 'config/approved_issues.json')['issues']),
                    key=lambda s: int(s.rsplit('-', 1)[1]))
    assert len(issues) == 13
    public = {}; contexts = {}; capabilities = {}; bindings = {}
    for ident in issues:
        approved = load_approved_issue(ROOT / 'config/approved_issues.json', ident)
        issue = load_public_issue_context(benchmark_metadata_path(ROOT, ident), ident)
        plan = ContainerPlan(approved.image_id)
        smoke = run_member_in_container(plan, 'def test_environment():\n    assert True\n', approved.base_commit, 'target', evidence_profile='v13')
        assert smoke.outcome.value == 'passed' and smoke.exit_code == 0
        code = "import importlib.util,json; print(json.dumps({x:importlib.util.find_spec(x) is not None for x in ['xdist','numpy','mock']}))"
        probe = subprocess.run([*plan.docker_argv()[:-1], '--entrypoint', plan.python_executable,
                                plan.image_id, '-c', code], input=b'', capture_output=True, timeout=30, check=True)
        capabilities[ident] = json.loads(probe.stdout)
        contexts[ident] = retrieve_buggy_source_context(plan, issue, validation_profile='v36')
        public[ident] = issue.to_dict(); bindings[ident] = asdict(approved)
        print(json.dumps({'preflight': ident, 'capabilities': capabilities[ident]}), flush=True)
    inputs = {'version': 1, 'issues': issues, 'public_issues': public, 'source_contexts': contexts,
              'capabilities': capabilities, 'bindings': bindings, 'implementation_sha256': implementation(),
              'model_config': asdict(CONFIG), 'limits': asdict(LIMITS),
              'target_prompt': (ROOT / 'prompts/final_diagnostic_target.txt').read_text(encoding='utf-8'),
              'pair_prompt': (ROOT / 'prompts/final_diagnostic_pair.txt').read_text(encoding='utf-8'),
              'target_schema': read(ROOT / 'schemas/target_candidate.schema.json'),
              'pair_schema': read(ROOT / 'schemas/pair_binding_ini_candidate.schema.json'),
              'metadata_sha256': {ident: digest(benchmark_metadata_path(ROOT, ident)) for ident in issues},
              'protocol': {'purpose': 'Final development diagnostic, not unseen confirmatory testing or replacement primary scores.',
                  'arms': list(ARMS), 'seed': 'One new shared issue-only target per issue; no historical candidate selection.',
                  'selection': 'All thirteen approved cases in numeric order; no outcome exclusions.',
                  'rounds': 4, 'stopping': 'Four revisions per arm unless bounded budget or infrastructure stops. No success stopping or result-based retries.',
                  'pair_ablation': 'Pair task identical; byte-identical pair requests in the same revision round share raw replies and observations. Only measured control execution is masked from pair_hidden.',
                  'target_policy': 'Same validate_target_v29 and executor for every arm. Direct imports allowed equally. Invalid controls do not block target execution.',
                  'control_policy': 'Existing typed scalar/INI constructor, v20 structural oracle/contrast checks and binding-use gate; no forced-driver restriction.',
                  'selection_endpoint': 'Last completed returned candidate per arm; invalid last candidate is failure, no best-of selection.',
                  'primary_endpoint': 'Final valid target fails on buggy code and passes guarded official fixed code; control validity separate.',
                  'secondary_endpoint': 'Single common arm-blind target alignment review; invalid/unclear remains unresolved, not silently accepted.',
                  'heldout': 'All model generation and arm-blind reviews finish before any fixed target evaluation; frozen seeds/final targets only.',
                  'budget': 'Development authorization; at most 169 generation calls/$2.275 plus 39 evaluation calls/$0.975; actual shared first replies reduce paid calls.',
                  'maximum_new_calls': 208, 'maximum_reserved_usd': 3.25,
                  'independence': 'These cases and design are informed by development observations; no claim of unseen evaluation or independent semantic labels.'}}
    save(DIRECTORY / 'inputs.json', inputs)
    save(DIRECTORY / 'freeze.json', {'inputs_sha256': digest(DIRECTORY / 'inputs.json'), 'api_requests_sent': 0})


def authenticate_inputs():
    inputs = read(DIRECTORY / 'inputs.json')
    assert digest(DIRECTORY / 'inputs.json') == read(DIRECTORY / 'freeze.json')['inputs_sha256']
    assert inputs['implementation_sha256'] == implementation()
    for ident in inputs['issues']:
        assert digest(benchmark_metadata_path(ROOT, ident)) == inputs['metadata_sha256'][ident]
        assert asdict(load_approved_issue(ROOT / 'config/approved_issues.json', ident)) == inputs['bindings'][ident]
    return inputs


def usage_of(analysis):
    usage = analysis['usage']
    cost = (usage['input_tokens'] * CONFIG.input_usd_per_million + usage['output_tokens'] * CONFIG.output_usd_per_million) / 1000000
    return BudgetUsage(1, usage['input_tokens'], usage['output_tokens'], cost)


def add_usage(left, right):
    return BudgetUsage(left.calls + right.calls, left.input_tokens + right.input_tokens,
                       left.output_tokens + right.output_tokens, left.cost_usd + right.cost_usd)


def send_once(payload, ident, scope, ledger, key):
    """Recover only a settled receipt belonging to this scope, never resample it."""
    path = DIRECTORY / 'calls' / (scope + '.json')
    marker = path.with_suffix('.started.json')
    request_hash = sha256(json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
    if path.exists():
        item = read(path); assert item['request_sha256'] == request_hash and item['payload'] == payload
        return item['response']
    existed = marker.exists()
    if not existed:
        save(marker, {'request_sha256': request_hash, 'ledger_offset': LEDGER.stat().st_size, 'issue_id': ident})
    checkpoint = read(marker)
    assert checkpoint['request_sha256'] == request_hash and checkpoint['issue_id'] == ident
    if existed:
        assert ledger.state().pending_id is None, 'uncertain charge; no automatic retry'
        tail = LEDGER.read_bytes()[checkpoint['ledger_offset']:]
        records = [json.loads(line) for line in tail.splitlines() if line.strip()]
        reservations = [x for x in records if x.get('kind') == 'reserve' and x.get('issue_id') == ident and x.get('request_sha256') == request_hash]
        assert len(reservations) == 1, 'interrupted scope has no unique receipt; stop for reconciliation'
        receipt = read(ROOT / 'runs/generation/request_records' / (reservations[0]['request_id'] + '.response.json'))
        response = receipt['response']
    else:
        response = DurableSender(ledger, ident, CONFIG, key, archive_requests=True)(payload)
    usage = usage_of({'usage': response['usage']})
    assert ledger.has_settled_response(ident, request_hash, response['id'], usage.cost_usd)
    records = [json.loads(line) for line in LEDGER.read_bytes()[checkpoint['ledger_offset']:].splitlines() if line.strip()]
    reservations = [x for x in records if x.get('kind') == 'reserve' and x.get('issue_id') == ident and x.get('request_sha256') == request_hash]
    assert len(reservations) == 1
    save(path, {'issue_id': ident, 'request_sha256': request_hash, 'payload': payload, 'response': response,
                'archive_request_id': reservations[0]['request_id']})
    return response


def observe(analysis, issue, approved):
    validation = validate_analysis(analysis)
    result = {'analysis': analysis, 'validation': validation}
    plan = ContainerPlan(approved.image_id)
    candidate = analysis.get('candidate') or {}
    if validation['target_valid']:
        result['target_execution'] = _jsonable(asdict(run_member_in_container(plan, candidate['target_test'], approved.base_commit, 'target', evidence_profile='v13')))
    if validation['control_valid']:
        result['control_execution'] = _jsonable(asdict(run_member_in_container(plan, candidate['control_test'], approved.base_commit, 'control', evidence_profile='v13')))
    return result


def generate(inputs, ledger, key):
    started = DIRECTORY / 'generation-started.json'
    if not started.exists():
        state = ledger.state(); assert state.pending_id is None
        assert state.calls + 208 <= 1000 and state.cost_usd + 3.25 <= 5
        save(started, {'inputs_sha256': digest(DIRECTORY / 'inputs.json'), 'ledger_before': vars(state)})
    assert read(started)['inputs_sha256'] == digest(DIRECTORY / 'inputs.json')
    rows = []
    for index, ident in enumerate(inputs['issues']):
        issue = PublicIssueContext(**inputs['public_issues'][ident])
        approved = load_approved_issue(ROOT / 'config/approved_issues.json', ident)
        seed_path = DIRECTORY / 'events' / (ident + '-seed.json')
        if not seed_path.exists():
            payload, preview = prepare_request(issue, inputs['target_prompt'], inputs['target_schema'], CONFIG,
                revision_context={'environment_capabilities': inputs['capabilities'][ident]}, source_context=inputs['source_contexts'][ident], format_name='target_candidate')
            reserve_call(BudgetLimits(1,60000,4000,.025), BudgetUsage(), input_tokens=preview['conservative_input_token_estimate'],
                output_tokens=4000, estimated_cost_usd=(preview['conservative_input_token_estimate'] * CONFIG.input_usd_per_million + 4000 * CONFIG.output_usd_per_million) / 1000000)
            response = send_once(payload, ident, ident + '-seed', ledger, key)
            analysis = analyze_response(response, CONFIG, candidate_kind='target')
            seed = observe(analysis, issue, approved)
            save(seed_path, {'kind': 'seed', 'request': payload, 'request_sha256': preview['request_sha256'], **seed})
        seed = read(seed_path)
        arms = ARMS[index % 3:] + ARMS[:index % 3]
        for arm in arms:
            previous = seed; used = BudgetUsage(); final_path = seed_path; stop = 'round_limit'
            for number in range(1,5):
                event_path = DIRECTORY / 'events' / f'{ident}-{arm}-{number}.json'
                if event_path.exists():
                    previous = read(event_path); used = add_usage(used, usage_of(previous['analysis'])); final_path = event_path
                    continue
                context = revision_feedback(previous, arm, inputs['capabilities'][ident])
                pair = arm != 'target_only'
                payload, preview = prepare_request(issue, inputs['pair_prompt' if pair else 'target_prompt'],
                    inputs['pair_schema' if pair else 'target_schema'], CONFIG, revision_context=context,
                    source_context=inputs['source_contexts'][ident], format_name='pair_candidate' if pair else 'target_candidate')
                try:
                    reserve_call(LIMITS, used, input_tokens=preview['conservative_input_token_estimate'],
                        output_tokens=4000, estimated_cost_usd=(preview['conservative_input_token_estimate'] * CONFIG.input_usd_per_million + 4000 * CONFIG.output_usd_per_million) / 1000000)
                except RuntimeError:
                    stop = 'budget_exhausted'; break
                scope = f'{ident}-pair-{number}-' + preview['request_sha256'][:24] if pair else f'{ident}-{arm}-{number}'
                response = send_once(payload, ident, scope, ledger, key)
                analysis = analyze_response(response, CONFIG, candidate_kind='pair_binding_ini' if pair else 'target')
                shared = DIRECTORY / 'shared' / (scope + '-observed.json')
                if pair and shared.exists():
                    result = read(shared)
                    assert result['analysis'] == _jsonable(analysis)
                else:
                    result = observe(analysis, issue, approved)
                    if pair:
                        save(shared,result)
                previous = {'kind': 'revision', 'arm': arm, 'number': number, 'request': payload,
                            'request_sha256': preview['request_sha256'], 'call_scope': scope, **result}
                save(event_path, previous); final_path = event_path
                used = add_usage(used, usage_of(analysis))
                assert used.cost_usd <= LIMITS.max_cost_usd and used.input_tokens <= LIMITS.max_input_tokens and used.output_tokens <= LIMITS.max_output_tokens
            row = {'issue_id': ident, 'arm': arm, 'stop': stop, 'usage': asdict(used),
                   'seed_artifact': seed_path.relative_to(ROOT).as_posix(), 'seed_sha256': digest(seed_path),
                   'final_artifact': final_path.relative_to(ROOT).as_posix(), 'final_sha256': digest(final_path)}
            rows.append(row)
            print(json.dumps({'completed': ident, 'arm': arm, 'calls': used.calls, 'target': previous.get('target_execution',{}).get('outcome'),
                              'control': previous.get('control_execution',{}).get('outcome')}), flush=True)
    save(DIRECTORY / 'generation-summary.json', {'rows': rows, 'ledger_after': vars(ledger.state()), 'inputs_sha256': digest(DIRECTORY / 'inputs.json')})


def review(inputs, ledger, key):
    summary = read(DIRECTORY / 'generation-summary.json')
    assert read(DIRECTORY / 'raw-audit.json')['generation_summary_sha256'] == digest(DIRECTORY / 'generation-summary.json')
    results = []
    for row in summary['rows']:
        event = read(ROOT / row['final_artifact']); assert digest(ROOT / row['final_artifact']) == row['final_sha256']
        execution = event.get('target_execution', {})
        item = {k: row[k] for k in ('issue_id','arm','final_sha256')}; item['review_status'] = 'ineligible'
        if execution.get('outcome') == 'failed' and execution.get('exit_code') == 1:
            issue = PublicIssueContext(**inputs['public_issues'][row['issue_id']])
            candidate = event['analysis']['candidate']; source = candidate['target_test']
            behavior = candidate['expected_buggy_behavior']; expected = behavior.get('target','') if isinstance(behavior,dict) else behavior
            neutral_candidate = {'target_test': source, 'expected_buggy_behavior': expected}
            evidence = build_alignment_evidence(issue, source, _audited_execution(execution,'target'), evidence_profile='v36')
            payload, preview = prepare_alignment_request(issue, evidence, CONFIG, review_profile='v36')
            scope = f"{row['issue_id']}-{row['arm']}-review"
            response = send_once(payload,row['issue_id'],scope,ledger,key)
            analysis = analyze_alignment_response(response,CONFIG,evidence,neutral_candidate,review_profile='v36')
            item.update(request=payload,request_sha256=preview['request_sha256'],call_scope=scope,analysis=analysis,
                        review_status=analysis.get('review',{}).get('verdict') if analysis.get('validation',{}).get('valid') else 'invalid')
        results.append(item)
        save(DIRECTORY / 'reviews' / f"{row['issue_id']}-{row['arm']}.json",item)
    save(DIRECTORY / 'review-summary.json', {'generation_summary_sha256': digest(DIRECTORY / 'generation-summary.json'), 'rows':results})


def audit(inputs, ledger):
    summary_path = DIRECTORY / 'generation-summary.json'; summary = read(summary_path)
    expected = {(ident,arm) for ident in inputs['issues'] for arm in ARMS}
    assert len(summary['rows']) == 39 and {(r['issue_id'],r['arm']) for r in summary['rows']} == expected
    seen = {}; count = 0
    for path in sorted((DIRECTORY / 'events').glob('*.json')):
        event = read(path); pair = event['kind'] != 'seed' and event['arm'] != 'target_only'
        scope = event.get('call_scope',path.stem)
        call = authenticated_call(scope)
        assert call['payload'] == event['request'] and call['request_sha256'] == event['request_sha256']
        analysis = analyze_response(call['response'],CONFIG,candidate_kind='pair_binding_ini' if pair else 'target')
        assert _jsonable(analysis) == event['analysis'] and validate_analysis(analysis) == event['validation']
        usage = usage_of(analysis)
        assert ledger.has_settled_response(call['issue_id'],call['request_sha256'],call['response']['id'],usage.cost_usd)
        ident = call['issue_id']
        if event['kind'] == 'seed':
            context = {'environment_capabilities':inputs['capabilities'][ident]}
        else:
            number = event['number']; arm = event['arm']
            previous = read(DIRECTORY / 'events' / (f'{ident}-{arm}-{number-1}.json' if number>1 else f'{ident}-seed.json'))
            context = revision_feedback(previous,arm,inputs['capabilities'][ident])
        payload, preview = prepare_request(PublicIssueContext(**inputs['public_issues'][ident]),
            inputs['pair_prompt' if pair else 'target_prompt'],inputs['pair_schema' if pair else 'target_schema'],CONFIG,
            revision_context=context,source_context=inputs['source_contexts'][ident],format_name='pair_candidate' if pair else 'target_candidate')
        assert payload == event['request'] and preview['request_sha256'] == event['request_sha256']
        seen[call['response']['id']] = call['request_sha256']; count += 1
    for row in summary['rows']:
        assert digest(ROOT / row['final_artifact']) == row['final_sha256'] and digest(ROOT / row['seed_artifact']) == row['seed_sha256']
    save(DIRECTORY / 'raw-audit.json', {'generation_summary_sha256':digest(summary_path),'events_replayed':count,
        'unique_paid_responses':len(seen),'settlements_verified':True,'feedback_mask_and_prompt_reconstruction_verified':True})
    print(json.dumps({'events_replayed':count,'unique_paid_responses':len(seen)}))
    if (DIRECTORY / 'review-summary.json').exists():
        review_summary = read(DIRECTORY / 'review-summary.json'); reviewed = 0
        assert review_summary['generation_summary_sha256'] == digest(summary_path)
        assert len(review_summary['rows']) == 39
        for row in review_summary['rows']:
            if row['review_status'] == 'ineligible':continue
            original = next(r for r in summary['rows'] if (r['issue_id'],r['arm']) == (row['issue_id'],row['arm']))
            event = read(ROOT / original['final_artifact']); candidate = event['analysis']['candidate']
            issue = PublicIssueContext(**inputs['public_issues'][row['issue_id']])
            evidence = build_alignment_evidence(issue,candidate['target_test'],_audited_execution(event['target_execution'],'target'),evidence_profile='v36')
            payload, preview = prepare_alignment_request(issue,evidence,CONFIG,review_profile='v36')
            assert payload == row['request'] and preview['request_sha256'] == row['request_sha256']
            call = authenticated_call(row['call_scope']); assert call['payload'] == payload
            behavior = candidate['expected_buggy_behavior']
            neutral = {'target_test':candidate['target_test'],'expected_buggy_behavior':behavior.get('target','') if isinstance(behavior,dict) else behavior}
            analysis = analyze_alignment_response(call['response'],CONFIG,evidence,neutral,review_profile='v36')
            assert _jsonable(analysis) == row['analysis']
            usage = usage_of(analysis)
            assert ledger.has_settled_response(row['issue_id'],call['request_sha256'],call['response']['id'],usage.cost_usd)
            reviewed += 1
        save(DIRECTORY / 'review-audit.json',{'review_summary_sha256':digest(DIRECTORY / 'review-summary.json'),
             'generation_audit_sha256':digest(DIRECTORY / 'raw-audit.json'),'reviews_replayed':reviewed,'arm_blind_payloads_reconstructed':True})


def authenticated_call(scope):
    call = read(DIRECTORY / 'calls' / (scope + '.json'))
    prefix = ROOT / 'runs/generation/request_records' / call['archive_request_id']
    archived_response = read(prefix.with_suffix('.response.json'))
    archived_request = read(prefix.with_suffix('.request.json'))
    assert archived_request['payload'] == call['payload'] and archived_response['response'] == call['response']
    assert archived_request['request_sha256'] == archived_response['request_sha256'] == call['request_sha256']
    assert archived_request['issue_id'] == archived_response['issue_id'] == call['issue_id']
    return call


def fixed(inputs):
    summary = read(DIRECTORY / 'generation-summary.json')
    assert read(DIRECTORY / 'review-summary.json')['generation_summary_sha256'] == digest(DIRECTORY / 'generation-summary.json')
    assert read(DIRECTORY / 'review-audit.json')['review_summary_sha256'] == digest(DIRECTORY / 'review-summary.json')
    # Freeze the complete endpoint set before loading any held-out fix.
    endpoints = [{'issue_id':ident,'arm':'seed','final_artifact':(DIRECTORY / 'events' / (ident+'-seed.json')).relative_to(ROOT).as_posix(),
                  'final_sha256':digest(DIRECTORY / 'events' / (ident+'-seed.json'))} for ident in inputs['issues']] + summary['rows']
    save(DIRECTORY / 'fixed-started.json', {'generation_summary_sha256':digest(DIRECTORY / 'generation-summary.json'),
         'review_summary_sha256':digest(DIRECTORY / 'review-summary.json'),'endpoints':endpoints})
    results = []
    for row in endpoints:
        ident = row['issue_id']; event = read(ROOT / row['final_artifact']); assert digest(ROOT / row['final_artifact']) == row['final_sha256']
        execution = event.get('target_execution',{}); result = {'issue_id':ident,'arm':row['arm'],'source_artifact':row['final_artifact'],
            'source_sha256':row['final_sha256'],'target_execution':execution,'fixed_execution':None,'success':False}
        if event['validation']['target_valid'] and execution.get('outcome') == 'failed' and execution.get('exit_code') == 1:
            approved = load_approved_issue(ROOT / 'config/approved_issues.json',ident)
            target = event['analysis']['candidate']['target_test']; target_hash = sha256(target.encode()).hexdigest()
            path = DIRECTORY / 'fixed' / f'{ident}-{target_hash}.json'
            if path.exists():
                evaluated = read(path); assert evaluated['target_sha256'] == target_hash and evaluated['image_id'] == approved.image_id
            else:
                patch_hash = verify_fixed_binding(approved); patch = load_fixed_patch(benchmark_metadata_path(ROOT,ident),approved)
                evaluation = run_fixed_target_in_container(ContainerPlan(approved.image_id),target,approved.base_commit,patch,patch_hash,evidence_profile='v13')
                evaluated = {'target_sha256':target_hash,'image_id':approved.image_id,'base_commit':approved.base_commit,'fixed_patch_sha256':patch_hash,
                             'fixed_execution':_jsonable(asdict(evaluation))}
                save(path,evaluated)
            result.update(fixed_execution=evaluated['fixed_execution'],fixed_artifact=path.relative_to(ROOT).as_posix(),fixed_sha256=digest(path))
            result['success'] = primary_success(execution,result['fixed_execution'])
        results.append(result)
        print(json.dumps({'fixed':ident,'arm':row['arm'],'success':result['success'],'outcome':(result['fixed_execution'] or {}).get('outcome')}),flush=True)
    save(DIRECTORY / 'fixed-summary.json', {'rows':results,'generation_summary_sha256':digest(DIRECTORY / 'generation-summary.json')})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=('freeze','generate','audit','review','fixed'))
    parser.add_argument('--live',action='store_true');parser.add_argument('--provider-limit-confirmed',action='store_true')
    args = parser.parse_args()
    if args.phase in {'generate','review'} and not (args.live and args.provider_limit_confirmed):
        parser.error('paid phases require --live --provider-limit-confirmed')
    if args.phase == 'freeze':
        freeze(); return
    inputs = authenticate_inputs()
    if args.phase == 'fixed':
        fixed(inputs); return
    ledger = SpendLedger(LEDGER,max_calls=1000,max_cost_usd=5)
    assert ledger.state().pending_id is None
    if args.phase == 'audit':audit(inputs,ledger)
    else:
        key = _private_key(ROOT / '.env')
        (generate if args.phase == 'generate' else review)(inputs,ledger,key)


if __name__ == '__main__':
    main()
