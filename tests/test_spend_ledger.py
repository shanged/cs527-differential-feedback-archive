import json
from pathlib import Path
import tempfile
import unittest

from differential_feedback.openai_generation import OneShotConfig
from differential_feedback.spend_ledger import DurableSender, SpendLedger


CONFIG = OneShotConfig("gpt-5.6-luna", 20_000, 4_000, 0.02, 0.25, 1.20)


class SpendLedgerTests(unittest.TestCase):
    def test_broader_development_call_allowance_retains_history_and_dollar_guard(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            path = Path(folder) / "ledger.jsonl"
            events = []
            for number in range(60):
                request_id = f"legacy_{number}"
                events += [{"kind": "reserve", "request_id": request_id, "issue_id": "legacy",
                            "request_sha256": "a" * 64, "estimated_cost_usd": .001},
                           {"kind": "settle", "request_id": request_id, "actual_cost_usd": .001,
                            "response_id": f"response_{number}"}]
            original = "".join(json.dumps(event) + "\n" for event in events).encode()
            path.write_bytes(original)
            ledger = SpendLedger(path, max_cost_usd=1.0)
            self.assertEqual(ledger.state().calls, 60)
            with self.assertRaisesRegex(RuntimeError, "limit"):
                ledger.reserve("new", "b" * 64, .95)
            request_id = ledger.reserve("new", "b" * 64, .001)
            ledger.settle(request_id, .001, "response_new")
            self.assertEqual(ledger.state().calls, 61)
            self.assertTrue(path.read_bytes().startswith(original))
            with self.assertRaisesRegex(RuntimeError, "limit"):
                SpendLedger(path, max_calls=60).reserve("new", "c" * 64, .001)
            for number in range(61, 600):
                request_id = ledger.reserve("new", "d" * 64, .001)
                ledger.settle(request_id, .001, f"response_{number}")
            self.assertEqual(ledger.state().calls, 600)
            self.assertAlmostEqual(ledger.state().cost_usd, .600)
            self.assertEqual(SpendLedger(path).max_cost_usd, 2.0)
            with self.assertRaisesRegex(RuntimeError, "limit"):
                SpendLedger(path, max_cost_usd=1.0).reserve("new", "e" * 64, .001)
            self.assertIsNone(ledger.state().pending_id)
            self.assertTrue(path.read_bytes().startswith(original))

    def test_reserve_settle_persist_across_instances(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            path = Path(folder) / "ledger.jsonl"
            ledger = SpendLedger(path, max_calls=2, max_cost_usd=0.02)
            request_id = ledger.reserve("issue-1", "a" * 64, 0.005)
            self.assertEqual(ledger.state().pending_id, request_id)
            ledger.settle(request_id, 0.003, "resp_test")
            fresh = SpendLedger(path, max_calls=2, max_cost_usd=0.02)
            self.assertEqual(fresh.state().calls, 1)
            self.assertAlmostEqual(fresh.state().cost_usd, 0.003)
            self.assertTrue(fresh.has_settled_response("issue-1", "a" * 64, "resp_test", 0.003))
            self.assertFalse(fresh.has_settled_response("other-issue", "a" * 64, "resp_test", 0.003))
            self.assertFalse(fresh.has_settled_response("issue-1", "b" * 64, "resp_test", 0.003))
            self.assertFalse(fresh.has_settled_response("issue-1", "a" * 64, "resp_test", 0.004))
            fresh.reserve("issue-1", "b" * 64, 0.005)
            with self.assertRaisesRegex(RuntimeError, "reconcile"):
                fresh.reserve("issue-1", "c" * 64, 0.005)

    def test_transport_error_leaves_pending_and_never_retries(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            ledger = SpendLedger(Path(folder) / "ledger.jsonl")
            calls = []

            def transport(payload, key):
                calls.append(1)
                raise TimeoutError("uncertain")

            sender = DurableSender(ledger, "issue-1", CONFIG, "test-only", transport=transport)
            with self.assertRaises(TimeoutError):
                sender({"model": CONFIG.model, "input": "test"})
            self.assertEqual(calls, [1])
            self.assertIsNotNone(ledger.state().pending_id)
            with self.assertRaisesRegex(RuntimeError, "reconcile"):
                sender({"model": CONFIG.model, "input": "test"})
            self.assertEqual(calls, [1])

    def test_valid_usage_settles_and_missing_usage_blocks(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            ledger = SpendLedger(Path(folder) / "ledger.jsonl")
            sender = DurableSender(
                ledger, "issue-1", CONFIG, "test-only",
                transport=lambda payload, key: {
                    "id": "resp_test", "model": CONFIG.model,
                    "service_tier": "default", "usage": {"input_tokens": 100, "output_tokens": 200},
                },
            )
            sender({"model": CONFIG.model, "input": "test"})
            self.assertIsNone(ledger.state().pending_id)
            self.assertEqual(ledger.state().calls, 1)
            sender.transport = lambda payload, key: {"model": CONFIG.model}
            with self.assertRaisesRegex(RuntimeError, "ledger remains pending"):
                sender({"model": CONFIG.model, "input": "test"})
            self.assertIsNotNone(ledger.state().pending_id)

    def test_project_budget_and_malformed_file_fail_closed(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            path = Path(folder) / "ledger.jsonl"
            ledger = SpendLedger(path, max_calls=1, max_cost_usd=0.001)
            with self.assertRaisesRegex(RuntimeError, "limit"):
                ledger.reserve("issue-1", "a" * 64, 0.002)
            request_id = ledger.reserve("issue-1", "a" * 64, 0.0005)
            ledger.settle(request_id, 0.0004, None)
            with self.assertRaisesRegex(RuntimeError, "limit"):
                ledger.reserve("issue-1", "b" * 64, 0.0005)
            path.write_text(json.dumps({"kind": "bad"}) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "invalid request ID"):
                ledger.state()

    def test_existing_lock_fails_closed(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            path = Path(folder) / "ledger.jsonl"
            path.with_name("ledger.jsonl.lock").write_text("busy", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "locked"):
                SpendLedger(path).state()

    def test_manual_reconciliation_preserves_unknown_charge_and_budget_debit(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            path = Path(folder) / "ledger.jsonl"
            ledger = SpendLedger(path, max_cost_usd=0.06)
            request_id = ledger.reserve("issue-1", "a" * 64, 0.006)
            with self.assertRaisesRegex(RuntimeError, "does not match"):
                ledger.reconcile_pending("wrong", budget_debit_usd=0.05, evidence="reviewed")
            with self.assertRaises(ValueError):
                ledger.reconcile_pending(request_id, budget_debit_usd=0, evidence="reviewed")
            ledger.reconcile_pending(request_id, budget_debit_usd=0.05,
                                     evidence="dashboard shows no recorded usage")
            state = SpendLedger(path, max_cost_usd=0.06).state()
            self.assertIsNone(state.pending_id)
            self.assertEqual(state.calls, 1)
            self.assertAlmostEqual(state.cost_usd, 0.05)
            events = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(events[-1]["provider_charge_status"], "unknown")
            self.assertNotIn("actual_cost_usd", events[-1])
            with self.assertRaisesRegex(RuntimeError, "limit"):
                ledger.reserve("issue-1", "b" * 64, 0.011)
            with self.assertRaisesRegex(RuntimeError, "does not match"):
                ledger.reconcile_pending(request_id, budget_debit_usd=0.05, evidence="reviewed")


if __name__ == "__main__":
    unittest.main()
