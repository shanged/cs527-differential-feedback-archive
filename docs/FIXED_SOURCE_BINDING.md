# Fixed-code child-process source binding

Completed 2026-11-23 after the v19 development run. This is an evaluation-integrity
fix, not a measured generation-method improvement.

## Reproduced defect

Fixed evaluation archives and patches source in a temporary checkout and uses
PYTHONPATH to import it. The outer import probe verified that checkout. A generated
test could launch another Python process with a replacement environment that
removed PYTHONPATH, causing the child to import the installed buggy checkout.
That child failure was previously scored as failure on fixed code.

The v19 paired pytest-8365 target did exactly this with an environment containing
only LOGNAME. Trusted evidence in `runs/validation/v19-fixed-nested-import-probe.json`
shows outer pytest imported from the temporary fixed tree, while its child
imported from `/testbed/src/pytest`. This invalidates that fixed-failure
classification; it does not by itself prove the frozen test would pass a valid
fixed check.

## Implemented guard

`fixed_source_guard.py` supplies a fixed-only outer pytest plugin. It wraps Popen
after trace-plugin configuration and checks recognized direct Python/pytest
launches before spawning. Required import-path entries must be inherited at the
front of PYTHONPATH; environment-isolation flags and a working directory inside
the original `/testbed` checkout are rejected. Python option values are skipped
when checking flags. Positional Popen environment/cwd arguments are covered.
Non-Python commands retain their behavior.

An invalid launch leaves an unbound marker and raises before starting the child.
The trusted bootstrap checks the marker independently, so a caught exception
cannot turn that observed violation into a conclusive pass. A missing guard
marker is likewise an infrastructure error. The adapter returns Outcome.ERROR;
fixed finalization records it as inconclusive rather than fixed failure.
The guard never repairs the child's environment or rewrites the frozen test.

The plugin coexists with tracing/XML evidence modes. Original bootstrap strings
remain archived unchanged; the fixed path composes a new guarded bootstrap.
Future frozen input bundles include the guard source. Buggy generation and
revision feedback do not receive fixed-source information.

This is bounded instrumentation of recognized direct Python/pytest launches,
not an attestation of all imports made by arbitrary indirect launchers or
process trees. It checks the demonstrated environment/cwd failure mechanisms;
it does not replace independent test-quality assessment.

## Verification and preserved evidence

- Six offline guard tests cover environment inheritance and stripping, shadowing
  prefixes, isolated flags, original cwd, positional arguments, blocked spawning,
  caught exceptions, bootstrap composition and infrastructure classification.
- Six final trusted Docker checks passed their expected outcomes: inherited
  environments execute the fixed imports in default/XML modes; stripped
  environments, original cwd and isolated Python are marked inconclusive.
- A source-bound audit rechecked all ten accepted v19 frozen targets. Nine pass
  on fixed code; the stripped-environment paired 8365 target is inconclusive.
- The original study's manifest/result/report bytes are retained. Supplemental
  evidence must accompany use of its raw false-acceptance count. No additional
  success is inferred and no candidate was regenerated or rewritten.

Guarded target rechecks:
`runs/validation/v19-fixed-source-recheck-34dee1aa20d80c40/summary.json`.
Final trusted probes:
`runs/validation/fixed-source-guard-final-2abce3c7769a1330.json`.
The final full offline suite has 599 passing tests. No API calls, image pulls or
builds were needed to finish this correction after resumption.
