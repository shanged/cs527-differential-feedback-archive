from hashlib import sha256
import ast
import json
import unittest
from unittest.mock import patch

from differential_feedback.context_grounding import grounded_rank_context
from differential_feedback.source_ranking import rank_context
from differential_feedback.source_context import _v7_source_script, _v21_source_script, validate_source_context, retrieve_buggy_source_context
from differential_feedback.study_inputs import build_v4_input_bundle
from differential_feedback.container_transport import ContainerTransportResult
from differential_feedback.bounded_process import BoundedResult
import test_v5_repair as fixtures
from test_source_context import PLAN, ISSUE


def retrieve(blobs, terms=('boundary',)):
    return grounded_rank_context(blobs,list(terms),[],[],[],rank_context)


class V21ContextGroundingTests(unittest.TestCase):
    def test_complete_function_retains_assertion_beyond_old_window(self):
        source='def boundary(value):\n'+''.join('    value = value\n' for _ in range(32))+'    return value + 1\n'
        blobs={'src/engine.py':source.encode()}
        old=rank_context(blobs,['boundary'],[],[])
        new=retrieve(blobs)
        self.assertNotIn('return value + 1',old[0]['snippet'])
        self.assertIn('return value + 1',new[0]['snippet'])
        self.assertIn('1: def boundary',new[0]['snippet'])
        self.assertEqual(new[0]['blob_sha256'],sha256(source.encode()).hexdigest())

    def test_call_correlated_test_beats_text_only_noise(self):
        blobs={'src/engine.py':b'def boundary(value):\n    return value\n',
               'testing/test_noise.py':b'def test_boundary_words():\n    # boundary words\n    assert True\n',
               'testing/test_engine.py':b'def test_behavior():\n    assert boundary(0) == 0\n'}
        result=retrieve(blobs)
        self.assertEqual(result[-1]['path'],'testing/test_engine.py')

    def test_local_fixture_decorators_and_relevant_imports_are_included(self):
        source='''import pytest
from engine import boundary

@pytest.fixture
def input_case():
    return 0

@pytest.mark.parametrize("expected", [0, 1])
def test_boundary(input_case, expected):
    assert boundary(input_case) == expected
'''
        result=retrieve({'src/engine.py':b'def boundary(value):\n    return value\n',
                         'testing/test_engine.py':source.encode()})[-1]
        for fragment in ('import pytest','from engine import boundary','@pytest.fixture',
                         'def input_case','@pytest.mark.parametrize','def test_boundary'):
            self.assertIn(fragment,result['snippet'])
        for line in result['snippet'].splitlines():
            number,text=line.split(': ',1)
            self.assertEqual(text,source.splitlines()[int(number)-1])

    def test_malformed_and_large_context_fallback_is_bounded_and_never_executes_source(self):
        blobs={'src/engine.py':b"raise RuntimeError('repository must never execute')\ndef boundary(x):\n    return x\n",
               'testing/test_broken.py':b'def test_boundary(\n'}
        result=retrieve(blobs)
        self.assertTrue(result)
        for source in ('def boundary():\n    value = '+repr('x'*3000)+'\n    return value\n',
                       'def boundary():\n    return '+repr('\u03bc'*4000)+'\n'):
            for row in retrieve({'src/engine.py':source.encode()}):
                self.assertLessEqual(len(row['snippet'].encode('utf-8')),1800)

    def test_determinism_contract_size_and_script_limit(self):
        blobs={f'{folder}/{name}.py':b'def boundary(value):\n    return value\n'
               for folder in ('src','testing') for name in ('alpha','beta','gamma')}
        a=retrieve(blobs);b=retrieve(dict(reversed(list(blobs.items()))))
        self.assertEqual(a,b)
        self.assertLessEqual(len(a),3)
        validate_source_context({'base_commit':ISSUE.base_commit,'files':a},ISSUE)
        script=_v21_source_script();self.assertLessEqual(len(script),20_000)
        ast.parse(script,feature_version=(3,10))

    def test_exact_git_blobs_ignore_head_worktree_and_reject_bad_queries(self):
        import test_source_ranking as tests
        tests.SourceRankingTests.test_actual_git_retrieval_uses_exact_commit_not_head_or_worktree(self,grounded=True)

    @patch('differential_feedback.source_context.run_fixed_python_container')
    def test_dispatch_and_archive_grounded_code_only_when_selected(self, transport):
        transport.return_value=ContainerTransportResult(BoundedResult(0,json.dumps({
            'kind':'context','base_commit':ISSUE.base_commit,'files':[]}).encode(),b'',False,False),PLAN.image_id)
        retrieve_buggy_source_context(PLAN,ISSUE,validation_profile='v20')
        self.assertEqual(transport.call_args.args[1],_v7_source_script())
        retrieve_buggy_source_context(PLAN,ISSUE,validation_profile='v21')
        self.assertEqual(transport.call_args.args[1],_v21_source_script())
        common={'study_id':'context','instance_ids':['pytest-dev__pytest-5692']}
        old=build_v4_input_bundle(fixtures.ROOT,common|{'validation_profile':'v20'})
        new=build_v4_input_bundle(fixtures.ROOT,common|{'validation_profile':'v21'})
        self.assertNotIn('src/differential_feedback/context_grounding.py',old['implementation_sha256'])
        self.assertIn('src/differential_feedback/context_grounding.py',new['implementation_sha256'])
        self.assertEqual(old['model_settings'],new['model_settings'])
        for arm in ('pair','target'):
            for phase in ('generation','revision'):
                self.assertEqual((fixtures.ROOT/f'prompts/{arm}_{phase}_issue_only_v20.txt').read_bytes(),
                                 (fixtures.ROOT/f'prompts/{arm}_{phase}_issue_only_v21.txt').read_bytes())


if __name__=='__main__':unittest.main()
