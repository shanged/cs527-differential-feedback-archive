from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import xml.etree.ElementTree as ET

from .models import Outcome


class _NoDtdTreeBuilder(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        # Reject after XML encoding detection, before any internal entity use.
        raise ValueError("JUnit report must not contain a DTD or entity declaration")


def _counter(value: str) -> int:
    # Bound integer conversion even on Python versions without an int digit cap.
    if len(value) > 32:
        raise ValueError("JUnit counter exceeds the supported length")
    return int(value)


def _counters(suite: ET.Element) -> tuple[int, int, int, int]:
    values = tuple(_counter(suite.attrib.get(key, "0"))
                   for key in ("tests", "failures", "errors", "skipped"))
    if any(value < 0 for value in values):
        raise ValueError("JUnit report has negative counters")
    return values


@dataclass(frozen=True)
class JUnitSummary:
    tests: int
    failures: int
    errors: int
    skipped: int

    @property
    def outcome(self) -> Outcome:
        if self.errors:
            return Outcome.ERROR
        if self.failures:
            return Outcome.FAILED
        if self.tests > 0 and self.skipped == self.tests:
            return Outcome.SKIPPED
        if self.tests > 0:
            return Outcome.PASSED
        return Outcome.ERROR


def parse_junit_xml(path: Path) -> JUnitSummary:
    """Parse pytest-compatible JUnit XML without third-party dependencies."""
    with path.open("rb") as handle:
        raw = handle.read(2_000_001)
    return parse_junit_bytes(raw)


def parse_junit_bytes(raw: bytes) -> JUnitSummary:
    """Parse a bounded in-memory JUnit report returned by a container."""
    if not isinstance(raw, bytes):
        raise ValueError("JUnit report must be bytes")
    if len(raw) > 2_000_000:
        raise ValueError("JUnit report exceeds the 2 MB safety limit")
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("JUnit report must not contain a DTD or entity declaration")
    try:
        root = ET.fromstring(raw, parser=ET.XMLParser(target=_NoDtdTreeBuilder()))
    except LookupError as exc:
        raise ValueError("JUnit report has an unsupported encoding") from exc
    if root.tag not in {"testsuite", "testsuites"}:
        raise ValueError("Expected a testsuite or testsuites root")
    suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    if not suites:
        raise ValueError("No testsuite elements found")
    if list(root.iter("testsuite")) != suites or len(list(root.iter("testsuites"))) != (root.tag == "testsuites"):
        raise ValueError("Nested JUnit suites are unsupported")
    counts = [_counters(suite) for suite in suites]
    for suite, (tests, failures, errors, skipped) in zip(suites, counts):
        cases = suite.findall("testcase")
        observed = tuple(sum(len(case.findall(tag)) for case in cases)
                         for tag in ("failure", "error", "skipped"))
        if tests != len(cases) or observed != (failures, errors, skipped):
            raise ValueError("JUnit suite counters do not match testcase elements")
    totals = tuple(sum(column) for column in zip(*counts))
    if root.tag == "testsuites":
        for key, total in zip(("tests", "failures", "errors", "skipped"), totals):
            if key in root.attrib and _counter(root.attrib[key]) != total:
                raise ValueError("JUnit root counters do not match suites")
    summary = JUnitSummary(*totals)
    # A pair member is exactly one test. Partial passes and extra tests make
    # the differential observation ambiguous.
    if summary.tests != 1 or summary.failures + summary.errors + summary.skipped > 1:
        raise ValueError("Expected exactly one test with consistent counters")
    cases = [case for suite in suites for case in suite.findall("testcase")]
    if len(cases) != 1:
        raise ValueError("Expected exactly one testcase element")
    if list(root.iter("testcase")) != cases:
        raise ValueError("Unexpected nested testcase elements")
    case = cases[0]
    observed = (
        len(case.findall("failure")),
        len(case.findall("error")),
        len(case.findall("skipped")),
    )
    if observed != (summary.failures, summary.errors, summary.skipped):
        raise ValueError("JUnit suite counters do not match testcase elements")
    if any(len(list(root.iter(tag))) != count
           for tag, count in zip(("failure", "error", "skipped"), observed)):
        raise ValueError("Unexpected nested result elements")
    return summary

