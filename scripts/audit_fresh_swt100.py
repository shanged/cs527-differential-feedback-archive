"""Read-only audit of fresh-hundred setup, source provenance and model-input bounds."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'development/implementation_repairs/src'))
sys.path.insert(1,str(ROOT/'src'))
sys.path.insert(2,str(ROOT/'scripts'))
if sys.flags.optimize:raise RuntimeError('Run the audit without -O')
from prepare_fresh_swt100 import OUT, PARENT, SELECTION, digest, source_hashes
from differential_feedback.container_plan import inspect_local_image
from differential_feedback.dataset import PublicIssueContext
from differential_feedback.source_context import validate_source_context
import run_fresh_swt20 as protocol


def audit(images=False):
    selection=json.loads(SELECTION.read_bytes());state=json.loads((OUT/'readiness.json').read_bytes())
    implementation=json.loads((OUT/'implementation.json').read_bytes())
    assert digest(PARENT/'selection.json')==selection['parent_selection_sha256']
    assert digest(PARENT/'canonical-candidates.json')==selection['metadata_sha256']
    assert implementation['implementation_sha256']==source_hashes()
    assert implementation['stamp']==sha256(json.dumps(source_hashes(),sort_keys=True).encode()).hexdigest()
    for relative,expected in implementation['implementation_sha256'].items():
        assert digest(OUT/'frozen-source'/relative)==expected
    rows={r['instance_id']:r for r in json.loads((PARENT/'canonical-candidates.json').read_bytes())}
    old_path=ROOT.parent/'research/issue2test/issue_to_test_generation/results/swt_lite_instances.json'
    old_bundle=json.loads((ROOT/'runs/final-evaluation/lite_mixed_100/frozen-inputs.json').read_bytes())
    assert digest(old_path)==old_bundle['metadata_sha256']
    donor_rows={r['instance_id']:r for r in json.loads(old_path.read_bytes())};donor_rows.update(rows)
    seen=set();counts=Counter();model_items=[];cached_count=0
    assert state['selection_sha256']==digest(SELECTION)
    for selected in state['issues']:
        ident=selected['instance_id'];row=rows[ident]
        assert ident not in seen and ident not in selection['excluded_issue_ids'];seen.add(ident)
        report_path=OUT/'environments'/f'{ident}.json';report=json.loads(report_path.read_bytes())
        assert digest(report_path)==selected['report_sha256']
        assert report['status']=='eligible' and report['selection_sha256']==digest(SELECTION)
        assert report['preparation_stamp']==implementation['stamp']
        assert report['image_id']==selected['image_id'] and report['base_commit']==row['base_commit']==selected['base_commit']
        assert report['repo']==row['repo']==selected['repo'];counts[row['repo']]+=1
        assert report['production_patch_sha256']==sha256(row['patch'].encode()).hexdigest()
        assert report['buggy_smoke']['outcome']==report['fixed_smoke']['outcome']=='passed'
        assert report['buggy_reference']['ready'] and report['fixed_reference']['ready']
        for evidence in report['attempts']:
            path=OUT/evidence['path'];assert path.resolve().is_relative_to(OUT.resolve())
            assert digest(path)==evidence['sha256']
        mode='cached' if 'cached_source_provenance' in report else 'official'
        assert report['adapter_sha256']==sha256((implementation['stamp']+':'+mode).encode()).hexdigest()
        context_path=OUT/'contexts'/f'{ident}.json';context=json.loads(context_path.read_bytes())
        assert digest(context_path)==report['context_sha256']==selected['context_sha256']
        public={k:row[k] for k in ('instance_id','repo','base_commit','problem_statement')}
        validate_source_context(context,PublicIssueContext(**public))
        model_items.append(dict(public_issue=public,source_context=context))
        if mode=='cached':
            cached_count+=1;receipt_path=OUT/report['cached_source_provenance']
            assert receipt_path==OUT/'image-recipes'/ident/'provenance.json'
            assert digest(receipt_path)==report['cached_source_provenance_sha256']
            receipt=json.loads(receipt_path.read_bytes());donor=receipt['donor'];donor_row=donor_rows[donor['row']['instance_id']]
            assert donor['row']==donor_row
            assert donor_row['repo']==row['repo'] and donor_row['version']==row['version']
            assert donor_row['environment_setup_commit']==row['environment_setup_commit']==receipt['environment_setup_commit']
            assert digest(ROOT/donor['report'])==donor['report_sha256']
            donor_report=json.loads((ROOT/donor['report']).read_bytes())
            assert donor_report['status']=='eligible' and donor_report['image_id']==donor['image_id']==report['base_image_id']
            assert receipt['base_commit']==row['base_commit'] and receipt['image_id']==report['image_id']
            assert digest(receipt_path.parent/'Dockerfile')==receipt['dockerfile_sha256']
            assert receipt['preparation_source_sha256']==implementation['implementation_sha256']['scripts/prepare_fresh_swt100.py']
    assert len(seen)==state['qualified']
    assert dict(counts)==state['by_repository']
    complete=len(seen)==100 and dict(counts)==selection['repository_targets']
    assert complete==state['environment_ready']
    checks=protocol.initial_requests(dict(issues=model_items,prompts=protocol.prompts()))
    assert len(checks)==2*len(seen)
    assert all(c['conservative_input_token_estimate']<=protocol.CONFIG.max_input_tokens for c in checks)
    available=None
    if images:
        ids=sorted({i['image_id'] for i in state['issues']})
        with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(inspect_local_image,ids))
        available=all(r.get('ok') for r in results);assert available
    return dict(audit_passed=True,qualified=len(seen),environment_ready=complete,
                by_repository=dict(counts),cached_dependency_environments=cached_count,
                initial_requests_validated=len(checks),all_images_available=available,api_calls=0)


if __name__=='__main__':
    print(json.dumps(audit(images='--images' in sys.argv),indent=2))
