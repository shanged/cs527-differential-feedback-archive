from copy import deepcopy
import unittest

from differential_feedback.control_sites import catalog,construct_control,repair_schema,canonical_edit
from differential_feedback.binding_control import construct_binding_pair
from differential_feedback.contrast_review import _intervention

SOURCE='''def test_input(tmp_path):
    file = tmp_path / "__init__.py"
    file.write_text("assert False\\n")
    observed = file.exists()
    assert observed
'''


def proposal(source,selector,value,kind='str'):
    return {'target_test':source,'control_edit':{'binding':selector,'literal_type':kind,'value':value},
        'intended_delta':'Change the input while retaining the same operation and oracle.',
        'expected_buggy_behavior':{'target':'The reported trigger fails.','control':'The same requirement passes without the trigger.'}}


class ControlSitesTests(unittest.TestCase):
    def test_existing_source_bound_ini_contract_is_preserved(self):
        from test_v28_ini_control import logging_proposal
        p=logging_proposal();pair,edit,_=construct_control(p)
        self.assertEqual(pair['target_test'],p['target_test'])
        self.assertEqual(edit['literal_type'],'pytest_ini')
        self.assertEqual(next(x for x in catalog(p['target_test']) if x['binding']=='config_text')['recommended_literal_type'],'pytest_ini')
    def test_inline_path_literal_can_change_without_rewriting_target(self):
        site=next(x for x in catalog(SOURCE) if x['literal_repr']==repr('__init__.py'))
        pair,edit,_=construct_control(proposal(SOURCE,site['binding'],'ordinary.py'))
        self.assertEqual(pair['target_test'],SOURCE)
        self.assertEqual(pair['control_test'],SOURCE.replace(chr(34)+'__init__.py'+chr(34),repr('ordinary.py')))
        reconstructed,_=_intervention(SOURCE,edit)
        self.assertEqual(reconstructed,pair['control_test'])

    def test_schema_ids_are_source_bound_and_strict(self):
        site=next(x for x in catalog(SOURCE) if x['literal_repr']==repr('__init__.py'))
        choices=repair_schema(SOURCE)['properties']['control_edit']['properties']['binding']['enum']
        self.assertIn(site['binding'],choices);self.assertLessEqual(len(choices),32)
        with self.assertRaises(ValueError):construct_control(proposal(SOURCE+'\n',site['binding'],'ordinary.py'))
        with self.assertRaises(ValueError):construct_control(proposal(SOURCE,'invented_filename','ordinary.py'))

    def test_program_bodies_docstrings_and_assertion_literals_not_offered(self):
        source='''def test_input(tmp_path):
    """doc text"""
    child = "def test_child():\\n    assert False\\n"
    file = tmp_path / "input.py"
    file.write_text(child)
    assert file.name == "input.py"
'''
        entries=catalog(source)
        self.assertFalse(any(x['binding']=='child' for x in entries))
        self.assertFalse(any(x['literal_repr']==repr('doc text') for x in entries))
        path_sites=[x for x in entries if x['literal_repr']==repr('input.py')]
        self.assertEqual(len(path_sites),1)
        with self.assertRaises(ValueError):construct_control(proposal(source,path_sites[0]['binding'],'def replacement():\n    pass\n'))

    def test_python_bool_wire_alias_is_opt_in_and_recorded_canonically(self):
        source='''import math
def test_input():
    trigger = True
    observed = math.isfinite(trigger)
    assert observed
'''
        p=proposal(source,'trigger','False','bool')
        _,old_codes=construct_binding_pair(p)
        self.assertIn('control_binding_literal_invalid',old_codes)
        pair,edit,_=construct_control(p)
        self.assertEqual(edit['value'],'false');self.assertIn('trigger = False',pair['control_test'])
        self.assertEqual(p['control_edit']['value'],'False')
        with self.assertRaises(ValueError):canonical_edit({'binding':'trigger','literal_type':'bool','value':'FALSE'})

    def test_no_change_unused_binding_and_oversized_source_rejected(self):
        with self.assertRaises(ValueError):construct_control(proposal(SOURCE,next(x['binding'] for x in catalog(SOURCE) if x['literal_repr']==repr('__init__.py')),'__init__.py'))
        source=SOURCE.replace('    observed =','    unused = "example"\n    observed =')
        with self.assertRaises(ValueError):construct_control(proposal(source,'unused','other'))
        with self.assertRaises(ValueError):catalog('x'*20001)

    def test_oracle_alias_change_is_still_rejected(self):
        source='''def test_input(tmp_path):
    expected = "abc"
    actual = tmp_path.name
    assert actual == expected
'''
        with self.assertRaises(ValueError):construct_control(proposal(source,'expected','def'))

    def test_nested_site_ids_also_bind_the_complete_outer_target(self):
        child='from pathlib import Path\ndef test_inner():\n    observed = Path("inner.txt").exists()\n    assert observed\n'
        source='def test_outer(tmp_path):\n    child = '+repr(child)+'\n    assert tmp_path.exists()\n'
        first=next(x['binding'] for x in catalog(source) if x['literal_repr']==repr('inner.txt'))
        second=next(x['binding'] for x in catalog(source+'\n') if x['literal_repr']==repr('inner.txt'))
        self.assertNotEqual(first,second)

    def test_explicit_path_component_preserves_operation_and_target(self):
        source='''def test_input(tmp_path):
    unrelated = tmp_path / "unrelated"
    unrelated.mkdir()
    (unrelated / "__init__.py").write_text("assert False\\n")
    observed = unrelated.exists()
    assert observed
'''
        site=next(x for x in catalog(source,path_inputs=True) if x['literal_repr']==repr('__init__.py'))
        self.assertEqual(site['recommended_literal_type'],'path_component')
        with self.assertRaises(ValueError):construct_control(proposal(source,site['binding'],'module.py'))
        pair,edit,_=construct_control(proposal(source,site['binding'],'module.py','path_component'))
        self.assertEqual(pair['target_test'],source)
        self.assertEqual(pair['control_test'],source.replace('"__init__.py"',repr('module.py')))
        self.assertEqual(_intervention(source,edit)[0],pair['control_test'])
        for invalid in ('','..','/absolute','a/b','a\\b','x\n'):
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):
                construct_control(proposal(source,site['binding'],invalid,'path_component'))

    def test_path_component_never_normalizes_arbitrary_receivers(self):
        source=SOURCE.replace('file = tmp_path / "__init__.py"','file = tmp_path / "__init__.py"')
        site=next(x['binding'] for x in catalog(source) if x['literal_repr']==repr('__init__.py'))
        with self.assertRaises(ValueError):construct_control(proposal(source,site,'other.py','path_component'))
