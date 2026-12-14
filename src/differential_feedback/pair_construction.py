"""Materialize a control from one bounded exact edit; never execute source.

This is a representation change, not a semantic-control validator. Existing
syntax, oracle and contrast gates must still check the resulting pair.
"""
from __future__ import annotations

from .candidate import parse_candidate_object


def construct_pair(proposal: object) -> tuple[dict, tuple[str, ...]]:
    """Return an ordinary pair and deterministic edit-validation codes.

    Well-shaped but inapplicable edits produce an identical control and an
    error code so the normal bounded revision loop can repair them. Malformed
    protocol objects raise ValueError, just like the ordinary candidate parser.
    """
    if not isinstance(proposal, dict) or set(proposal) != {
        "target_test", "control_edit", "intended_delta", "expected_buggy_behavior"
    }:
        raise ValueError("control-edit candidate has unexpected fields")
    edit = proposal["control_edit"]
    if not isinstance(edit, dict) or set(edit) != {"before", "after"} or any(
        not isinstance(edit[key], str) for key in ("before", "after")
    ):
        raise ValueError("control_edit must contain exactly two strings")
    pair = {key: proposal[key] for key in
            ("target_test", "intended_delta", "expected_buggy_behavior")}
    pair["control_test"] = proposal["target_test"]
    parse_candidate_object(pair)  # Reuse field and behavior validation.
    source, before, after = pair["target_test"], edit["before"], edit["after"]
    if len(source) > 20_000:
        return pair, ("control_edit_target_oversized",)
    if not before or max(len(before), len(after)) > 2000:
        return pair, ("control_edit_bounds_invalid",)
    start = source.find(before)
    if start < 0:
        return pair, ("control_edit_anchor_missing",)
    # str.count ignores overlaps: 'aa' in 'aaa' must be ambiguous too.
    if source.find(before, start + 1) >= 0:
        return pair, ("control_edit_anchor_ambiguous",)
    if before == after:
        return pair, ("control_edit_no_change",)
    control = source[:start] + after + source[start + len(before):]
    if len(control) > 20_000:
        return pair, ("control_edit_result_oversized",)
    pair["control_test"] = control
    return pair, ()
