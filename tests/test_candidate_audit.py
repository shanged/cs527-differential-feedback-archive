import unittest

from differential_feedback.candidate_audit import audit_candidate, audit_completed_run


def nested_source(function_name: str) -> str:
    return (
        "import subprocess\n"
        "def test_outer(tmp_path):\n"
        "    path = tmp_path / 'test_inner.py'\n"
        f"    path.write_text(\"def {function_name}():\\n    assert True\\n\")\n"
        "    result = subprocess.run(['python', '-m', 'pytest', str(path)])\n"
        "    assert result.returncode == 1\n"
    )


class CandidateAuditTests(unittest.TestCase):
    def test_flags_only_top_level_unconditional_failure_oracles(self):
        for body in ("assert False", "assert 0", "raise AssertionError('bug')",
                     "pytest.fail('bug')"):
            with self.subTest(body=body):
                source = f"def test_case():\n    {body}\n"
                findings = audit_candidate({"target_test": source})["findings"]
                self.assertIn("unconditional_failure_oracle",
                              {finding["code"] for finding in findings})
        conditional = "def test_case():\n    if broken:\n        assert False\n"
        findings = audit_candidate({"target_test": conditional})["findings"]
        self.assertNotIn("unconditional_failure_oracle",
                         {finding["code"] for finding in findings})

    def test_flags_zero_collectable_inner_tests_from_pilot_failure(self):
        audit = audit_candidate({"target_test": nested_source("case")})
        self.assertTrue(audit["requires_review"])
        self.assertIn("inner_pytest_no_test_function",
                      {finding["code"] for finding in audit["findings"]})

    def test_collected_inner_test_does_not_raise_zero_collection_flag(self):
        audit = audit_candidate({"target_test": nested_source("test_case")})
        self.assertFalse(audit["requires_review"])

    def test_flags_zero_collection_for_direct_popen(self):
        source = nested_source("case").replace("subprocess.run(", "subprocess.Popen(")
        audit = audit_candidate({"target_test": source})
        self.assertIn("inner_pytest_no_test_function",
                      {finding["code"] for finding in audit["findings"]})

    def test_concatenated_inner_source_with_non_test_function_is_flagged(self):
        source = (
            "import subprocess\n"
            "def test_outer(tmp_path):\n"
            "    path = tmp_path / 'test_inner.py'\n"
            "    path.write_text(\"def case():\\n    pass\\n\" + \"\\n\")\n"
            "    result = subprocess.run(['python', '-m', 'pytest', str(path)])\n"
            "    assert result.returncode == 1\n"
        )
        audit = audit_candidate({"target_test": source})
        self.assertIn("inner_pytest_no_test_function",
                      {finding["code"] for finding in audit["findings"]})

    def test_dynamic_inner_source_is_unverified_not_rejected(self):
        source = (
            "import subprocess\n"
            "def test_outer(tmp_path):\n"
            "    path = tmp_path / 'test_inner.py'\n"
            "    extra = 'def test_case():\\n    assert True\\n'\n"
            "    path.write_text(f'def helper():\\n    pass\\n{extra}')\n"
            "    result = subprocess.run(['python', '-m', 'pytest', str(path)])\n"
            "    assert result.returncode == 0\n"
        )
        audit = audit_candidate({"target_test": source})
        codes = {finding["code"] for finding in audit["findings"]}
        self.assertIn("inner_pytest_source_unverified", codes)
        self.assertNotIn("inner_pytest_no_test_function", codes)

    def test_empty_or_nested_only_inner_file_is_rejected(self):
        for inner_source in ("", "def helper():\n    def test_hidden():\n        pass\n"):
            with self.subTest(inner_source=inner_source):
                source = (
                    "import subprocess\n"
                    "def test_outer(tmp_path):\n"
                    "    path = tmp_path / 'test_inner.py'\n"
                    f"    path.write_text({inner_source!r})\n"
                    "    result = subprocess.run(['python', '-m', 'pytest', str(path)])\n"
                    "    assert result.returncode == 0\n"
                )
                codes = {finding["code"] for finding in
                         audit_candidate({"target_test": source})["findings"]}
                self.assertIn("inner_pytest_no_test_function", codes)

    def test_unrelated_written_file_does_not_trigger_zero_collection_flag(self):
        source = (
            "import subprocess\n"
            "def test_outer(tmp_path):\n"
            "    path = tmp_path / 'test_inner.py'\n"
            "    helper = tmp_path / 'helper.py'\n"
            "    helper.write_text('def helper():\\n    pass\\n')\n"
            "    path.write_text('def test_case():\\n    assert True\\n')\n"
            "    result = subprocess.run(['python', '-m', 'pytest', str(path)])\n"
            "    assert result.returncode == 0\n"
        )
        codes = {finding["code"] for finding in
                 audit_candidate({"target_test": source})["findings"]}
        self.assertNotIn("inner_pytest_no_test_function", codes)

    def test_flags_changed_oracle_for_control_review(self):
        target = "def test_scope():\n    scope = 'session'\n    assert '[session scope]' in output\n"
        control = "def test_scope():\n    scope = 'function'\n    assert 'fixture listed' in output\n"
        audit = audit_candidate({"target_test": target, "control_test": control})
        self.assertIn("oracle_structure_differs",
                      {finding["code"] for finding in audit["findings"]})

    def test_same_oracle_with_different_trigger_is_not_flagged(self):
        target = "def test_scope():\n    scope = 'session'\n    output = invoke(scope)\n    assert 'ok' in output\n"
        control = "def test_scope():\n    scope = 'function'\n    output = invoke(scope)\n    assert 'ok' in output\n"
        audit = audit_candidate({"target_test": target, "control_test": control})
        self.assertFalse(audit["requires_review"])

    def test_flags_changed_assertion_only_literal_binding(self):
        target = ("def test_scope():\n"
                  "    expected = 'fixture [session scope]'\n"
                  "    assert expected in output\n")
        control = target.replace("fixture [session scope]", "fixture")
        codes = {finding["code"] for finding in audit_candidate(
            {"target_test": target, "control_test": control})["findings"]}
        self.assertIn("oracle_expected_literal_changed", codes)

    def test_does_not_flag_literal_binding_used_in_setup(self):
        target = ("def test_scope():\n"
                  "    scope = 'session'\n"
                  "    output = invoke(scope)\n"
                  "    assert scope in output\n")
        control = target.replace("'session'", "'function'")
        codes = {finding["code"] for finding in audit_candidate(
            {"target_test": target, "control_test": control})["findings"]}
        self.assertNotIn("oracle_expected_literal_changed", codes)

    def test_flags_source_dependent_oracle_changed_by_control(self):
        base = (
            "def test_scope(tmp_path):\n"
            "    file = tmp_path / 'test_inner.py'\n"
            "    file.write_text(\"@pytest.fixture(scope='{scope}')\\n\")\n"
            "    output = 'fixture line'\n"
            "    assert ('[session scope]' in output) == "
            "(\"scope='session'\" in file.read_text())\n"
        )
        target = base.format(scope="session")
        control = base.format(scope="function")
        audit = audit_candidate({"target_test": target, "control_test": control})
        codes = {finding["code"] for finding in audit["findings"]}
        self.assertIn("source_dependent_oracle_changed", codes)
        self.assertNotIn("oracle_structure_differs", codes)

    def test_does_not_flag_source_change_without_source_based_oracle(self):
        target = ("def test_case(tmp_path):\n"
                  "    file = tmp_path / 'test_inner.py'\n"
                  "    file.write_text('target')\n"
                  "    assert 'expected' in output\n")
        control = target.replace("'target'", "'control'")
        codes = {finding["code"] for finding in audit_candidate(
            {"target_test": target, "control_test": control})["findings"]}
        self.assertNotIn("source_dependent_oracle_changed", codes)

    def test_flags_source_read_assigned_before_shared_assertion(self):
        base = ("def test_scope(tmp_path):\n"
                "    file = tmp_path / 'test_inner.py'\n"
                "    file.write_text('{scope}')\n"
                "    source = file.read_text()\n"
                "    assert ('session' in source) == ('session' in output)\n")
        audit = audit_candidate({"target_test": base.format(scope="session"),
                                 "control_test": base.format(scope="function")})
        codes = {finding["code"] for finding in audit["findings"]}
        self.assertIn("source_dependent_oracle_changed", codes)
        self.assertNotIn("oracle_structure_differs", codes)

    def test_does_not_infer_source_read_after_alias_reassignment(self):
        base = ("def test_scope(tmp_path):\n"
                "    file = tmp_path / 'test_inner.py'\n"
                "    file.write_text('{scope}')\n"
                "    source = file.read_text()\n"
                "    source = 'fixed expectation'\n"
                "    assert 'session' in source\n")
        audit = audit_candidate({"target_test": base.format(scope="session"),
                                 "control_test": base.format(scope="function")})
        codes = {finding["code"] for finding in audit["findings"]}
        self.assertNotIn("source_dependent_oracle_changed", codes)

    def test_same_raises_oracle_allows_different_body_trigger(self):
        target = "import pytest\ndef test_case():\n    with pytest.raises(ValueError):\n        f(0)\n"
        control = "import pytest\ndef test_case():\n    with pytest.raises(ValueError):\n        f(1)\n"
        audit = audit_candidate({"target_test": target, "control_test": control})
        self.assertFalse(audit["requires_review"])

    def test_completed_run_audits_last_attempt_only(self):
        run = {"instance_id": "issue-1", "status": "accepted_on_buggy_revision",
               "attempts": [
                   {"number": 1, "analysis": {"candidate": {"target_test": nested_source("case")}}},
                   {"number": 2, "analysis": {"candidate": {"target_test": nested_source("test_case")}}},
               ]}
        audit = audit_completed_run(run)
        self.assertEqual(audit["attempt_number"], 2)
        self.assertFalse(audit["requires_review"])

    def test_invalid_input_rejected(self):
        with self.assertRaises(ValueError):
            audit_candidate({"target_test": ""})
        with self.assertRaises(ValueError):
            audit_completed_run({"attempts": []})


if __name__ == "__main__":
    unittest.main()
