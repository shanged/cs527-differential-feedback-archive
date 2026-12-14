"""Calibration fixtures are scripted judgments, never research quality results."""

from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from differential_feedback.review_calibration import (build_calibration_materials,
    build_study_calibration, summarize_calibration, write_calibration_outputs, _json_bytes)
from test_v7_review import run_case, review_response


ROOT = Path(__file__).resolve().parents[1]


def selected(arm="differential", **kwargs):
    _, record, _, _ = run_case(arm, **kwargs)
    return sha256(_json_bytes(record)).hexdigest(), record


def filled(materials, reviewer="Fixture reviewer", verdict="aligned"):
    worksheet = deepcopy(materials["worksheet"])
    worksheet.update(reviewer=reviewer, review_kind_declared="human")
    for row in worksheet["judgments"]:
        row.update(verdict=verdict, rationale="Scripted assessment for calibration accounting tests only.")
    return worksheet


class ReviewCalibrationTests(unittest.TestCase):
    def test_all_calls_include_intermediate_and_rejected_run_reviews(self):
        runs = [selected("baseline"), selected(verdicts=("misaligned", "unclear"))]
        materials = build_calibration_materials(runs, "a" * 64)
        self.assertEqual(materials["index"]["selected_runs"], 2)
        self.assertEqual(materials["index"]["generation_calls"], 3)
        self.assertEqual(materials["index"]["review_calls"], 3)
        self.assertEqual({row["machine_decision"] for row in materials["index"]["entries"]},
                         {"aligned", "misaligned", "unclear"})
        self.assertEqual(materials, build_calibration_materials(list(reversed(runs)), "a" * 64))
        self.assertEqual(len({row["packet_id"] for row in materials["index"]["entries"]}), 3)

    def test_packets_and_blank_worksheet_omit_arm_machine_answers_and_fixed_results(self):
        materials = build_calibration_materials([selected()], "b" * 64)
        serialized = json.dumps(materials["worksheet"])
        packet = next(iter(materials["packets"].values())).decode()
        for hidden in ("Scripted fixture verdict", "control_test", "configuration",
                       "fixed_outcome", "intended_delta", "machine_decision", "differential"):
            self.assertNotIn(hidden, packet)
            self.assertNotIn(hidden, serialized)
        self.assertIn("boundary mismatch", packet)
        self.assertIn("assert value == 1", packet)
        self.assertIn("Boundary input is mishandled", packet)
        self.assertTrue(all(row["verdict"] == "" for row in materials["worksheet"]["judgments"]))

    def test_report_distinguishes_alignment_disagreement_unclear_and_withheld(self):
        materials = build_calibration_materials([
            selected("baseline"), selected(verdicts=("misaligned", "aligned"))], "a" * 64)
        worksheet = filled(materials)
        for row, source in zip(worksheet["judgments"], materials["index"]["entries"]):
            row["verdict"] = ("misaligned" if source["configuration"] == "baseline" else
                              "aligned" if source["machine_decision"] == "misaligned" else "unclear")
        report = summarize_calibration(materials, [_json_bytes(worksheet)])
        overall = report["reviewers"][0]["overall"]
        self.assertEqual(overall["machine_aligned_reference_misaligned"], 1)
        self.assertEqual(overall["review_withheld_reference_aligned"], 1)
        self.assertEqual(overall["reference_unclear"], 1)
        self.assertEqual(overall["machine_aligned_with_conclusive_reference"], 1)
        self.assertEqual(overall["reference_aligned"], 1)
        self.assertEqual(overall["alignment_disagreement_fraction_among_conclusive_machine_aligned"], 1)
        self.assertEqual(overall["withheld_fraction_among_reference_aligned"], 1)
        self.assertEqual(overall["unique_issues"], 1)
        self.assertEqual(overall["unique_targets"], 1)
        self.assertEqual(report["reviewers"][0]["by_arm"]["differential"]["review_calls"], 2)
        self.assertIn("not ground truth", report["interpretation"])
        self.assertIn("dependent", report["interpretation"])

    def test_multiple_reviewers_preserve_rationales_and_disagreements_without_adjudication(self):
        materials = build_calibration_materials([selected(verdicts=("misaligned", "aligned"))], "a" * 64)
        left = _json_bytes(filled(materials, "Reviewer A", "aligned"))
        right = _json_bytes(filled(materials, "Reviewer B", "unclear"))
        report = summarize_calibration(materials, [right, left])
        self.assertEqual(report, summarize_calibration(materials, [left, right]))
        self.assertEqual(len(report["reviewers"]), 2)
        pair = report["pairwise_reference_agreement"][0]
        self.assertEqual(pair["exact_agreements"], 0)
        self.assertEqual(pair["both_conclusive"], 0)
        self.assertEqual(len(pair["disagreement_labels"]), 2)
        self.assertIn("Scripted assessment", report["reviewers"][0]["judgments"][0]["rationale"])
        self.assertEqual(report["reviewers"][0]["worksheet_sha256"], sha256(left).hexdigest())
        with self.assertRaisesRegex(ValueError, "duplicate calibration reviewer"):
            summarize_calibration(materials, [left, left])

    def test_invalid_and_budget_stopped_reviews_remain_separate(self):
        invalid = build_calibration_materials([selected(bad_quote=True)], "a" * 64)
        counts = summarize_calibration(invalid, [_json_bytes(filled(invalid))])["reviewers"][0]["overall"]
        self.assertEqual(counts["decision_table"]["alignment_review_invalid"]["aligned"], 1)
        self.assertEqual(counts["review_withheld_reference_aligned"], 1)
        def overrun(payload):
            reply = review_response(payload)
            reply["usage"]["output_tokens"] = 4001
            return reply
        materials = build_calibration_materials([selected(reviewer_override=overrun)], "a" * 64)
        counts = summarize_calibration(materials, [_json_bytes(filled(materials))])["reviewers"][0]["overall"]
        self.assertEqual(counts["budget_stopped_reference_aligned"], 1)
        self.assertEqual(counts["review_withheld_reference_aligned"], 0)

    def test_zero_reviews_has_defined_empty_counts_and_no_fabricated_rates(self):
        from differential_feedback.budget import BudgetLimits
        materials = build_calibration_materials([selected(limits=BudgetLimits(1, 60_000, 16_000, .05))], "a" * 64)
        self.assertFalse(materials["packets"])
        self.assertEqual(materials["index"]["runs_without_review"], 1)
        counts = summarize_calibration(materials, [_json_bytes(filled(materials))])["reviewers"][0]["overall"]
        self.assertEqual(counts["review_calls"], 0)
        self.assertIsNone(counts["alignment_disagreement_fraction_among_conclusive_machine_aligned"])
        self.assertIsNone(counts["withheld_fraction_among_reference_aligned"])
        from test_v5_repair import PAIR
        bad = dict(PAIR, target_test="def test_boundary():\n    assert False\n")
        materials = build_calibration_materials([selected(candidates=[bad])], "a" * 64)
        self.assertEqual(materials["index"]["generation_calls_without_review"], 3)
        self.assertEqual(materials["index"]["review_calls"], 0)

    def test_import_rejects_incomplete_duplicate_unbound_or_invalid_judgments(self):
        materials = build_calibration_materials([selected()], "a" * 64)
        complete = filled(materials)
        mutations = (
            lambda row: row.update(manifest_sha256="b" * 64),
            lambda row: row.update(reviewer=" "),
            lambda row: row.update(review_kind_declared="anonymous"),
            lambda row: row.update(review_kind_declared=[]),
            lambda row: row.update(version=True),
            lambda row: row.update(judgments=[]),
            lambda row: row["judgments"].append(deepcopy(row["judgments"][0])),
            lambda row: row["judgments"][0].update(packet_id="b" * 64),
            lambda row: row["judgments"][0].update(packet_sha256="b" * 64),
            lambda row: row["judgments"][0].update(verdict=True),
            lambda row: row["judgments"][0].update(rationale="short"),
            lambda row: row["judgments"][0].update(label="unknown"),
        )
        for mutate in mutations:
            changed = deepcopy(complete)
            mutate(changed)
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                summarize_calibration(materials, [_json_bytes(changed)])
        with self.assertRaises(ValueError):
            summarize_calibration(materials, [b" " * 2_000_001])

    def test_duplicate_json_fields_are_rejected_instead_of_overwriting_judgments(self):
        materials = build_calibration_materials([selected()], "a" * 64)
        raw = _json_bytes(filled(materials)).replace(
            b'"verdict": "aligned"', b'"verdict": "misaligned", "verdict": "aligned"')
        with self.assertRaisesRegex(ValueError, "duplicate calibration worksheet field"):
            summarize_calibration(materials, [raw])

    def test_packet_tampering_and_modified_execution_are_rejected(self):
        pair = selected()
        materials = build_calibration_materials([pair], "a" * 64)
        worksheet = _json_bytes(filled(materials))
        key = next(iter(materials["packets"]))
        materials["packets"][key] += b"tampered"
        with self.assertRaisesRegex(ValueError, "evidence packet"):
            summarize_calibration(materials, [worksheet])
        altered = deepcopy(pair[1])
        altered["attempts"][0]["observation"]["target"]["stderr"] = "changed"
        with self.assertRaises(ValueError):
            build_calibration_materials([(pair[0], altered)], "a" * 64)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            build_calibration_materials([pair, pair], "a" * 64)

    def test_output_is_idempotent_and_collision_checks_precede_writes(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            output = Path(folder) / "calibration"
            write_calibration_outputs(output, {"private-index.json": b"index"})
            write_calibration_outputs(output, {"private-index.json": b"index"})
            with self.assertRaisesRegex(ValueError, "refusing to overwrite"):
                write_calibration_outputs(output, {"worksheet-template.json": b"new",
                                                    "private-index.json": b"different"})
            self.assertFalse((output / "worksheet-template.json").exists())
            with self.assertRaises(ValueError):
                write_calibration_outputs(output, {"../escape.json": b"bad"})
            with self.assertRaises(ValueError):
                write_calibration_outputs(output, {"packets/" + "a" * 64 + ".md": "not bytes"})

    def test_linked_output_ancestor_is_rejected(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            output = Path(folder) / "calibration"
            with patch.object(Path, "is_symlink", autospec=True,
                              side_effect=lambda path: path == Path(folder)):
                with self.assertRaisesRegex(ValueError, "ancestor"):
                    write_calibration_outputs(output, {"private-index.json": b"index"})
            self.assertFalse(output.exists())

    def test_study_builder_rechecks_manifest_and_run_bytes(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            generation = root / "runs/generation"
            generation.mkdir(parents=True)
            runs = {arm: selected(arm) for arm in ("baseline", "differential")}
            issue = {"instance_id": runs["baseline"][1]["instance_id"]}
            for arm, (digest, run) in runs.items():
                (generation / f"{arm}.json").write_bytes(_json_bytes(run))
                issue[arm] = {"run_artifact": f"runs/generation/{arm}.json", "source_run_sha256": digest}
            manifest = {"validation_profile": "v7", "issues": [issue]}
            path = root / "manifest.json"
            path.write_bytes(_json_bytes(manifest))
            collected = {"study_id": "fixture", "manifest_sha256": sha256(path.read_bytes()).hexdigest()}
            with patch("differential_feedback.review_calibration.collect_study", return_value=collected):
                study_id, materials = build_study_calibration(root, path)
                self.assertEqual(study_id, "fixture")
                self.assertEqual(materials["index"]["review_calls"], 2)
                (generation / "baseline.json").write_bytes(b"{}")
                with self.assertRaisesRegex(ValueError, "run changed"):
                    build_study_calibration(root, path)
                path.write_bytes(b"{}")
                with self.assertRaisesRegex(ValueError, "manifest changed"):
                    build_study_calibration(root, path)

    def test_cli_prepare_and_summarize_archive_worksheets_without_live_tools(self):
        specification = importlib.util.spec_from_file_location("calibrate_study_reviews", ROOT / "scripts/calibrate_study_reviews.py")
        cli = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(cli)
        materials = build_calibration_materials([selected()], "a" * 64)
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            (root / "runs/comparison/fixture").mkdir(parents=True)
            worksheet = root / "filled.json"
            raw = _json_bytes(filled(materials))
            worksheet.write_bytes(raw)
            with patch.object(cli, "ROOT", root), patch.object(cli, "build_study_calibration", return_value=("fixture", materials)):
                for arguments in (["prepare", "manifest.json"], ["prepare", "manifest.json", "--write"],
                                  ["summarize", "manifest.json", "--worksheet", str(worksheet), "--write"]):
                    with patch.object(sys, "argv", ["calibrate_study_reviews.py", *arguments]), io.StringIO() as output, redirect_stdout(output):
                        self.assertEqual(cli.main(), 0)
                        result = json.loads(output.getvalue())
                        self.assertEqual(result["api_requests_sent"], 0)
                        self.assertEqual(result["docker_requests_sent"], 0)
            destination = root / "runs/comparison/fixture/review-calibration"
            self.assertEqual((destination / f"worksheet-{sha256(raw).hexdigest()}.json").read_bytes(), raw)
            self.assertEqual(len(list(destination.glob("report-*.json"))), 1)

    def test_cli_summarize_archives_evidence_even_without_prior_prepare_write(self):
        specification = importlib.util.spec_from_file_location("calibration_cli", ROOT / "scripts/calibrate_study_reviews.py")
        cli = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(cli)
        materials = build_calibration_materials([selected()], "a" * 64)
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            (root / "runs/comparison/fixture").mkdir(parents=True)
            worksheet = root / "filled.json"
            worksheet.write_bytes(_json_bytes(filled(materials)))
            with patch.object(cli, "ROOT", root), patch.object(cli, "build_study_calibration", return_value=("fixture", materials)), \
                 patch.object(sys, "argv", ["calibrate_study_reviews.py", "summarize", "manifest.json", "--worksheet", str(worksheet), "--write"]), \
                 io.StringIO() as output, redirect_stdout(output):
                self.assertEqual(cli.main(), 0)
            destination = root / "runs/comparison/fixture/review-calibration"
            self.assertEqual((destination / "private-index.json").read_bytes(), _json_bytes(materials["index"]))
            for name, body in materials["packets"].items():
                self.assertEqual((destination / "packets" / name).read_bytes(), body)


if __name__ == "__main__":
    unittest.main()
