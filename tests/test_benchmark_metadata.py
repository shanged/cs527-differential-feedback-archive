from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from differential_feedback.dataset import benchmark_metadata_path,benchmark_metadata_paths,load_public_issue_context,MAX_METADATA_BYTES
from differential_feedback.approved_issues import ApprovedIssue
from differential_feedback.fixed_verification import load_fixed_patch


class BenchmarkMetadataTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.temp.cleanup)
        base=Path(self.temp.name).resolve();self.root=base/'project';self.root.mkdir()
        self.directory=self.root/'config/benchmark_metadata';self.directory.mkdir(parents=True)
        self.legacy=base/'research/issue2test/issue_to_test_generation/results/swt_lite_instances.json'
        self.legacy.parent.mkdir(parents=True)
        self.old={'instance_id':'pytest-dev__pytest-1','repo':'pytest-dev/pytest','base_commit':'a'*40,'problem_statement':'Old public issue'}
        self.new={'instance_id':'pytest-dev__pytest-2','repo':'pytest-dev/pytest','base_commit':'b'*40,'problem_statement':'New public issue',
            'patch':'private production fix','test_patch':'private reference tests','text':'retrieved prompt not allowed'}
        self.legacy.write_text(json.dumps([self.old]),encoding='utf-8')
        self.file=self.directory/'fresh.json';self.file.write_text(json.dumps([self.new]),encoding='utf-8')
        self.catalog={'version':1,'entries':[{'instance_id':self.new['instance_id'],'metadata_file':'fresh.json','sha256':sha256(self.file.read_bytes()).hexdigest()}]}
        self.write_catalog()

    def write_catalog(self):
        (self.directory/'index.json').write_text(json.dumps(self.catalog),encoding='utf-8')

    def test_preserves_legacy_and_only_projects_public_fields(self):
        self.assertEqual(benchmark_metadata_path(self.root,self.old['instance_id']),self.legacy)
        p=benchmark_metadata_path(self.root,self.new['instance_id']);self.assertEqual(p,self.file)
        public=load_public_issue_context(p,self.new['instance_id']).to_dict()
        self.assertEqual(set(public),{'instance_id','repo','base_commit','problem_statement'})
        self.assertNotIn('private',json.dumps(public));self.assertNotIn('retrieved',json.dumps(public))
        self.assertEqual(benchmark_metadata_paths(self.root),(self.legacy,self.file))
        approved=ApprovedIssue(self.new['instance_id'],self.new['repo'],self.new['base_commit'],'sha256:'+'a'*64,
            'pytest_standalone_v1',sha256(self.new['patch'].encode()).hexdigest())
        self.assertEqual(load_fixed_patch(p,approved),self.new['patch'])

    def test_file_tampering_cannot_change_the_bound_issue_or_fix(self):
        self.file.write_text(json.dumps([{**self.new,'patch':'changed'}]),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'frozen hash'):benchmark_metadata_path(self.root,self.new['instance_id'])

    def test_rejects_escape_and_duplicate_bindings(self):
        for filename in ('../outside.json','/outside.json','index.json','C:/outside.json'):
            self.catalog['entries'][0]['metadata_file']=filename;self.write_catalog()
            with self.assertRaises(ValueError):benchmark_metadata_path(self.root,self.new['instance_id'])
        self.catalog['entries'][0]['metadata_file']='fresh.json';self.catalog['entries']*=2;self.write_catalog()
        with self.assertRaisesRegex(ValueError,'duplicate'):benchmark_metadata_path(self.root,self.new['instance_id'])

    def test_cannot_shadow_a_historical_instance(self):
        self.catalog['entries'][0]['instance_id']=self.old['instance_id'];self.write_catalog()
        with self.assertRaisesRegex(ValueError,'shadow'):benchmark_metadata_path(self.root,self.old['instance_id'])

    def test_missing_catalog_retains_the_old_path(self):
        (self.directory/'index.json').unlink()
        self.assertEqual(benchmark_metadata_path(self.root,self.old['instance_id']),self.legacy)
        self.assertEqual(benchmark_metadata_paths(self.root),(self.legacy,))

    def test_oversized_and_mismatched_metadata_fail_closed(self):
        self.file.write_bytes(b'x'*(MAX_METADATA_BYTES+1))
        with self.assertRaises(ValueError):benchmark_metadata_path(self.root,self.new['instance_id'])
        self.file.write_text(json.dumps([{**self.new,'repo':'other/repo'}]),encoding='utf-8')
        self.catalog['entries'][0]['sha256']=sha256(self.file.read_bytes()).hexdigest();self.write_catalog()
        with self.assertRaisesRegex(ValueError,'unsupported repository'):benchmark_metadata_path(self.root,self.new['instance_id'])


if __name__=='__main__':unittest.main()
