"""Append-only local API spend journal; uncertain charges block future sends.

This is a local guard, not a provider billing cap. Keep a small hard limit in
the OpenAI project as an independent backstop before any paid request.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import uuid
from typing import Any, Callable

from .openai_generation import APIRequestError, OneShotConfig, post_once
from .api_journal import archive_call, prepare_archive


MAX_LEDGER_BYTES = 1_000_000


@dataclass(frozen=True)
class LedgerState:
    calls: int
    # Local budget consumed; includes conservative manual allowances, not only
    # confirmed provider charges.
    cost_usd: float
    pending_id: str | None


class SpendLedger:
    def __init__(self, path: Path, *, max_calls: int = 600, max_cost_usd: float = 2.0):
        if type(max_calls) is not int or not 1 <= max_calls <= 2000:
            raise ValueError("invalid project call cap")
        if not math.isfinite(max_cost_usd) or not 0 < max_cost_usd <= 10:
            raise ValueError("invalid project cost cap")
        self.path = path
        self.max_calls = max_calls
        self.max_cost_usd = max_cost_usd

    def _lock(self) -> int:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock_path = self.path.with_name(self.path.name + ".lock")
        try:
            handle = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            raise RuntimeError("spend ledger is locked; do not retry until the prior run is reconciled") from None
        os.write(handle, f"pid={os.getpid()}\n".encode("ascii"))
        return handle

    def _unlock(self, handle: int) -> None:
        os.close(handle)
        self.path.with_name(self.path.name + ".lock").unlink()

    def _events(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        if self.path.stat().st_size > MAX_LEDGER_BYTES:
            raise RuntimeError("spend ledger is too large; stop and inspect it")
        raw = self.path.read_text(encoding="utf-8")
        if raw and not raw.endswith("\n"):
            raise RuntimeError("spend ledger has an incomplete final record")
        try:
            events = [json.loads(line) for line in raw.splitlines()]
        except (ValueError, TypeError):
            raise RuntimeError("spend ledger is malformed") from None
        if any(not isinstance(event, dict) for event in events):
            raise RuntimeError("spend ledger is malformed")
        return events

    def _state(self, events: list[dict[str, Any]]) -> LedgerState:
        reservations: dict[str, dict[str, Any]] = {}
        settled: set[str] = set()
        cost = 0.0
        for event in events:
            kind, request_id = event.get("kind"), event.get("request_id")
            if not isinstance(request_id, str) or not request_id:
                raise RuntimeError("spend ledger has an invalid request ID")
            if kind == "reserve":
                if request_id in reservations:
                    raise RuntimeError("spend ledger has a duplicate reservation")
                estimate = event.get("estimated_cost_usd")
                if type(estimate) not in (float, int) or not math.isfinite(estimate) or estimate < 0:
                    raise RuntimeError("spend ledger has an invalid reservation")
                reservations[request_id] = event
            elif kind in ("settle", "manual_reconcile"):
                amount = event.get("actual_cost_usd" if kind == "settle" else "budget_debit_usd")
                if request_id not in reservations or request_id in settled \
                        or type(amount) not in (float, int) or not math.isfinite(amount) or amount < 0:
                    raise RuntimeError("spend ledger has an invalid settlement")
                if kind == "manual_reconcile" and (
                    not isinstance(event.get("evidence"), str)
                    or not 1 <= len(event["evidence"]) <= 500
                    or event.get("provider_charge_status") != "unknown"
                ):
                    raise RuntimeError("spend ledger has an invalid manual reconciliation")
                settled.add(request_id)
                cost += amount
            else:
                raise RuntimeError("spend ledger has an unknown event")
        pending = set(reservations) - settled
        if len(pending) > 1:
            raise RuntimeError("spend ledger has multiple uncertain requests")
        return LedgerState(len(reservations), cost, next(iter(pending), None))

    def _append(self, event: dict[str, Any]) -> None:
        encoded = (json.dumps(event, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
        if len(encoded) > 4096:
            raise ValueError("ledger event is too large")
        with self.path.open("ab") as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())

    def state(self) -> LedgerState:
        handle = self._lock()
        try:
            return self._state(self._events())
        finally:
            self._unlock(handle)

    def has_settled_response(self, issue_id: str, request_sha256: str,
                             response_id: str, expected_cost_usd: float) -> bool:
        """Verify a saved artifact matches a paid request in this local journal."""
        if not issue_id or not isinstance(request_sha256, str) \
                or not re.fullmatch(r"[0-9a-f]{64}", request_sha256) \
                or not isinstance(response_id, str) or not response_id \
                or type(expected_cost_usd) not in (float, int) \
                or not math.isfinite(expected_cost_usd) or expected_cost_usd < 0:
            return False
        handle = self._lock()
        try:
            events = self._events()
            self._state(events)
            reservations = {
                event["request_id"]: event for event in events if event.get("kind") == "reserve"
            }
            return any(
                event.get("kind") == "settle" and event.get("response_id") == response_id
                and abs(event.get("actual_cost_usd", -1) - expected_cost_usd) < 1e-9
                and reservations[event["request_id"]].get("issue_id") == issue_id
                and reservations[event["request_id"]].get("request_sha256") == request_sha256
                for event in events
            )
        finally:
            self._unlock(handle)

    def reserve(self, issue_id: str, request_sha256: str, estimated_cost_usd: float) -> str:
        if not issue_id or len(issue_id) > 200 or len(request_sha256) != 64 \
                or type(estimated_cost_usd) not in (float, int) \
                or not math.isfinite(estimated_cost_usd) or estimated_cost_usd < 0:
            raise ValueError("invalid spend reservation")
        handle = self._lock()
        try:
            state = self._state(self._events())
            if state.pending_id is not None:
                raise RuntimeError("previous API request may have been billed; reconcile it before another call")
            if state.calls + 1 > self.max_calls or state.cost_usd + estimated_cost_usd > self.max_cost_usd:
                raise RuntimeError("project spend ledger limit reached")
            request_id = uuid.uuid4().hex
            self._append({
                "kind": "reserve", "request_id": request_id,
                "issue_id": issue_id, "request_sha256": request_sha256,
                "estimated_cost_usd": estimated_cost_usd,
                "at_utc": datetime.now(timezone.utc).isoformat(),
            })
            return request_id
        finally:
            self._unlock(handle)

    def settle(self, request_id: str, actual_cost_usd: float, response_id: str | None) -> None:
        if type(actual_cost_usd) not in (float, int) or not math.isfinite(actual_cost_usd) \
                or actual_cost_usd < 0 or (response_id is not None and not isinstance(response_id, str)):
            raise ValueError("invalid settlement")
        handle = self._lock()
        try:
            state = self._state(self._events())
            if state.pending_id != request_id:
                raise RuntimeError("settlement does not match the pending request")
            self._append({
                "kind": "settle", "request_id": request_id,
                "actual_cost_usd": actual_cost_usd,
                "response_id": response_id,
                "at_utc": datetime.now(timezone.utc).isoformat(),
            })
        finally:
            self._unlock(handle)

    def reconcile_pending(self, request_id: str, *, budget_debit_usd: float,
                          evidence: str) -> None:
        """Close one uncertain request without asserting its actual charge.

        The full allowance remains spent in the local budget. This operation
        must follow independent account-usage review; it never contacts the API.
        """
        if not isinstance(request_id, str) or not request_id \
                or type(budget_debit_usd) not in (float, int) \
                or not math.isfinite(budget_debit_usd) or not 0 < budget_debit_usd <= 0.10 \
                or not isinstance(evidence, str) or not 1 <= len(evidence) <= 500:
            raise ValueError("invalid manual reconciliation")
        handle = self._lock()
        try:
            state = self._state(self._events())
            if state.pending_id != request_id:
                raise RuntimeError("manual reconciliation does not match the pending request")
            if state.cost_usd + budget_debit_usd > self.max_cost_usd:
                raise RuntimeError("manual reconciliation would exceed the local budget")
            self._append({
                "kind": "manual_reconcile", "request_id": request_id,
                "budget_debit_usd": budget_debit_usd,
                "provider_charge_status": "unknown", "evidence": evidence,
                "at_utc": datetime.now(timezone.utc).isoformat(),
            })
        finally:
            self._unlock(handle)


class DurableSender:
    """One POST per call; reserve first, settle only when usage is trustworthy."""

    def __init__(self, ledger: SpendLedger, issue_id: str, config: OneShotConfig,
                 api_key: str, *, transport: Callable[[dict[str, Any], str], dict[str, Any]] = post_once,
                 archive_requests: bool = False):
        if not api_key or not api_key.strip():
            raise ValueError("OPENAI_API_KEY is missing")
        self.ledger = ledger
        self.issue_id = issue_id
        self.config = config
        self.api_key = api_key
        self.transport = transport
        if type(archive_requests) is not bool:
            raise ValueError("archive_requests must be boolean")
        self.archive_requests = archive_requests

    def __call__(self, payload: dict[str, Any]) -> dict[str, Any]:
        encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        import hashlib
        request_hash = hashlib.sha256(encoded).hexdigest()
        estimated_input = len(encoded) + 4096
        estimate = (
            estimated_input * self.config.input_usd_per_million
            + self.config.max_output_tokens * self.config.output_usd_per_million
        ) / 1_000_000
        directory = prepare_archive(self.ledger.path.parent) if self.archive_requests else None
        request_id = self.ledger.reserve(self.issue_id, request_hash, estimate)
        binding = {"version": 1, "request_id": request_id,
                   "issue_id": self.issue_id, "request_sha256": request_hash}
        if directory is not None:
            archive_call(directory, request_id, 'request', {**binding, "payload": payload}, self.api_key)
        try:
            response = self.transport(payload, self.api_key)
            if directory is not None:
                archive_call(directory, request_id, 'response', {**binding, "response": response}, self.api_key)
            if not isinstance(response, dict):
                raise RuntimeError("API response is not an object; ledger remains pending")
            usage = response.get("usage")
            if response.get("model") != self.config.model or response.get("service_tier") not in (None, "default") \
                    or not isinstance(usage, dict) or type(usage.get("input_tokens")) is not int \
                    or type(usage.get("output_tokens")) is not int \
                    or usage["input_tokens"] < 0 or usage["output_tokens"] < 0:
                raise RuntimeError("API response has uncertain pricing or usage; ledger remains pending")
            actual = (
                usage["input_tokens"] * self.config.input_usd_per_million
                + usage["output_tokens"] * self.config.output_usd_per_million
            ) / 1_000_000
            self.ledger.settle(request_id, actual, response.get("id"))
            return response
        except Exception as exc:
            if directory is not None:
                failure = {**binding, "error_type": type(exc).__name__, "automatic_retry": False}
                if isinstance(exc, APIRequestError):
                    failure.update(http_status=exc.status, provider_code=exc.code,
                                   provider_detail=exc.detail, provider_param=exc.param)
                archive_call(directory, request_id, 'failure', failure, self.api_key)
            raise
