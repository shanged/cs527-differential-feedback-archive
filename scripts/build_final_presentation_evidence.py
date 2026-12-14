"""Read-only extraction of saved experimental evidence; no model/Docker calls."""
from collections import Counter
import ast
from hashlib import sha256
import json
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'runs/presentation-review-20261130'
STUDIES = {
    'four_call_original': 'lite_mixed_100',
    'three_revision_original': 'lite_mixed_100_revision_limited',
    'four_call_repeat': 'matched_repeat_20261128_r2/limited',
    'three_revision_repeat': 'matched_repeat_20261128_r2/revision_limited',
}


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    evidence = {'date': '2026-11-30', 'distinct_final_issues': 100,
                'new_api_calls': 0, 'new_docker_executions': 0, 'studies': {}}
    shared = None
    for label, relative in STUDIES.items():
        folder = ROOT / 'runs/final-evaluation' / relative
        summary = read(folder / 'summary.json')
        bundle = read(folder / 'frozen-inputs.json')
        ids = {i['public_issue']['instance_id'] for i in bundle['issues']}
        assert len(ids) == 100 and len(summary['rows']) == 200
        assert len(list((folder / 'results').glob('*.json'))) == 200
        for row in summary['rows']:
            name = row['instance_id'] + '-' + row['arm'] + '.json'
            assert read(folder / 'results' / name) == row
            assert digest(folder / 'generation' / name) == row['source_run_sha256']
        binding = {i['public_issue']['instance_id']: {
            key: i[key] for key in ('public_issue', 'image_id', 'production_patch_sha256', 'source_context')
        } for i in bundle['issues']}
        if shared is None:
            shared = binding
        assert binding == shared, 'Cohort, public inputs, context, or environments differ'
        scores = {a: {r['instance_id'] for r in summary['rows'] if r['arm'] == a and r['success']}
                  for a in ('baseline', 'differential')}
        for arm in scores:
            assert len(scores[arm]) == summary['successes'][arm]
            assert sum(r['arm'] == arm for r in summary['rows']) == 100
        checks = dict(both=len(scores['baseline'] & scores['differential']),
                      baseline_only=len(scores['baseline'] - scores['differential']),
                      paired_only=len(scores['differential'] - scores['baseline']),
                      neither=len(ids - scores['baseline'] - scores['differential']))
        assert checks == summary['paired_comparison']
        generations = [read(p) for p in sorted((folder / 'generation').glob('*.json'))]
        assert len(generations) == 200
        metrics = {}
        for arm in ('baseline', 'differential'):
            runs = [g for g in generations if g['configuration'] == arm]
            saved = summary['metrics'][arm]
            usage = {k: sum(g['usage'][k] for g in runs) for k in ('calls', 'input_tokens', 'output_tokens', 'cost_usd')}
            assert usage['calls'] == saved['model_calls']
            assert abs(usage['cost_usd'] - saved['estimated_cost_usd']) < 1e-9
            states = Counter(g['status'] for g in runs)
            assert dict(states) == saved['stop_reasons']
            validation = Counter()
            for g in runs:
                for event in g['attempts']:
                    if event.get('state') == 'static_rejected':
                        validation.update({f['code'] for f in (event.get('analysis', {}).get('validation') or {}).get('findings', [])})
            metrics[arm] = dict(saved,
                accepted_fixed_failure_percent=100 * saved['fixed_still_fails'] / saved['accepted'],
                accepted_fixed_pass_percent=100 * len(scores[arm]) / saved['accepted'],
                cost_per_success_usd=usage['cost_usd'] / len(scores[arm]),
                model_latency_minutes=saved['model_latency_seconds'] / 60,
                static_rejection_codes=dict(validation))
        snapshot_failures = []
        current_differences = []
        for relative_path, expected in bundle['implementation_sha256'].items():
            archived = folder / 'frozen-source' / relative_path
            if not archived.is_file() or digest(archived) != expected:
                snapshot_failures.append(relative_path)
            current = ROOT / relative_path
            if not current.is_file() or digest(current) != expected:
                current_differences.append(relative_path)
        assert not snapshot_failures, snapshot_failures
        n = checks['baseline_only'] + checks['paired_only']
        tail = min(checks['baseline_only'], checks['paired_only'])
        p = min(1.0, 2 * sum(comb(n, k) for k in range(tail + 1)) / 2**n) if n else 1.0
        evidence['studies'][label] = dict(
            source=folder.relative_to(ROOT).as_posix(), summary_sha256=digest(folder / 'summary.json'),
            bundle_sha256=digest(folder / 'frozen-inputs.json'), successes=summary['successes'],
            paired_comparison=checks, paired_minus_baseline_percentage_points=len(scores['differential'])-len(scores['baseline']),
            by_repository=summary['by_repository'], metrics=metrics,
            infrastructure_stops=[dict(issue=g['instance_id'], arm=g['configuration']) for g in generations if g['status']=='infrastructure_stop'],
            independent_quality_review=summary['independent_quality_review'],
            archived_source_files_checked=len(bundle['implementation_sha256']),
            current_source_differences_from_this_version=current_differences,
            exploratory_exact_mcnemar_two_sided_p=p,
            inference_note='Paired issue outcomes within one run; unadjusted exploratory p-value. Repeated runs and post-hoc budget changes are not independent confirmatory studies.')
    evidence['same_issues_context_and_images_all_four_runs'] = True
    evidence['completed_issue_arm_runs'] = 800
    inventory = []
    syntax_errors = []
    for path in sorted((ROOT / 'src/differential_feedback').glob('*.py')):
        try:
            tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
            inventory.append(dict(file=path.relative_to(ROOT).as_posix(),
                                  functions=[n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))],
                                  classes=[n.name for n in tree.body if isinstance(n, ast.ClassDef)]))
        except SyntaxError as exc:
            syntax_errors.append(dict(file=str(path), error=str(exc)))
    evidence['static_source_inventory'] = dict(modules=len(inventory), syntax_errors=syntax_errors,
                                               note='AST parsing and inventory, not full semantic verification or a new test-suite run.')
    assert not syntax_errors
    docs = []
    for path in sorted((ROOT / 'docs').glob('*.md')):
        text = path.read_text(encoding='utf-8')
        docs.append(dict(file=path.relative_to(ROOT).as_posix(), sha256=digest(path),
                         headings=[line for line in text.splitlines() if line.startswith('#')], characters=len(text)))
    (OUT / 'repository-history-index.json').write_text(json.dumps(dict(documents=docs, source_inventory=inventory), indent=2)+'\n', encoding='utf-8')
    (OUT / 'final-experiment-evidence.json').write_text(json.dumps(evidence, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'studies':len(STUDIES), 'issue_arm_runs':800, 'distinct_issues':100,
                      'archived_source_bindings_checked':sum(s['archived_source_files_checked'] for s in evidence['studies'].values()),
                      'source_modules_parsed':len(inventory), 'history_documents_indexed':len(docs), 'api_calls':0}))
    for label, study in evidence['studies'].items():
        print(label, study['successes'], 'exploratory p=', round(study['exploratory_exact_mcnemar_two_sided_p'], 6),
              'current source differences=',len(study['current_source_differences_from_this_version']))


if __name__ == '__main__':
    main()
