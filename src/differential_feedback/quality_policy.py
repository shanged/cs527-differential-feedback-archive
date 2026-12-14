"""Versioned structural preflight for the post-pilot v2 workflow.

V1 remains the frozen prospective protocol. V2 rejects only deterministic
structural risks before running generated code; semantic issue relevance still
requires separate review.
"""

from __future__ import annotations

from .candidate import (CandidateValidation, PairCandidate, TargetCandidate,
                        ValidationFinding, validate_candidate,
                        validate_target_candidate)
from .candidate_audit import audit_candidate
from .semantic_checks import audit_oracle_semantics, input_only_oracle_delta
from .control_contrast import audit_control_contrast


def _combine(base: CandidateValidation, source: dict[str, str], *,
             reject_source_dependent_oracle: bool = False,
             reject_changed_expected_literal: bool = False) -> CandidateValidation:
    audit = audit_candidate(source)
    blocked = {"inner_pytest_no_test_function", "oracle_structure_differs",
               "unconditional_failure_oracle"}
    if reject_source_dependent_oracle:
        blocked.add("source_dependent_oracle_changed")
    if reject_changed_expected_literal:
        blocked.add("oracle_expected_literal_changed")
    extra = tuple(ValidationFinding(
        item["code"], "error", item["explanation"])
        for item in audit["findings"]
        if item["code"] in blocked
    )
    return CandidateValidation(base.valid and not extra, base.similarity_ratio,
                               base.findings + extra, base.unified_diff)


def validate_pair_v2(candidate: PairCandidate) -> CandidateValidation:
    base = validate_candidate(candidate)
    return _combine(base, {"target_test": candidate.target_test,
                           "control_test": candidate.control_test})


def validate_target_v2(candidate: TargetCandidate) -> CandidateValidation:
    base = validate_target_candidate(candidate)
    return _combine(base, {"target_test": candidate.target_test})


def validate_pair_v3(candidate: PairCandidate) -> CandidateValidation:
    """V2 checks plus rejection of a changed source-dependent oracle."""
    base = validate_candidate(candidate)
    return _combine(base, {"target_test": candidate.target_test,
                           "control_test": candidate.control_test},
                    reject_source_dependent_oracle=True)


def validate_pair_v4(candidate: PairCandidate) -> CandidateValidation:
    """V3 checks plus rejection of changed assertion-only literal expectations."""
    base = validate_candidate(candidate)
    return _combine(base, {"target_test": candidate.target_test,
                           "control_test": candidate.control_test},
                    reject_source_dependent_oracle=True,
                    reject_changed_expected_literal=True)


def _semantic_validation(base: CandidateValidation, source: dict[str, str]) -> CandidateValidation:
    if not base.valid:
        return base
    audit = audit_oracle_semantics(source)
    extra = tuple(ValidationFinding(item["code"], "error", item["explanation"])
                  for item in audit["findings"])
    return CandidateValidation(base.valid and not extra, base.similarity_ratio,
                               base.findings + extra, base.unified_diff)


def validate_pair_v6(candidate: PairCandidate) -> CandidateValidation:
    """V4 structure plus bounded expectation and diagnostic-precondition checks."""
    base = validate_pair_v4(candidate)
    if any(item.code == "oracle_structure_differs" for item in base.findings) and input_only_oracle_delta(
            candidate.target_test, candidate.control_test):
        findings = tuple(item for item in base.findings if item.code != "oracle_structure_differs")
        base = CandidateValidation(not any(item.severity == "error" for item in findings),
                                   base.similarity_ratio, findings, base.unified_diff)
    return _semantic_validation(base, {
        "target_test": candidate.target_test, "control_test": candidate.control_test})


def validate_target_v6(candidate: TargetCandidate) -> CandidateValidation:
    """Match the diagnostic-precondition rule in the single-target baseline."""
    return _semantic_validation(validate_target_v2(candidate), {"target_test": candidate.target_test})


def validate_pair_v7(candidate: PairCandidate) -> CandidateValidation:
    """V6 oracle checks plus a bounded single-trigger structural contrast."""
    base = validate_pair_v6(candidate)
    if not base.valid:
        return base
    codes = audit_control_contrast(candidate.target_test, candidate.control_test)
    extra = tuple(ValidationFinding(code, "error",
        "Preserve the same operation, imports, setup, bindings and oracle. Change one literal trigger "
        "input/binding only; propagate it through shared code. Keep the same test names. "
        "Embedded Python must preserve its structure too. This bounded check is not semantic proof.")
        for code in codes)
    return CandidateValidation(not extra, base.similarity_ratio, base.findings + extra, base.unified_diff)


def validate_pair_v8(candidate: PairCandidate) -> CandidateValidation:
    """V7 contrast with one literal list/tuple insertion or deletion allowed."""
    base = validate_pair_v6(candidate)
    if not base.valid:
        return base
    codes = audit_control_contrast(candidate.target_test, candidate.control_test, allow_literal_list_edit=True)
    extra = tuple(ValidationFinding(code, "error",
        "Preserve the same operation, imports, setup, names, control flow and oracle. "
        "Change one literal input/binding OR insert/remove one literal list/tuple element "
        "(such as an optional CLI flag), preserving all other elements. Bind once and reuse. "
        "Embedded Python must preserve structure. This is not semantic proof.") for code in codes)
    return CandidateValidation(not extra, base.similarity_ratio, base.findings + extra, base.unified_diff)


def validate_pair_v10(candidate: PairCandidate) -> CandidateValidation:
    """V8 plus a bounded two-token pytest configuration override input."""
    base = validate_pair_v6(candidate)
    if not base.valid:
        return base
    codes = audit_control_contrast(candidate.target_test, candidate.control_test,
                                   allow_literal_list_edit=True, allow_pytest_option_group=True)
    extra = tuple(ValidationFinding(code, "error",
        "Preserve operation, setup and oracle. Change one literal input, one list element, "
        "or one direct subprocess pytest -o/--override-ini KEY=VALUE group. "
        "All other structure must agree; a supported contrast does not prove control validity.") for code in codes)
    return CandidateValidation(not extra, base.similarity_ratio, base.findings + extra, base.unified_diff)


def validate_pair_v11(candidate: PairCandidate) -> CandidateValidation:
    """V10 plus same-key literal pytest configuration value replacement."""
    base = validate_pair_v6(candidate)
    if not base.valid:
        return base
    codes = audit_control_contrast(candidate.target_test, candidate.control_test,
        allow_literal_list_edit=True, allow_pytest_option_group=True, allow_pytest_config_value=True)
    extra = tuple(ValidationFinding(code, "error",
        "Preserve operation, setup and oracle. Change one supported trigger input only. "
        "A literal pytest -o/--override-ini value may change with the same key; "
        "it is CLI data, not an embedded program. This does not establish semantic validity.") for code in codes)
    return CandidateValidation(not extra, base.similarity_ratio, base.findings + extra, base.unified_diff)


def validate_pair_v20(candidate: PairCandidate) -> CandidateValidation:
    """V11 contrasts plus a single-use local argv consumed by the next statement."""
    base = validate_pair_v6(candidate)
    if not base.valid:
        return base
    codes = audit_control_contrast(candidate.target_test, candidate.control_test,
        allow_literal_list_edit=True, allow_pytest_option_group=True,
        allow_pytest_config_value=True, allow_bound_pytest_argv=True)
    extra = tuple(ValidationFinding(code, 'error',
        'Preserve operation, setup and oracle; change one supported trigger only. '
        'A local pytest argv list/tuple may be assigned once and consumed only by '
        'the immediately following subprocess call. Aliases, mutation, reassignment '
        'or delayed use are not normalized. Structural support is not semantic proof.') for code in codes)
    return CandidateValidation(not extra, base.similarity_ratio, base.findings + extra, base.unified_diff)


def validate_pair_v26(candidate: PairCandidate) -> CandidateValidation:
    """Keep tested pytest imports out of the outer reporting driver.

    Literal child programs are intentionally not traversed here. This catches
    direct project imports, not every possible dynamic call or a security boundary.
    Existing semantic/oracle/contrast validation is unchanged.
    """
    import ast
    base = validate_pair_v20(candidate)
    if not base.valid:
        return base
    def project(name):
        return name.split('.')[0] in {'pytest', '_pytest'}
    unsafe = False
    for source in (candidate.target_test, candidate.control_test):
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Import) and any(project(a.name) for a in node.names):
                unsafe = True
            elif isinstance(node, ast.ImportFrom) and project(node.module or ''):
                unsafe = True
            elif isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant) \
                    and isinstance(node.args[0].value,str) and project(node.args[0].value) and (
                        isinstance(node.func,ast.Name) and node.func.id=='__import__'
                        or isinstance(node.func,ast.Attribute) and node.func.attr=='import_module'):
                unsafe = True
    extra = (ValidationFinding('pair_driver_project_import','error',
        'Move tested pytest imports and crash-prone objects into a named literal child test program. '
        'The outer paired driver uses stdlib subprocess/tempfile helpers and asserts child results. '
        'Run both child programs and preserve the common oracle; do not suppress the reported bug.'),) if unsafe else ()
    return CandidateValidation(not extra,base.similarity_ratio,base.findings+extra,base.unified_diff)


def validate_pair_v28(candidate: PairCandidate, proposal: dict | None = None) -> CandidateValidation:
    """V26 rules plus one explicitly typed, source-bound INI option change."""
    if not isinstance(proposal, dict) or not isinstance(proposal.get('control_edit'), dict) \
            or proposal['control_edit'].get('literal_type') != 'pytest_ini':
        return validate_pair_v26(candidate)
    base = validate_pair_v6(candidate)
    if not base.valid:
        return base
    from .ini_control import normalized_ini_pair
    from .candidate import parse_candidate_object
    try:
        normalized = normalized_ini_pair({'target_test':candidate.target_test,
            'control_test':candidate.control_test,'intended_delta':candidate.intended_delta,
            'expected_buggy_behavior':{'target':candidate.expected_target_behavior,
                'control':candidate.expected_control_behavior}}, proposal)
        checked = validate_pair_v26(parse_candidate_object(normalized))
        extra = checked.findings
    except (ValueError, TypeError, KeyError):
        extra = (ValidationFinding('control_ini_unsupported', 'error',
            'Use one literal pytest INI binding written to tmp_path / pytest.ini and passed to a direct pytest -c command. '
            'Change exactly one supported output option; keep setup, operation and unconditional oracles.'),)
    return CandidateValidation(not any(f.severity == 'error' for f in extra),
        base.similarity_ratio, base.findings + extra, base.unified_diff)


def _fixture_validation(base: CandidateValidation, sources: dict[str, str]) -> CandidateValidation:
    if not base.valid:
        return base
    from .fixture_bindings import unresolved_fixture_bindings
    extra = tuple(ValidationFinding('fixture_binding_missing', 'error',
        f"{member}: '{name}' is an unresolved global in '{scope}'. Request the builtin pytest "
        'fixture through the test parameter, or define/pass the intended local value explicitly. '
        'Preserve the issue trigger and oracle; this is a setup repair, not semantic review.')
        for member, source in sources.items() for scope, name in unresolved_fixture_bindings(source))
    return CandidateValidation(not extra, base.similarity_ratio, base.findings + extra, base.unified_diff)


def validate_pair_v29(candidate: PairCandidate, proposal: dict | None = None) -> CandidateValidation:
    return _fixture_validation(validate_pair_v28(candidate, proposal),
        {'target_test':candidate.target_test, 'control_test':candidate.control_test})


def validate_target_v29(candidate: TargetCandidate) -> CandidateValidation:
    return _fixture_validation(validate_target_v6(candidate), {'target_test':candidate.target_test})
