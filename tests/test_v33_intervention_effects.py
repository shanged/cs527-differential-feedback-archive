import unittest
from differential_feedback.intervention_effects import intervention_evidence,branch_marker_oracle_codes
import test_v7_review as v7


class InterventionEffectsTests(unittest.TestCase):
    def test_two_consumers_are_reported_without_guessing_semantics(self):
        source='condition="skip"\na.write_text(template.replace("VALUE",condition))\nb.write_text(template.replace("VALUE",condition))\n'
        e=intervention_evidence(source,{'binding':'condition','literal_type':'str','value':'(skip)'})
        self.assertEqual(e['direct_write_consumer_count'],2)
        self.assertIn('ALL',e['multi_site_warning'])
        self.assertEqual(len(e['direct_write_consumers']),2)

    def test_wrong_qualification_is_explained_but_not_automatically_corrected(self):
        source='child_program='+repr('right=b"42"\nassert b"" == right\n')
        e=intervention_evidence(source,{'binding':'child/right','literal_type':'str','value':'42'})
        self.assertEqual(e['unique_same_leaf_binding'],'child_program/right')
        self.assertFalse(e['selector_matches_exactly'])
        self.assertIn('b"" == right',e['comparisons_reading_binding'])

    def test_inline_write_has_no_admitted_nested_selector(self):
        e=intervention_evidence('child.write_text("right = 42\\nassert right == 0\\n")',
            {'binding':'child/right','literal_type':'int','value':'1'})
        self.assertTrue(e['unsupported_inline_program_writes'])
        self.assertNotIn('unique_same_leaf_binding',e)

    def test_trigger_only_synthetic_marker_cannot_be_a_common_positive_oracle(self):
        child='trigger=True\nif trigger:\n    print("MARKER")\n'
        candidate={'target_test':'child='+repr(child)+'\nassert "MARKER" in output\n'}
        self.assertEqual(branch_marker_oracle_codes(candidate,{'binding':'child/trigger'}),('trigger_only_marker_oracle',))
        for program in ('trigger=True\nprint("MARKER")\nif trigger:\n    raise ValueError()\n',
                'trigger=True\nif trigger:\n    print("MARKER")\nelse:\n    print("MARKER")\n'):
            self.assertFalse(branch_marker_oracle_codes({'target_test':'child='+repr(program)+'\nassert "MARKER" in output'}, {'binding':'trigger'}))
        self.assertFalse(branch_marker_oracle_codes({'target_test':'child='+repr(child)+'\nassert "real diagnostic" not in output'}, {'binding':'trigger'}))

    def test_repaired_workflow_remains_strict_and_auditable(self):
        run,record,calls,executed=v7.run_case(profile='v33',verdicts=('unclear','aligned'))
        self.assertEqual(run.status,'accepted_on_buggy_revision')
        import json
        context=json.loads(calls[2]['input'])['untrusted_revision_context']
        self.assertIn('intervention_effects',context['feedback'])
        from differential_feedback.run_records import accepted_run_to_issue_result
        accepted_run_to_issue_result(record)


if __name__=='__main__':unittest.main()
