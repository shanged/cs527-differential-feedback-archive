"""Bounded contrast regressions; no candidate source is executed."""

from dataclasses import replace
import unittest

from differential_feedback.candidate import parse_candidate_object
from differential_feedback.control_contrast import audit_control_contrast
from differential_feedback.quality_policy import validate_pair_v6, validate_pair_v7
from test_v5_repair import PAIR
from test_v7_review import run_case


def pair(target_body, control_body):
    return parse_candidate_object(dict(PAIR,
        target_test="def test_boundary():\n    " + target_body + "\n    assert value == 1\n",
        control_test="def test_boundary():\n    " + control_body + "\n    assert value == 1\n"))


class ControlContrastTests(unittest.TestCase):
    def test_one_literal_input_and_signed_boundary_change_are_supported(self):
        for left, right in (("value = f(0)", "value = f(1)"),
                            ("value = f(-1)", "value = f(1)"),
                            ("value = f(flag=False)", "value = f(flag=True)")):
            self.assertTrue(validate_pair_v7(pair(left, right)).valid)

    def test_operation_change_previously_admitted_is_rejected_only_in_v7(self):
        candidate = pair("value = f(0)", "value = g(0)")
        self.assertTrue(validate_pair_v6(candidate).valid)
        result = validate_pair_v7(candidate)
        self.assertFalse(result.valid)
        self.assertIn("control_operation_changed", [row.code for row in result.findings])

    def test_multiple_literal_inputs_are_rejected(self):
        candidate = pair("value = f(0, 0)", "value = f(1, 1)")
        self.assertTrue(validate_pair_v6(candidate).valid)
        self.assertIn("control_multiple_trigger_changes", [row.code for row in validate_pair_v7(candidate).findings])

    def test_single_shared_binding_can_propagate_to_multiple_uses(self):
        left = "def test_boundary():\n    trigger = 0\n    value = f(trigger, trigger)\n    assert value == 1\n"
        right = left.replace("trigger = 0", "trigger = 1")
        self.assertEqual(audit_control_contrast(left, right), ())

    def test_operation_import_alias_fixture_and_control_flow_changes_are_not_literal_deltas(self):
        examples = (
            ("from a import f\n", "from b import f\n"),
            ("def test_case(first):\n    assert f(first)\n", "def test_case(second):\n    assert f(second)\n"),
            ("x = f(0)\n", "x = f(0)\ng(1)\n"),
            ("x = obj.first(0)\n", "x = obj.second(1)\n"),
            ("if x:\n    f(0)\n", "if y:\n    f(1)\n"),
        )
        for left, right in examples:
            with self.subTest(left=left):
                self.assertTrue(audit_control_contrast(left, right))

    def test_comments_and_formatting_cannot_substitute_for_trigger(self):
        self.assertEqual(audit_control_contrast("x=f(1) # target\n", "x = f(1) # control\n"),
                         ("control_trigger_delta_missing",))
        self.assertEqual(audit_control_contrast("x=f(0) # target\n", "x = f(1) # control\n"), ())

    def test_docstrings_and_test_names_are_not_silently_normalized(self):
        left = 'def test_case():\n    """first"""\n    f(0)\n'
        self.assertEqual(audit_control_contrast(left, left.replace('"""first"""', '"""second"""').replace("f(0)", "f(1)")),
                         ("control_multiple_trigger_changes",))
        self.assertEqual(audit_control_contrast(left, left.replace("test_case", "test_other")),
                         ("control_shared_structure_changed",))

    def test_embedded_python_operation_and_multiple_delta_cannot_hide_in_string(self):
        for left_inner, right_inner, expected in (
            ("def test_inner():\n    assert f(0)\n", "def test_inner():\n    assert g(1)\n", "control_operation_changed"),
            ("def test_inner(): assert f(0, 0)", "def test_inner(): assert f(1, 1)", "control_multiple_trigger_changes"),
            ("def test_inner(): assert f(0)", "def test_inner(): assert f(1)", None),
        ):
            left = f"path.write_text({left_inner!r})\n"
            right = f"path.write_text({right_inner!r})\n"
            self.assertEqual(audit_control_contrast(left, right), (expected,) if expected else ())

    def test_generated_program_cannot_be_replaced_with_opaque_text(self):
        self.assertEqual(audit_control_contrast("path.write_text('def test_inner(): assert f(0)')",
                         "path.write_text('not python code!')"), ("control_embedded_program_changed",))

    def test_invalid_and_oversized_inputs_fail_closed(self):
        for left, right in (("def broken(", "x=1"), ("x" * 20_001, "x=1"), (None, "x=1")):
            self.assertEqual(audit_control_contrast(left, right), ("control_contrast_unavailable",))
        enormous = "x = [" + ",".join("1" for _ in range(4100)) + "]"
        self.assertEqual(audit_control_contrast(enormous, enormous.replace("1", "2", 1)),
                         ("control_contrast_too_complex",))

    def test_literal_input_strings_and_bytes_are_supported(self):
        self.assertEqual(audit_control_contrast("f('session')", "f('function')"), ())
        self.assertEqual(audit_control_contrast("f(b'abc')", "f(b'abd')"), ())

    def test_existing_oracle_guards_still_reject_changed_expectations(self):
        candidate = replace(pair("value = f(0)", "value = f(1)"),
                            control_test="def test_boundary():\n    value = f(1)\n    assert value == 2\n")
        self.assertFalse(validate_pair_v7(candidate).valid)

    def test_runtime_static_rejection_uses_no_execution_or_review(self):
        candidate = dict(PAIR, control_test=PAIR["control_test"].replace("f(1)", "g(1)"))
        run, record, calls, executed = run_case(candidates=[candidate])
        self.assertEqual(run.status, "alignment_review_budget_exhausted")
        self.assertEqual(len(calls), 3)
        self.assertFalse(executed)
        self.assertTrue(all(row["state"] == "static_rejected" for row in record["attempts"]))
        from differential_feedback.run_records import rejected_run_to_issue_result
        rejected_run_to_issue_result(record)


if __name__ == "__main__":
    unittest.main()
