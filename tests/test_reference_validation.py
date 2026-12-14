from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from differential_feedback.approved_issues import ApprovedIssue
from differential_feedback.bounded_process import BoundedResult
from differential_feedback.reference_validation import (
    _PLUGIN, _SCRIPT, classify_reference_report, json_bytes, load_reference_input,
    ReferenceInput, run_reference_revision, summarize_reference,
)

ROOT = Path(__file__).resolve().parents[1]
NODE = "testing/test_example.py::test_issue[one]"
PASS = "testing/test_example.py::test_unchanged"
CODE_PATCH = "diff --git a/src/_pytest/example.py b/src/_pytest/example.py\n"
TEST_PATCH = "diff --git a/testing/test_example.py b/testing/test_example.py\n"
APPROVED = ApprovedIssue("pytest-dev__pytest-9001", "pytest-dev/pytest", "a" * 40,
                         "sha256:" + "b" * 64, "pytest_standalone_v1",
                         sha256(CODE_PATCH.encode()).hexdigest())


def reference():
    return ReferenceInput(APPROVED.instance_id, APPROVED.base_commit, APPROVED.image_id,
                          CODE_PATCH, TEST_PATCH, (NODE,), (PASS,), 1)


def message(failed=(NODE,)):
    events = [{"nodeid": node, "phase": phase,
               "outcome": "failed" if node in failed and phase == "call" else "passed"}
              for node in (NODE, PASS) for phase in ("setup", "call", "teardown")]
    return {"kind": "report", "exit_code": int(bool(failed)), "output_tail": "bounded",
            "report": {"exit_code": int(bool(failed)), "collected": [NODE, PASS],
                       "events": events, "collection_errors": []}}


def result(revision, evidence):
    return {"reference_sha256": reference().digest, "revision": revision,
            **classify_reference_report(evidence, (NODE, PASS)), "evidence": evidence}


class ReferenceValidationTests(unittest.TestCase):
    def test_complete_trusted_scripts_compile_and_preserve_environment_variable(self):
        compile(_SCRIPT, "trusted-reference-script", "exec")
        compile(_PLUGIN, "trusted-reference-plugin", "exec")
        self.assertIn('env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"]', _SCRIPT)
        self.assertNotIn("__REFERENCE_PLUGIN_SOURCE__", _SCRIPT)
        self.assertIn('"--tb=no"', _SCRIPT)

    def _row(self):
        return {"instance_id": APPROVED.instance_id, "repo": APPROVED.repo,
                "base_commit": APPROVED.base_commit, "patch": CODE_PATCH,
                "test_patch": TEST_PATCH, "FAIL_TO_PASS": json.dumps([NODE]),
                "PASS_TO_PASS": json.dumps([PASS])}

    def _load(self, rows, sample=5):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            path = Path(folder) / "metadata.json"
            path.write_text(json.dumps(rows), encoding="utf-8")
            return load_reference_input(path, APPROVED, pass_sample=sample)

    def test_metadata_accepts_both_list_encodings_and_deterministic_sample(self):
        row = self._row()
        row["PASS_TO_PASS"] = [PASS, "testing/test_example.py::test_aaa"]
        selected = self._load([row], 1)
        self.assertEqual(selected.pass_to_pass, ("testing/test_example.py::test_aaa",))
        self.assertEqual(selected.available_pass_to_pass, 2)
        self.assertNotEqual(selected.digest, self._load([row], 2).digest)

    def test_known_progress_artifacts_retained_and_never_repaired(self):
        row = self._row()
        row["PASS_TO_PASS"] = ["[100%]", PASS, "[", "[100%]------------------------------"]
        selected = self._load([row])
        self.assertEqual(selected.pass_to_pass, (PASS,))
        self.assertEqual(len(selected.excluded_pass_to_pass_artifacts), 3)
        row["FAIL_TO_PASS"] = ["[100%]"]
        with self.assertRaises(ValueError):
            self._load([row])

    def test_bad_nodeids_duplicate_overlap_and_patch_paths_fail_closed(self):
        for field, value in (("FAIL_TO_PASS", []), ("FAIL_TO_PASS", [NODE, NODE]),
                             ("PASS_TO_PASS", [NODE]), ("PASS_TO_PASS", ["not-a-test"]),
                             ("PASS_TO_PASS", ["testing/../test_x.py::test_x"]),
                             ("PASS_TO_PASS", ["testing/test_x.py::test_x\n--option"]),
                             ("test_patch", "diff --git a/src/x.py b/src/x.py\n"),
                             ("test_patch", TEST_PATCH + "new file mode 120000\n"),
                             ("test_patch", TEST_PATCH + "+++ b/../escape.py\n"),
                             ("test_patch", TEST_PATCH + "rename from testing/x.py\n")):
            with self.subTest(field=field, value=value):
                row = self._row(); row[field] = value
                with self.assertRaises(ValueError):
                    self._load([row])

    def test_pinned_fix_duplicate_metadata_and_sample_limits(self):
        for change in ({"patch": CODE_PATCH + "tampered"}, {"base_commit": "c" * 40},
                       {"repo": "another/repo"}):
            row = self._row(); row.update(change)
            with self.assertRaises(ValueError):
                self._load([row])
        with self.assertRaises(ValueError):
            self._load([self._row(), self._row()])
        for sample in (True, -1, 26):
            with self.assertRaises(ValueError):
                self._load([self._row()], sample)

    def test_exact_parameterized_ids_and_complete_transition(self):
        summary = summarize_reference(reference(), result("buggy", message()), result("fixed", message(())))
        self.assertEqual(summary["status"], "verified")
        self.assertEqual([row["group"] for row in summary["tests"]], ["FAIL_TO_PASS", "PASS_TO_PASS"])

    def test_passing_before_fix_or_pass_regression_is_a_mismatch(self):
        for buggy, fixed in ((message(()), message(())), (message(), message((PASS,)))):
            summary = summarize_reference(reference(), result("buggy", buggy), result("fixed", fixed))
            self.assertEqual(summary["status"], "mismatch")
            self.assertFalse(summary["issue_reproduction_verified"])

    def test_issue_reproduction_and_exact_metadata_agreement_remain_separate(self):
        ref = ReferenceInput(APPROVED.instance_id, APPROVED.base_commit, APPROVED.image_id,
                             CODE_PATCH, TEST_PATCH, (NODE, PASS), (), 0)
        before = result("buggy", message()); after = result("fixed", message(()))
        for value in (before, after):
            value["reference_sha256"] = ref.digest
        summary = summarize_reference(ref, before, after)
        self.assertEqual(summary["status"], "mismatch")
        self.assertTrue(summary["issue_reproduction_verified"])

    def test_missing_duplicate_extra_collection_and_exit_mismatch_are_inconclusive(self):
        original = message()
        cases = []
        for nodes in ([NODE], [NODE, NODE], [NODE, PASS, "extra"]):
            x = deepcopy(original); x["report"]["collected"] = nodes; cases.append(x)
        x = deepcopy(original); x["exit_code"] = 0; cases.append(x)
        x = deepcopy(original); x["report"]["exit_code"] = True; cases.append(x)
        x = deepcopy(original); x["report"]["collection_errors"] = ["bad"]; cases.append(x)
        x = deepcopy(original); x["report"]["events"].append(x["report"]["events"][0]); cases.append(x)
        x = deepcopy(original); x["report"]["events"].pop(); cases.append(x)
        for x in cases:
            self.assertEqual(classify_reference_report(x, (NODE, PASS))["status"], "inconclusive")

    def test_setup_teardown_skip_and_malformed_phase_cannot_be_bug_failure(self):
        for index, value in ((0, "failed"), (0, "skipped"), (2, "failed"), (1, "skipped"), (1, [])):
            x = message(); x["report"]["events"][index]["outcome"] = value
            self.assertEqual(classify_reference_report(x, (NODE, PASS))["status"], "inconclusive")
        for x in (None, [], {}, {"kind": "report", "report": []}):
            self.assertEqual(classify_reference_report(x, (NODE, PASS))["status"], "inconclusive")

    def test_summary_requires_bound_source_and_exact_revision(self):
        for field, value in (("reference_sha256", "c" * 64), ("revision", "fixed")):
            before = result("buggy", message()); before[field] = value
            with self.assertRaises(ValueError):
                summarize_reference(reference(), before, result("fixed", message(())))

    @patch("differential_feedback.reference_validation.run_fixed_python_container")
    def test_transport_uses_trusted_script_and_input_only_in_payload(self, transport):
        transport.return_value = SimpleNamespace(process=BoundedResult(0, json_bytes(message()), b"", False, False))
        actual = run_reference_revision(reference(), "buggy")
        self.assertEqual(actual["status"], "complete")
        plan, script, payload = transport.call_args.args
        self.assertEqual(script, _SCRIPT)
        self.assertNotIn(TEST_PATCH, script)
        self.assertEqual(json.loads(payload)["nodeids"], [NODE, PASS])
        self.assertEqual(plan.image_id, APPROVED.image_id)
        self.assertIn("--network=none", plan.docker_argv())

    @patch("differential_feedback.reference_validation.run_fixed_python_container")
    def test_bad_transport_is_recorded_without_retry(self, transport):
        for process in (BoundedResult(-9, b"", b"timeout", True, False),
                        BoundedResult(0, b"invalid", b"", False, False),
                        BoundedResult(1, json_bytes(message()), b"", False, False)):
            transport.reset_mock()
            transport.return_value = SimpleNamespace(process=process)
            self.assertEqual(run_reference_revision(reference(), "fixed")["status"], "inconclusive")
            self.assertEqual(transport.call_count, 1)

    def test_trusted_plugin_collects_nodeids_and_phase_evidence(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            destination = Path(folder) / "report.json"
            namespace = {}
            exec(compile(_PLUGIN, "reference-plugin", "exec"), namespace)
            namespace["pytest_collection_modifyitems"](None, None, [SimpleNamespace(nodeid=NODE)])
            for phase in ("setup", "call", "teardown"):
                namespace["pytest_runtest_logreport"](SimpleNamespace(nodeid=NODE, when=phase, outcome="passed"))
            with patch.dict("os.environ", {"DIFF_REFERENCE_REPORT": str(destination)}):
                namespace["pytest_sessionfinish"](None, 0)
            report = json.loads(destination.read_text())
            self.assertEqual(report["collected"], [NODE])
            self.assertEqual(len(report["events"]), 3)

    def test_real_preview_has_no_docker_or_output_writes(self):
        spec = importlib.util.spec_from_file_location("reference_cli", ROOT / "scripts/validate_study_references.py")
        cli = importlib.util.module_from_spec(spec); spec.loader.exec_module(cli)
        with patch.object(cli, "_directory", side_effect=AssertionError("preview wrote output")), \
                patch.object(cli, "run_reference_revision", side_effect=AssertionError("preview ran Docker")):
            preview = cli.validate(ROOT / "config/studies/v9_broader_development.plan.json")
        self.assertEqual(len(preview["issues"]), 6)
        self.assertEqual(preview["docker_requests_sent"], 0)
        self.assertEqual(len(preview["issues"][1]["excluded_pass_to_pass_artifacts"]), 3)

    def test_cli_resume_replays_evidence_without_execution_and_rejects_tampering(self):
        spec = importlib.util.spec_from_file_location("reference_cli_cache", ROOT / "scripts/validate_study_references.py")
        cli = importlib.util.module_from_spec(spec); spec.loader.exec_module(cli)
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder).resolve()
            (root / "config/studies").mkdir(parents=True)
            (root / "runs").mkdir()
            for relative in ("scripts/validate_study_references.py", "src/differential_feedback/reference_validation.py",
                             "src/differential_feedback/container_transport.py", "src/differential_feedback/container_plan.py",
                             "src/differential_feedback/bounded_process.py", "src/differential_feedback/fixed_verification.py",
                             "src/differential_feedback/approved_issues.py"):
                destination = root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes((ROOT / relative).read_bytes())
            plan = root / "config/studies/example.plan.json"
            plan.write_text(json.dumps({"study_id": "example", "instance_ids": [APPROVED.instance_id]}))
            with patch.object(cli, "ROOT", root), patch.object(cli, "validate_v4_input_bundle"), \
                    patch.object(cli, "load_approved_issue", return_value=APPROVED), \
                    patch.object(cli, "load_reference_input", return_value=reference()), \
                    patch.object(cli, "run_reference_revision") as execute:
                execute.side_effect = [result("buggy", message()), result("fixed", message(()))]
                first = cli.validate(plan, execute=True)
                self.assertTrue(first["all_selected_transitions_verified"])
                output = Path(first["output_directory"])
                original = (output / "summary.json").read_bytes()
                execute.reset_mock(); execute.side_effect = AssertionError("cached execution")
                self.assertEqual(first, cli.validate(plan, execute=True))
                execute.assert_not_called()
                cached = output / f"{APPROVED.instance_id}-buggy.json"
                changed = json.loads(cached.read_text()); changed["tests"][NODE] = "passed"
                cached.write_bytes(json_bytes(changed))
                with self.assertRaisesRegex(ValueError, "phase evidence"):
                    cli.validate(plan, execute=True)
                self.assertFalse((output / "validation.lock").exists())
                changed_plan = root / "config/studies/second.plan.json"
                changed_plan.write_text(json.dumps({"study_id": "second", "instance_ids": [APPROVED.instance_id]}))
                module = root / "src/differential_feedback/reference_validation.py"
                def change_implementation(*args):
                    module.write_bytes(module.read_bytes() + b"\n# changed mid-run\n")
                    return result("buggy", message())
                execute.side_effect = change_implementation
                with self.assertRaisesRegex(ValueError, "changed during validation"):
                    cli.validate(changed_plan, execute=True)
                self.assertEqual((output / "summary.json").read_bytes(), original)

    def test_publish_preserves_first_output_and_rejects_invalid_directory(self):
        spec = importlib.util.spec_from_file_location("reference_cli_write", ROOT / "scripts/validate_study_references.py")
        cli = importlib.util.module_from_spec(spec); spec.loader.exec_module(cli)
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            destination = Path(folder).resolve() / "result.json"
            cli._publish(destination, {"status": "inconclusive"})
            original = destination.read_bytes()
            cli._publish(destination, {"status": "inconclusive"})
            with self.assertRaisesRegex(ValueError, "refusing"):
                cli._publish(destination, {"status": "verified"})
            self.assertEqual(destination.read_bytes(), original)
            with self.assertRaises(ValueError):
                cli._directory(destination)

    def test_invalid_assembled_script_is_caught_before_docker(self):
        with patch("differential_feedback.reference_validation._SCRIPT", "invalid ! python"), \
                patch("differential_feedback.reference_validation.run_fixed_python_container") as transport:
            with self.assertRaises(SyntaxError):
                run_reference_revision(reference(), "buggy")
            transport.assert_not_called()


if __name__ == "__main__":
    unittest.main()
