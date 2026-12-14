"""Scripted provider/executor tests; these are not semantic effectiveness evidence."""

from copy import deepcopy
from dataclasses import asdict, replace
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

import test_v5_repair as fixtures
from differential_feedback.alignment_review import (build_alignment_evidence,
    prepare_alignment_request, validate_alignment_verdict)
from differential_feedback.baseline import run_baseline_with_callbacks
from differential_feedback.budget import BudgetLimits
from differential_feedback.models import Outcome, PairObservation, TestExecution
from differential_feedback.reviewed_workflow import final_generation_attempt
from differential_feedback.run_records import accepted_run_to_issue_result, rejected_run_to_issue_result
from differential_feedback.workflow import run_issue_with_callbacks


def review_response(payload, verdict="aligned", *, bad_quote=False, index=1):
    supplied = json.loads(payload["input"])
    evidence = supplied["untrusted_revision_context"]["alignment_evidence"]
    review = {"verdict": verdict,
              "issue_quote": supplied["public_issue"]["problem_statement"][:40],
              "test_quote": "assert value == 1",
              "failure_quote": "invented failure evidence" if bad_quote else "boundary mismatch",
              "reasoning": "Scripted fixture verdict for testing the review state machine and evidence binding.",
              "repair_guidance": "Preserve the intended boundary operation and fix the issue-specific mismatch."}
    if not bad_quote:
        for name in ('issue_quote', 'test_quote', 'failure_quote'):
            options = payload['text']['format']['schema']['properties'][name].get('enum')
            if options is not None and review[name] not in options:
                review[name] = next((item for item in options if item.strip()), '')
    catalog = supplied['untrusted_revision_context'].get('review_quote_catalog')
    if 'control_verdict' in payload['text']['format']['schema']['properties']:
        paired=evidence.get('paired_contrast')
        review.update(control_verdict=('valid' if paired['control_execution']['outcome']=='passed' else 'unclear') if paired else 'not_assessed',
            control_quote='',control_reasoning='Scripted control assessment for evidence and acceptance testing.')
    if catalog is not None and not bad_quote:
        for field, values in catalog.items():
            review[field] = next((key for key, value in values.items() if value == review[field] and (value or field!='control_quote' or not evidence.get('paired_contrast'))),
                                 next((key for key, value in values.items() if value), 'none'))
    response = fixtures.response("baseline")
    response["id"] = f"resp_review_{index}"
    response["output"][0]["content"][0]["text"] = json.dumps(review)
    return response


def run_case(arm="differential", *, verdicts=("aligned",), limits=fixtures.LIMITS,
             bad_quote=False, candidates=None, reviewer_override=None, execute_override=None,
             source_context=None, profile="v7", max_revisions=3):
    calls = []
    review_count = 0
    gen_count = 0

    def send(payload):
        nonlocal review_count, gen_count
        calls.append(deepcopy(payload))
        if payload["text"]["format"]["name"] == "issue_alignment_review":
            review_count += 1
            if reviewer_override is not None:
                return reviewer_override(payload)
            return review_response(payload, verdicts[min(review_count - 1, len(verdicts) - 1)],
                                   bad_quote=bad_quote, index=review_count)
        gen_count += 1
        response = fixtures.response(arm, profile=profile)
        response["id"] = f"resp_generation_{gen_count}"
        if candidates is not None:
            response["output"][0]["content"][0]["text"] = json.dumps(candidates[min(gen_count - 1, len(candidates) - 1)])
        return response

    executed = []

    def execute(candidate, number):
        executed.append(number)
        if execute_override is not None:
            return execute_override(candidate, number)
        target = TestExecution("target", Outcome.FAILED, 1,
                               stderr="AssertionError: boundary mismatch", duration_seconds=.25)
        return (target if arm == "baseline" else PairObservation(fixtures.ISSUE.instance_id, number,
                target, TestExecution("control", Outcome.PASSED, 0, duration_seconds=.25)))

    schema_name = "target" if arm == "baseline" else "pair_joint" if profile == "v37" else "pair_joint" if profile == "v37" else "pair_binding_ini" if profile in {'v28', 'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"} else "pair_binding" if profile in {"v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else "pair_edit" if profile in {"v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else "pair"
    function = run_baseline_with_callbacks if arm == "baseline" else run_issue_with_callbacks
    kwargs = {"execute_target" if arm == "baseline" else "execute_pair": execute}
    run = function(fixtures.ISSUE, "Generate.", "Revise.",
        json.loads((fixtures.ROOT / f"schemas/{schema_name}_candidate.schema.json").read_text()),
        fixtures.CONFIG, limits, send_request=send, validation_profile=profile,
        source_context=source_context, max_revisions=max_revisions, **kwargs)
    record = json.loads(json.dumps(run.to_dict(), default=lambda value: value.value))
    return run, record, calls, executed


class V7ReviewTests(unittest.TestCase):
    def test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self, profile="v7", repair_first_review=False):
        from test_study_collection import fixture, ISSUE_ID
        from differential_feedback.dataset import PublicIssueContext
        from differential_feedback.fixed_verification import freeze_accepted_target
        from differential_feedback.spend_ledger import SpendLedger
        from differential_feedback.study_collection import collect_study
        from differential_feedback.study_inputs import build_v4_input_bundle, bundle_bytes
        from differential_feedback.study_report import render_study_report
        from differential_feedback.study_review import build_study_review_materials

        bundle = build_v4_input_bundle(fixtures.ROOT, {"study_id": "mock_study",
            "validation_profile": profile, "instance_ids": [ISSUE_ID]})
        issue = PublicIssueContext(**bundle["public_issues"][ISSUE_ID])
        approved = bundle["approved_bindings"][ISSUE_ID]
        with tempfile.TemporaryDirectory(dir=fixtures.ROOT / "tests") as folder:
            root = Path(folder)
            path, manifest = fixture(root)
            ledger = SpendLedger(root / "runs/generation/ledger.jsonl")
            for arm, prefix in (("baseline", "target"), ("differential", "pair")):
                call_index = 0
                def sender(payload):
                    nonlocal call_index
                    call_index += 1
                    if payload["text"]["format"]["name"] == "issue_alignment_review":
                        response = review_response(payload, bad_quote=repair_first_review and call_index == 2)
                    else:
                        response = fixtures.response(arm, profile=profile)
                    response["id"] = f"mock_{arm}_{call_index}"
                    return response
                def execute(_, number):
                    target = TestExecution("target", Outcome.FAILED, 1, stderr="boundary mismatch", duration_seconds=.25)
                    return (target if arm == "baseline" else PairObservation(issue.instance_id, number,
                            target, TestExecution("control", Outcome.PASSED, 0, duration_seconds=.25)))
                function = run_baseline_with_callbacks if arm == "baseline" else run_issue_with_callbacks
                kwargs = {"execute_target" if arm == "baseline" else "execute_pair": execute}
                result = function(issue,
                    (fixtures.ROOT / f"prompts/{prefix}_generation_issue_only_{profile}.txt").read_text(),
                    (fixtures.ROOT / f"prompts/{prefix}_revision_issue_only_{profile}.txt").read_text(),
                    json.loads((fixtures.ROOT / f"schemas/{'pair_joint' if profile == 'v37' and arm == 'differential' else 'pair_binding_ini' if profile in {'v28', 'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"} and arm == 'differential' else 'pair_binding' if profile in {'v24', 'v25', 'v26', 'v27', 'v28', 'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"} and arm == 'differential' else 'pair_edit' if profile in {'v17', 'v18', 'v19', 'v20', 'v21', 'v22', 'v23', 'v24', 'v25', 'v26', 'v27', 'v28', 'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"} and arm == 'differential' else prefix}_candidate.schema.json").read_text()),
                    replace(fixtures.CONFIG, max_input_tokens=60_000), fixtures.LIMITS, send_request=sender, validation_profile=profile,
                    source_context={"base_commit": issue.base_commit, "files": []}, **kwargs)
                record = json.loads(json.dumps(result.to_dict(), default=lambda value: value.value)) | {
                    "repo": issue.repo, "base_commit": issue.base_commit, "image_id": approved["image_id"]}
                for event in record["attempts"]:
                    usage = event["analysis"]["usage"]
                    cost = (usage["input_tokens"] * .25 + usage["output_tokens"] * 1.2) / 1_000_000
                    request_id = ledger.reserve(ISSUE_ID, event["request_sha256"], cost)
                    ledger.settle(request_id, cost, event["analysis"]["response_id"])
                label = "baseline" if arm == "baseline" else "run"
                run_path = root / f"runs/generation/{ISSUE_ID}-{label}-{profile}-20261116T000000Z-aaaaaaaa.json"
                raw = json.dumps(record).encode()
                run_path.write_bytes(raw)
                digest = sha256(raw).hexdigest()
                run_path.with_suffix(".sha256").write_text(digest + "\n")
                frozen = freeze_accepted_target(raw, ledger, expected_issue_id=ISSUE_ID,
                    expected_base_commit=issue.base_commit, expected_image_id=approved["image_id"], frozen_sha256=digest)
                self.assertEqual(frozen.target_source, fixtures.PAIR["target_test"].replace("    value = f(0)", "    trigger = 0\n    value = f(trigger)") if profile in {"v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} and arm == "differential" else fixtures.PAIR["target_test"])
                for missing_index in ((2,3) if repair_first_review else (2,)):
                    uncharged_review = Mock()
                    uncharged_review.has_settled_response.side_effect = lambda _issue, _hash, response_id, _cost: not response_id.endswith(f"_{missing_index}")
                    with self.assertRaisesRegex(ValueError, "settled request"):
                        freeze_accepted_target(raw, uncharged_review, expected_issue_id=ISSUE_ID,
                            expected_base_commit=issue.base_commit, expected_image_id=approved["image_id"], frozen_sha256=digest)
                row = asdict(frozen.result) | {"source_run_sha256": digest, "fixed_verification_status": "not_run"}
                result_path = root / f"runs/results/{arm}.jsonl"
                result_path.write_text(json.dumps(row, default=lambda value: value.value) + "\n")
                manifest["issues"][0][arm] = {"run_artifact": f"runs/generation/{run_path.name}",
                    "result_artifact": f"runs/results/{arm}.jsonl", "source_run_sha256": digest,
                    "result_sha256": sha256(result_path.read_bytes()).hexdigest()}
            manifest["validation_profile"] = profile
            encoded = bundle_bytes(bundle)
            manifest["input_bundle_sha256"] = sha256(encoded).hexdigest()
            (root / "config/studies/mock_study.inputs.json").write_bytes(encoded)
            path.write_text(json.dumps(manifest))
            collected = collect_study(root, path)
            for arm in ("baseline", "differential"):
                self.assertEqual(collected["summary"][arm]["generation_calls"], 1)
                self.assertEqual(collected["summary"][arm]["alignment_review_calls"], 2 if repair_first_review else 1)
                self.assertGreaterEqual(collected["summary"][arm]["model_latency_seconds"], 0)
                self.assertAlmostEqual(collected["summary"][arm]["generation_estimated_cost_usd"] +
                    collected["summary"][arm]["alignment_review_estimated_cost_usd"],
                    collected["summary"][arm]["estimated_cost_usd"])
                self.assertEqual(collected["attempt_analysis"][arm]["attempt_categories"]["alignment_review_aligned"], 1)
            report = render_study_report(collected)
            self.assertIn("Model calls (generation + review)", report)
            self.assertIn("not independent quality review", report)
            from differential_feedback.review_calibration import build_study_calibration
            calibration_study, calibration = build_study_calibration(root, path)
            self.assertEqual(calibration_study, "mock_study")
            self.assertEqual(calibration["index"]["review_calls"], 4 if repair_first_review else 2)
            self.assertEqual(calibration["index"]["generation_calls_without_review"],0)
            packets, worksheet = build_study_review_materials(root, manifest, collected["manifest_sha256"])
            self.assertIn("Issue-level control viability", worksheet)
            self.assertTrue(packets)
            self.assertTrue(all("Scripted fixture verdict" not in packet for packet in packets.values()))
            # Resource metadata can differ without changing a wire request;
            # collection still refuses a mismatched two-arm comparison.
            selected = manifest["issues"][0]["baseline"]
            run_path = root / selected["run_artifact"]
            result_path = root / selected["result_artifact"]
            original_run, original_result = run_path.read_bytes(), result_path.read_bytes()
            original_selection = deepcopy(selected)
            altered = json.loads(original_run)
            altered["limits"]["max_cost_usd"] = .04
            raw = json.dumps(altered).encode()
            run_path.write_bytes(raw)
            digest = sha256(raw).hexdigest()
            run_path.with_suffix(".sha256").write_text(digest + "\n")
            row = json.loads(original_result)
            row["source_run_sha256"] = digest
            result_path.write_text(json.dumps(row) + "\n")
            selected.update(source_run_sha256=digest, result_sha256=sha256(result_path.read_bytes()).hexdigest())
            path.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, "resource settings"):
                collect_study(root, path)
            run_path.write_bytes(original_run)
            run_path.with_suffix(".sha256").write_text(original_selection["source_run_sha256"] + "\n")
            result_path.write_bytes(original_result)
            manifest["issues"][0]["baseline"] = original_selection
            bundle["public_issues"][ISSUE_ID]["problem_statement"] = "Changed frozen issue report."
            encoded = bundle_bytes(bundle)
            (root / "config/studies/mock_study.inputs.json").write_bytes(encoded)
            manifest["input_bundle_sha256"] = sha256(encoded).hexdigest()
            path.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, "frozen inputs"):
                collect_study(root, path)

    def test_v7_cli_both_arms_save_review_calls_in_frozen_artifacts(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self, profile="v7")

    def test_v7_input_archive_binds_review_contract_and_implementation(self):
        from differential_feedback.study_inputs import build_v4_input_bundle

        fixtures.V5RepairTests.test_v5_input_archive_binds_prompts_implementation_and_profile(self, profile="v7")
        bundle = build_v4_input_bundle(fixtures.ROOT, {"study_id": "mock_review",
            "validation_profile": "v7", "instance_ids": ["pytest-dev__pytest-7432"]})
        self.assertIn("prompts/issue_alignment_review_v7.txt", bundle["request_files"])
        self.assertIn("schemas/issue_alignment_review.schema.json", bundle["request_files"])
        self.assertIn("src/differential_feedback/alignment_review.py", bundle["implementation_sha256"])
        self.assertIn("src/differential_feedback/reviewed_workflow.py", bundle["implementation_sha256"])
        self.assertIn("src/differential_feedback/source_ranking.py", bundle["implementation_sha256"])
        self.assertIn("src/differential_feedback/control_contrast.py", bundle["implementation_sha256"])

    def test_v7_batch_and_github_source_gate_are_prospective(self):
        import test_run_study as batch
        import test_github_source_cohort as sources

        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self, profile="v7")
        source_test = sources.GithubSourceCohortTests()
        source_test.setUp()
        try:
            source_test.test_v5_source_gate_binds_profile_and_rejects_prior_v5_run(profile="v7")
        finally:
            source_test.doCleanups()

    def test_both_arms_require_a_review_and_account_for_both_calls(self):
        for arm in ("baseline", "differential"):
            with self.subTest(arm=arm):
                run, record, calls, executed = run_case(arm)
                self.assertEqual(run.status, "accepted_on_buggy_revision")
                self.assertEqual(run.usage.calls, 2)
                self.assertEqual([event["kind"] for event in record["attempts"]], ["generation", "alignment_review"])
                result = accepted_run_to_issue_result(record)
                self.assertEqual(result.attempts, 2)
                self.assertEqual(result.input_tokens, 200)
                self.assertEqual(result.output_tokens, 400)
                self.assertEqual(result.runtime_seconds, .25 if arm == "baseline" else .5)
                self.assertEqual(executed, [1])
                self.assertEqual(final_generation_attempt(record)["number"], 1)

    def test_rejected_review_drives_revision_within_four_total_calls(self):
        for arm in ("baseline", "differential"):
            run, record, calls, executed = run_case(arm, verdicts=("misaligned", "aligned"))
            self.assertEqual(run.status, "accepted_on_buggy_revision")
            self.assertEqual(run.usage.calls, 4)
            self.assertEqual(executed, [1, 3])
            self.assertIn("issue_alignment_review", calls[2]["input"])
            self.assertIn("repair_guidance", calls[2]["input"])
            accepted_run_to_issue_result(record)

    def test_unclear_or_repeated_misalignment_never_accepts(self):
        for verdict in ("unclear", "misaligned"):
            run, record, calls, _ = run_case(verdicts=(verdict,))
            self.assertEqual(run.status, "revision_limit_reached")
            self.assertEqual(len(calls), 4)
            self.assertFalse(rejected_run_to_issue_result(record).generation_accepted)

    def test_review_revision_preserves_bounded_execution_feedback_in_both_arms(self):
        for arm in ("baseline", "differential"):
            run, record, calls, _ = run_case(arm, verdicts=("misaligned", "aligned"))
            feedback = json.loads(calls[2]["input"])["untrusted_revision_context"]["feedback"]
            self.assertEqual(feedback["kind"], "issue_alignment_review")
            self.assertEqual(feedback["review"]["verdict"], "misaligned")
            self.assertEqual(feedback["target"]["outcome"], "failed")
            self.assertIn("boundary mismatch", feedback["target"]["stderr_tail"])
            if arm == "differential":
                self.assertEqual(feedback["control"]["outcome"], "passed")
                self.assertEqual(feedback["control"]["exit_code"], 0)
            else:
                self.assertNotIn("control", feedback)
            accepted_run_to_issue_result(record)
            changed = deepcopy(record)
            supplied = json.loads(changed["attempts"][2]["request"]["input"])
            supplied["untrusted_revision_context"]["feedback"].pop("target")
            changed["attempts"][2]["request"]["input"] = json.dumps(supplied)
            with self.assertRaises(ValueError):
                accepted_run_to_issue_result(changed)
        from differential_feedback.reviewed_workflow import _review_context
        huge = TestExecution("target", Outcome.FAILED, 1, stdout="x" * 10_000,
            stderr="y" * 10_000, runner_output_tail="z" * 10_000)
        context = _review_context(fixtures.PAIR, {"verdict": "unclear"}, huge, control=None)
        for key in ("stdout_tail", "stderr_tail", "runner_output_tail"):
            self.assertEqual(len(context["feedback"]["target"][key]), 2000)

    def test_no_generation_without_two_available_call_slots(self):
        run, record, calls, _ = run_case(limits=BudgetLimits(1, 60_000, 16_000, .05))
        self.assertEqual(run.status, "alignment_review_budget_exhausted")
        self.assertEqual(len(calls), 0)
        rejected_run_to_issue_result(record)
        record["status"] = "accepted_on_buggy_revision"
        with self.assertRaises(ValueError):
            accepted_run_to_issue_result(record)

    def test_auditor_enforces_review_slot_even_for_unexecuted_generation(self):
        bad = dict(fixtures.PAIR, target_test="def test_boundary():\n    assert False\n")
        _, record, _, _ = run_case(candidates=[bad])
        # A forged one-call trace otherwise has internally consistent requests,
        # usage, static rejection and an apparently justified final stop.
        record["attempts"] = record["attempts"][:1]
        record["limits"]["max_calls"] = 1
        usage = record["attempts"][0]["analysis"]["usage"]
        record["usage"] = {"calls": 1, **usage, "cost_usd":
            (usage["input_tokens"] * .25 + usage["output_tokens"] * 1.2) / 1_000_000}
        with self.assertRaisesRegex(ValueError, "review call slot"):
            rejected_run_to_issue_result(record)

    def test_skips_stop_both_arms_without_spending_revision_or_review_calls(self):
        for arm in ("baseline", "differential"):
            def skipped(_, number):
                target = TestExecution("target", Outcome.SKIPPED, 0)
                return (target if arm == "baseline" else PairObservation(fixtures.ISSUE.instance_id,
                    number, target, TestExecution("control", Outcome.PASSED, 0)))
            run, record, calls, _ = run_case(arm, execute_override=skipped)
            self.assertEqual(run.status, "infrastructure_stop")
            self.assertEqual(len(calls), 1)
            self.assertFalse(rejected_run_to_issue_result(record).executable)

    def test_boolean_iteration_is_not_valid_executor_evidence(self):
        def boolean_iteration(_, number):
            return PairObservation(fixtures.ISSUE.instance_id, True,
                TestExecution("target", Outcome.FAILED, 1, stderr="boundary mismatch"),
                TestExecution("control", Outcome.PASSED, 0))
        with self.assertRaisesRegex(ValueError, "iteration"):
            run_case(execute_override=boolean_iteration)

    def test_source_context_allowlist_rejects_injected_fields_before_send_and_during_audit(self):
        context = {"base_commit": fixtures.ISSUE.base_commit, "files": []}
        for extra in ({"fixed_outcome": "passed"}, {"gold_patch": "injected"}):
            with self.assertRaisesRegex(ValueError, "source context"):
                run_case(source_context=context | extra)
        _, record, _, _ = run_case(source_context=context)
        accepted_run_to_issue_result(record)
        record["buggy_source_context"]["official_fix"] = "injected"
        with self.assertRaisesRegex(ValueError, "source context"):
            accepted_run_to_issue_result(record)

    def test_auditor_rejects_empty_and_oversized_unused_revision_prompt(self):
        _, record, _, _ = run_case()
        for value in ("", " " * 3, "x" * 20_001):
            changed = deepcopy(record)
            changed["revision_instructions"] = value
            with self.assertRaisesRegex(ValueError, "prompt snapshots"):
                accepted_run_to_issue_result(changed)

    def test_fabricated_quote_is_invalid_even_with_aligned_verdict(self):
        run, record, calls, _ = run_case(bad_quote=True)
        self.assertEqual(run.status, "alignment_review_invalid")
        self.assertEqual(len(calls), 2)
        self.assertIn("failure_quote_not_bound_to_evidence", record["attempts"][-1]["analysis"]["validation"]["findings"])
        rejected_run_to_issue_result(record)

    def test_malformed_review_and_refusal_stop_without_retry(self):
        def malformed(payload):
            response = review_response(payload)
            response["output"][0]["content"][0]["text"] = "not JSON"
            return response
        def refusal(payload):
            response = review_response(payload)
            response["output"][0]["content"] = [{"type": "refusal", "refusal": "declined"}]
            return response
        for override in (malformed, refusal):
            run, record, calls, _ = run_case(reviewer_override=override)
            self.assertEqual(run.status, "alignment_review_invalid")
            self.assertEqual(len(calls), 2)
            rejected_run_to_issue_result(record)

    def test_review_request_has_target_only_evidence_and_no_fixed_information(self):
        _, _, calls, _ = run_case()
        request = calls[1]
        supplied = json.loads(request["input"])
        self.assertEqual(set(supplied), {"public_issue", "untrusted_revision_context"})
        evidence = supplied["untrusted_revision_context"]["alignment_evidence"]
        self.assertEqual(set(evidence), {"target_source", "target_sha256", "buggy_execution"})
        self.assertNotIn("control_test", request["input"])
        self.assertNotIn("fixed_outcome", request["input"])
        self.assertNotIn("configuration", request["input"])
        self.assertFalse(request["tools"])
        self.assertFalse(request["store"])

    def test_auditor_rejects_omitted_review_tokens_and_changed_evidence(self):
        _, record, _, _ = run_case()
        mutations = [
            lambda row: row["usage"].update(calls=1, input_tokens=100, output_tokens=200, cost_usd=.000265),
            lambda row: row["attempts"][-1].update(evidence_sha256="0" * 64),
            lambda row: row["attempts"][-1]["analysis"]["candidate"].update(control_test="changed"),
            lambda row: row["attempts"][-1]["request"].update(input="changed"),
            lambda row: row["attempts"][0]["observation"]["target"].update(stderr="different failure"),
            lambda row: row["attempts"][-1].update(source_attempt=2),
            lambda row: row["attempts"][-1].update(source_attempt=True),
        ]
        for mutate in mutations:
            tampered = deepcopy(record)
            mutate(tampered)
            with self.assertRaises(ValueError):
                accepted_run_to_issue_result(tampered)

    def test_request_replay_uses_json_meaning_without_losing_hash_binding(self):
        _, record, _, _ = run_case()
        reordered = json.loads(json.dumps(record, sort_keys=True))
        self.assertEqual(accepted_run_to_issue_result(record), accepted_run_to_issue_result(reordered))
        reordered["attempts"][-1]["request_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "reconstructed input"):
            accepted_run_to_issue_result(reordered)
        for key, value in (("store", 0), ("max_output_tokens", 4000.0)):
            changed = deepcopy(record)
            changed["attempts"][0]["request"][key] = value
            with self.assertRaisesRegex(ValueError, "reconstructed input"):
                accepted_run_to_issue_result(changed)

    def test_auditor_rejects_truncated_and_extra_calls_after_acceptance(self):
        _, record, _, _ = run_case()
        truncated = deepcopy(record)
        truncated["attempts"].pop()
        with self.assertRaisesRegex(ValueError, "required review"):
            accepted_run_to_issue_result(truncated)
        extra = deepcopy(record)
        extra["attempts"].append(deepcopy(extra["attempts"][-1]))
        extra["attempts"][-1]["number"] = 3
        with self.assertRaisesRegex(ValueError, "termination"):
            accepted_run_to_issue_result(extra)

    def test_static_rejections_reserve_the_final_review_slot(self):
        bad = dict(fixtures.PAIR, target_test="def test_boundary():\n    assert False\n")
        run, record, calls, executed = run_case(candidates=[bad])
        self.assertEqual(run.status, "alignment_review_budget_exhausted")
        self.assertEqual(len(calls), 3)
        self.assertFalse(executed)
        rejected_run_to_issue_result(record)

    def test_actual_generation_can_exhaust_token_budget_before_required_review(self):
        from differential_feedback.openai_generation import prepare_request
        schema = json.loads((fixtures.ROOT / "schemas/pair_candidate.schema.json").read_text())
        _, preview = prepare_request(fixtures.ISSUE, "Generate.", schema, fixtures.CONFIG)
        limits = BudgetLimits(4, preview["conservative_input_token_estimate"], 16_000, .05)
        run, record, calls, _ = run_case(limits=limits)
        self.assertEqual(run.status, "alignment_review_budget_exhausted")
        self.assertEqual(len(calls), 1)
        self.assertEqual(record["attempts"][0]["state"], "mechanical_candidate")
        rejected_run_to_issue_result(record)

    def test_unknown_usage_remains_outside_auditable_results(self):
        def unknown(payload):
            response = review_response(payload)
            response.pop("usage")
            return response
        run, record, calls, _ = run_case(reviewer_override=unknown)
        self.assertEqual(run.status, "usage_unknown_stop")
        self.assertEqual(len(calls), 2)
        with self.assertRaises(ValueError):
            rejected_run_to_issue_result(record)

    def test_provider_overrun_does_not_accept_even_when_total_budget_would_fit(self):
        def overrun(payload):
            response = review_response(payload)
            response["usage"]["output_tokens"] = 4001
            return response
        run, record, calls, _ = run_case(reviewer_override=overrun)
        self.assertEqual(run.status, "budget_exceeded_after_response")
        self.assertEqual(len(calls), 2)
        rejected_run_to_issue_result(record)

    def test_latency_is_recorded_for_every_call_and_invalid_values_are_rejected(self):
        _, record, _, _ = run_case()
        self.assertTrue(all(event["model_latency_seconds"] >= 0 for event in record["attempts"]))
        record["attempts"][-1]["model_latency_seconds"] = float("nan")
        with self.assertRaisesRegex(ValueError, "latency"):
            accepted_run_to_issue_result(record)

    def test_transport_failure_is_not_retried_and_infrastructure_gets_no_review(self):
        called = []
        def failing_review(payload):
            called.append(payload)
            raise RuntimeError("mock uncertain transport")
        with self.assertRaisesRegex(RuntimeError, "uncertain transport"):
            run_case(reviewer_override=failing_review)
        self.assertEqual(len(called), 1)
        def infrastructure(_, number):
            return PairObservation(fixtures.ISSUE.instance_id, number,
                TestExecution("target", Outcome.TIMEOUT, -1), TestExecution("control", Outcome.PASSED, 0))
        run, record, calls, _ = run_case(execute_override=infrastructure)
        self.assertEqual(run.status, "infrastructure_stop")
        self.assertEqual(len(calls), 1)
        rejected_run_to_issue_result(record)

    def test_review_quotes_must_be_present_in_the_correct_source(self):
        execution = TestExecution("target", Outcome.FAILED, 1, stderr="failure excerpt")
        evidence = build_alignment_evidence(fixtures.ISSUE, fixtures.PAIR["target_test"], execution)
        review = {"verdict": "aligned", "issue_quote": "failure excerpt", "test_quote": "",
                  "failure_quote": "", "reasoning": "There is enough reasoning text.",
                  "repair_guidance": "Keep the same issue-specific operation."}
        findings = validate_alignment_verdict(review, evidence)
        self.assertIn("issue_quote_not_bound_to_evidence", findings)
        self.assertIn("test_quote_required_for_alignment", findings)
        self.assertIn("failure_quote_required_for_alignment", findings)

    def test_review_payload_allowlist_rejects_control_or_fixed_evidence_injection(self):
        evidence = build_alignment_evidence(fixtures.ISSUE, fixtures.PAIR["target_test"],
            TestExecution("target", Outcome.FAILED, 1, stderr="boundary mismatch"))
        for key in ("control_test", "fixed_outcome", "gold_patch"):
            with self.assertRaises(ValueError):
                prepare_alignment_request(fixtures.ISSUE, evidence | {key: "injected"}, fixtures.CONFIG)
        injected = deepcopy(evidence)
        injected["buggy_execution"]["fixed_outcome"] = "passed"
        with self.assertRaises(ValueError):
            prepare_alignment_request(fixtures.ISSUE, injected, fixtures.CONFIG)


if __name__ == "__main__":
    unittest.main()
