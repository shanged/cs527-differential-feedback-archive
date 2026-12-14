"""Positive and adversarial examples for the bounded v6 oracle screen."""

import json
from pathlib import Path
import unittest

from differential_feedback.candidate import parse_candidate_object, TargetCandidate
from differential_feedback.quality_policy import validate_pair_v4, validate_pair_v6, validate_target_v6
from differential_feedback.semantic_checks import audit_oracle_semantics


ROOT = Path(__file__).resolve().parents[1]


def pair(target, control):
    return {"target_test": target, "control_test": control, "intended_delta": "Only the input changes.",
            "expected_buggy_behavior": {"target": "fails", "control": "passes"}}


def codes(candidate):
    return {row["code"] for row in audit_oracle_semantics(candidate)["findings"]}


def diagnostic(*, precondition="", command="subprocess.run(['python', '-m', 'pytest', str(path)])", output="result.stdout + result.stderr"):
    return ("import subprocess\n"
            "def test_diagnostic(tmp_path):\n"
            "    path = tmp_path / 'test_inner.py'\n"
            "    path.write_text('def test_inner():\\n    assert 1 == 2\\n')\n"
            f"    result = {command}\n" + precondition +
            f"    output = {output}\n"
            "    assert 'unwanted message' not in output\n")


class SemanticCheckTests(unittest.TestCase):
    def test_one_inline_call_input_change_is_allowed_with_fixed_literal_oracle(self):
        target = "def test_input():\n    assert f(0) == 1\n"
        control = target.replace("f(0)", "f(1)")
        candidate = parse_candidate_object(pair(target, control))
        self.assertFalse(validate_pair_v4(candidate).valid)
        self.assertTrue(validate_pair_v6(candidate).valid)

    def test_inline_input_exception_does_not_allow_oracle_or_operator_changes(self):
        target = "def test_input():\n    assert f(0, 2) == 1\n"
        for control in [target.replace("== 1", "== 2"), target.replace("f(0, 2)", "f(1, 3)"),
                        target.replace("f(0, 2)", "g(0, 2)"), target.replace("== 1", "!= 1")]:
            self.assertFalse(validate_pair_v6(parse_candidate_object(pair(target, control))).valid)

    def test_frozen_v4_concerns_are_detected_without_rewriting_results(self):
        manifest = json.loads((ROOT / "config/studies/v4_holdout.json").read_text())
        expected = {"pytest-dev__pytest-5227": "control_expectation_input_collision",
                    "pytest-dev__pytest-5495": "diagnostic_output_precondition_missing"}
        for issue in manifest["issues"][:2]:
            run = json.loads((ROOT / issue["differential"]["run_artifact"]).read_text())
            candidate = parse_candidate_object(run["attempts"][-1]["analysis"]["candidate"])
            self.assertTrue(validate_pair_v4(candidate).valid)
            checked = validate_pair_v6(candidate)
            self.assertFalse(checked.valid)
            self.assertIn(expected[issue["instance_id"]], {f.code for f in checked.findings})

    def test_conditional_expected_value_and_alias_are_not_input_exemptions(self):
        for expected in ["'fixture [session scope]' if scope == 'session' else 'fixture'",
                         "f'fixture {scope}'", "'fixture ' + scope"]:
            source = ("def test_scope():\n    scope = {scope!r}\n"
                      f"    expected = {expected}\n"
                      "    alias = expected\n    observed = invoke(scope)\n    assert alias in observed\n")
            candidate = pair(source.format(scope="session"), source.format(scope="function")) if "{scope}" not in expected else None
            if candidate is None:
                source = source.replace("{scope!r}", "'session'")
                candidate = pair(source, source.replace("'session'", "'function'"))
            self.assertIn("oracle_resolved_expectation_changed", codes(candidate))

    def test_inline_conditional_and_literal_comparisons_resolve(self):
        source = ("def test_scope():\n    scope = {scope!r}\n    output = invoke(scope)\n"
                  "    assert ('long expectation' if scope == 'session' else 'short') in output\n")
        self.assertIn("oracle_resolved_expectation_changed", codes(pair(
            source.format(scope="session"), source.format(scope="function"))))

    def test_direct_input_relative_oracle_and_identity_alias_remain_allowed(self):
        source = ("def test_scope():\n    scope = {scope!r}\n    alias = scope\n"
                  "    output = invoke(scope)\n    assert alias in output\n")
        self.assertFalse(codes(pair(source.format(scope="session"), source.format(scope="function"))))

    def test_fixed_expectation_and_changed_operation_input_remain_allowed(self):
        source = ("def test_boundary():\n    value = {value}\n    output = invoke(value)\n"
                  "    expected = 'correct'\n    alias = expected\n    assert alias == output\n")
        candidate = parse_candidate_object(pair(source.format(value=0), source.format(value=1)))
        self.assertTrue(validate_pair_v6(candidate).valid)

    def test_reassignment_uses_current_value_not_stale_alias_binding(self):
        source = ("def test_scope():\n    scope = {scope!r}\n"
                  "    expected = 'long' if scope == 'session' else 'short'\n"
                  "    expected = 'fixed'\n    output = invoke(scope)\n    assert expected in output\n")
        self.assertFalse(codes(pair(source.format(scope="session"), source.format(scope="function"))))

    def test_rebound_input_does_not_exempt_a_stale_expected_alias(self):
        source = ("def test_scope():\n    scope = {scope!r}\n    expected = scope\n"
                  "    scope = 'fixed'\n    output = invoke(scope)\n    assert expected in output\n")
        self.assertIn("oracle_resolved_expectation_changed", codes(pair(
            source.format(scope="session"), source.format(scope="function"))))

    def test_known_record_alias_writes_update_all_record_aliases(self):
        source = ("from types import SimpleNamespace\ndef test_record():\n"
                  "    record = SimpleNamespace(name='old', pathname='/tmp/module.py')\n    alias = record\n"
                  "    alias.name = {name!r}\n    output = format_record(record)\n    assert record.name in output\n")
        self.assertIn("control_expectation_input_collision", codes(pair(
            source.format(name="pkg.module"), source.format(name="module.py"))))

    def test_analysis_limits_and_unknown_cycles_terminate_without_execution(self):
        oversized_ast = "def test_nodes():\n    values = [" + ",".join(["1"] * 6100) + "]\n    assert observed == values\n"
        self.assertIn("oracle_analysis_unavailable", codes({"target_test": oversized_ast}))
        with self.assertRaises(ValueError):
            audit_oracle_semantics({"target_test": "x" * 20001})
        cyclic = "def test_cycle():\n    a = b\n    b = a\n    assert invoke() == a\n"
        self.assertEqual(audit_oracle_semantics({"target_test": cyclic})["semantic_validity"], "not_established")
        class_test = "class TestCase:\n    def test_case(self):\n        assert invoke() == 1\n"
        self.assertIn("oracle_analysis_unavailable", codes({"target_test": class_test}))

    def test_conditional_exception_and_match_expectations_are_checked(self):
        for declaration, use in [
            ("expected = ValueError if flag else Exception", "expected"),
            ("expected = 'precise' if flag else ''", "ValueError, match=expected"),
        ]:
            source = ("import pytest\ndef test_exception():\n    flag = {flag}\n"
                      f"    {declaration}\n    with pytest.raises({use}):\n        invoke(flag)\n")
            self.assertIn("oracle_resolved_exception_changed", codes(pair(
                source.format(flag=True), source.format(flag=False))))

    def test_same_exception_oracle_with_changed_body_is_allowed(self):
        source = "import pytest\ndef test_exception():\n    with pytest.raises(ValueError):\n        invoke({})\n"
        self.assertTrue(validate_pair_v6(parse_candidate_object(pair(source.format(0), source.format(1)))).valid)

    def test_arbitrary_constructor_keywords_are_not_assumed_to_be_observed_fields(self):
        source = "def test_record():\n    record = make_record(name='input')\n    assert record.name == 'input'\n"
        self.assertNotIn("oracle_resolved_constant", codes({"target_test": source}))

    def test_literal_only_alias_assertion_is_not_a_reproduction_oracle(self):
        source = "def test_constant():\n    value = 1\n    expected = 2\n    assert value == expected\n"
        self.assertIn("oracle_resolved_constant", codes({"target_test": source}))

    def test_early_return_or_unresolved_guard_cannot_bypass_oracle(self):
        for source in ["def test_return():\n    return\n    assert invoke() == 1\n",
                       "def test_return():\n    if condition():\n        return\n    assert invoke() == 1\n"]:
            self.assertTrue(codes({"target_test": source}) & {
                "oracle_early_exit_unverified", "oracle_control_flow_unverified"})

    def test_known_trigger_cannot_bypass_control_assertion(self):
        source = ("def test_scope():\n    flag = {flag}\n    output = invoke(flag)\n"
                  "    if flag:\n        assert output == 'correct'\n")
        self.assertIn("oracle_reachability_differs", codes(pair(
            source.format(flag=True), source.format(flag=False))))

    def test_unresolved_branch_or_caught_assertion_is_not_claimed_safe(self):
        for source in ["def test_x():\n    if invoke():\n        assert 'bad' not in output\n",
                       "def test_x():\n    try:\n        assert 'bad' not in output\n    except AssertionError:\n        pass\n"]:
            self.assertIn("oracle_control_flow_unverified", codes({"target_test": source}))

    def test_negative_output_requires_a_preceding_same_process_precondition(self):
        self.assertIn("diagnostic_output_precondition_missing", codes({"target_test": diagnostic()}))
        for precondition in ["    assert result.returncode == 1\n", "    assert 0 == result.returncode\n"]:
            self.assertNotIn("diagnostic_output_precondition_missing", codes({
                "target_test": diagnostic(precondition=precondition)}))

    def test_result_and_output_aliases_are_tracked(self):
        source = diagnostic(precondition="    alias = result\n    assert alias.returncode == 1\n",
                            output="alias.stdout")
        self.assertNotIn("diagnostic_output_precondition_missing", codes({"target_test": source}))
        source = diagnostic().replace("    assert 'unwanted", "    alias = output\n    assert 'unwanted").replace("not in output", "not in alias")
        self.assertIn("diagnostic_output_precondition_missing", codes({"target_test": source}))

    def test_wrong_process_late_conditional_and_bool_preconditions_do_not_count(self):
        for precondition in [
            "    other = subprocess.run(['echo'])\n    assert other.returncode == 1\n",
            "    assert result.returncode == True\n",
            "    assert result.returncode == 1 or allowed\n",
            "    if allowed:\n        assert result.returncode == 1\n",
        ]:
            self.assertIn("diagnostic_output_precondition_missing", codes({
                "target_test": diagnostic(precondition=precondition)}))
        source = diagnostic() + "    assert result.returncode == 1\n"
        self.assertIn("diagnostic_output_precondition_missing", codes({"target_test": source}))

    def test_import_alias_and_keyword_argv_are_supported(self):
        source = diagnostic(command="run(args=argv)").replace("import subprocess", "from subprocess import run")
        self.assertIn("diagnostic_output_precondition_missing", codes({"target_test": source}))

    def test_negative_output_flow_survives_formatting_containers_and_negation(self):
        for output in ["f'{result.stdout}{result.stderr}'", "''.join([result.stdout, result.stderr])",
                       "[result.stdout][0]", "str(result)"]:
            self.assertIn("diagnostic_output_precondition_missing", codes({"target_test": diagnostic(output=output)}))
        source = diagnostic().replace("assert 'unwanted message' not in output", "assert not ('unwanted message' in output)")
        self.assertIn("diagnostic_output_precondition_missing", codes({"target_test": source}))

    def test_popen_wait_precondition_is_tied_to_the_same_process(self):
        source = diagnostic(command="subprocess.Popen(argv)",
                            precondition="    output = result.communicate()[0]\n    assert result.wait() == 1\n",
                            output="result.stdout.read()")
        self.assertNotIn("diagnostic_output_precondition_missing", codes({"target_test": source}))
        source = source.replace("    assert result.wait() == 1\n", "")
        self.assertIn("diagnostic_output_precondition_missing", codes({"target_test": source}))

    def test_precondition_cannot_be_reused_after_process_reassignment(self):
        source = diagnostic(precondition="    assert result.returncode == 1\n    result = subprocess.run(['echo'])\n")
        self.assertIn("diagnostic_output_precondition_missing", codes({"target_test": source}))

    def test_positive_output_oracles_do_not_need_this_negative_check_guard(self):
        source = diagnostic().replace("not in output", "in output")
        self.assertNotIn("diagnostic_output_precondition_missing", codes({"target_test": source}))

    def test_single_target_baseline_has_matching_precondition_rule(self):
        self.assertFalse(validate_target_v6(TargetCandidate(diagnostic(), "fails")).valid)
        self.assertTrue(validate_target_v6(TargetCandidate(
            diagnostic(precondition="    assert result.returncode == 1\n"), "fails")).valid)

    def test_candidate_code_is_never_executed_and_unknown_is_not_a_verdict(self):
        source = "def test_unknown():\n    result = arbitrary_call()\n    assert result == expected\n"
        audit = audit_oracle_semantics({"target_test": source})
        self.assertEqual(audit["semantic_validity"], "not_established")
        self.assertFalse(audit["findings"])
        for candidate in [{}, {"target_test": ""}, {"target_test": 5}]:
            if candidate:
                with self.assertRaises(ValueError):
                    audit_oracle_semantics(candidate)


if __name__ == "__main__":
    unittest.main()
