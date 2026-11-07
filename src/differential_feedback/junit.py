from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import xml.etree.ElementTree as ET

from .models import Outcome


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
    root = ET.fromstring(raw)
    suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    if not suites:
        raise ValueError("No testsuite elements found")
    summary = JUnitSummary(
        tests=sum(int(suite.attrib.get("tests", 0)) for suite in suites),
        failures=sum(int(suite.attrib.get("failures", 0)) for suite in suites),
        errors=sum(int(suite.attrib.get("errors", 0)) for suite in suites),
        skipped=sum(int(suite.attrib.get("skipped", 0)) for suite in suites),
    )
    if any(value < 0 for value in (summary.tests, summary.failures, summary.errors, summary.skipped)):
        raise ValueError("JUnit report has negative counters")
    # A pair member is exactly one test. Partial passes and extra tests make
    # the differential observation ambiguous.
    if summary.tests != 1 or summary.failures + summary.errors + summary.skipped > 1:
        raise ValueError("Expected exactly one test with consistent counters")
    cases = [case for suite in suites for case in suite.findall("testcase")]
    if len(cases) != 1:
        raise ValueError("Expected exactly one testcase element")
    case = cases[0]
    observed = (
        len(case.findall("failure")),
        len(case.findall("error")),
        len(case.findall("skipped")),
    )
    if observed != (summary.failures, summary.errors, summary.skipped):
        raise ValueError("JUnit suite counters do not match testcase elements")
    return summary

