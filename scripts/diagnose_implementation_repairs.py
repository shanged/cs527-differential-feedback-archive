"""Replay archived implementation failures under the opt-in repair profile.

No API calls or semantic acceptance claims. Container execution is explicit;
old study artifacts and scores are read-only. One first recorded candidate per
issue is executed, not a best-of selection from the saved attempts.
"""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'development/implementation_repairs/src'))
sys.path.insert(1, str(ROOT / 'src'))
from differential_feedback import IMPLEMENTATION_PROFILE
from differential_feedback.control_sites import construct_control
from differential_feedback.joint_revision import canonical_proposal
from differential_feedback.benchmark_adapters import run_member
from differential_feedback.container_plan import ContainerPlan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    source = ROOT / 'runs/analysis/implementation-repair-replay-inputs.json'
    cases = json.loads(source.read_bytes())
    result = dict(profile=IMPLEMENTATION_PROFILE, source_sha256=sha256(source.read_bytes()).hexdigest(),
                  api_calls=0, historical_scores_modified=False,
                  semantic_review='not_performed', static_replays=[], execution_replays=[])
    rows = {r['instance_id']: r for r in json.loads(
        (ROOT.parent / 'research/issue2test/issue_to_test_generation/results/swt_lite_instances.json').read_bytes())}
    seen = set()
    for case in cases:
        issue = case['issue']; ident = issue['instance_id']
        try:
            pair, _, _ = construct_control(canonical_proposal(case['proposal']))
        except (ValueError, TypeError, KeyError, SyntaxError, RecursionError) as exc:
            result['static_replays'].append(dict(instance_id=ident, attempt=case['attempt'], valid=False, reason=str(exc)))
            continue
        result['static_replays'].append(dict(instance_id=ident, attempt=case['attempt'], valid=True))
        if not args.execute or ident in seen:
            continue
        seen.add(ident)
        environment = json.loads((ROOT / 'runs/final-evaluation/lite_mixed_100/environments' / (ident + '.json')).read_bytes())
        plan = ContainerPlan(environment['image_id'])
        row = rows[ident]; patch = row['patch']
        print(json.dumps({'phase': 'execute_saved_candidate', 'issue': ident}), flush=True)
        target = run_member(issue['repo'], plan, pair['target_test'], issue['base_commit'])
        control = run_member(issue['repo'], plan, pair['control_test'], issue['base_commit'], 'control')
        fixed = run_member(issue['repo'], plan, pair['target_test'], issue['base_commit'],
                           fixed_patch=patch, fixed_patch_sha256=sha256(patch.encode()).hexdigest())
        outcome = dict(instance_id=ident, source_attempt=case['attempt'], image_id=plan.image_id,
                       target=asdict(target), control=asdict(control), fixed_target=asdict(fixed),
                       mechanically_reproduces=(target.outcome.value == 'failed'
                           and control.outcome.value == 'passed' and fixed.outcome.value == 'passed'))
        result['execution_replays'].append(outcome)
        print(json.dumps({'issue': ident, 'target': target.outcome.value, 'control': control.outcome.value,
                          'fixed_target': fixed.outcome.value}), flush=True)
    path = ROOT / 'runs/analysis/implementation-repair-replay-results.json'
    path.write_text(json.dumps(result, indent=2, default=lambda v: v.value) + '\n', encoding='utf-8')
    print(json.dumps({'static_valid': sum(c['valid'] for c in result['static_replays']),
                      'static_attempts': len(cases), 'executed_issues': len(seen),
                      'mechanically_reproduces': sum(c['mechanically_reproduces'] for c in result['execution_replays']),
                      'semantic_review': 'not_performed', 'api_calls': 0}), flush=True)


if __name__ == '__main__':
    main()
