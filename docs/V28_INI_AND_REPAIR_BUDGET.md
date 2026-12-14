# V28: explicit INI inputs and useful review scheduling

Prospective protocol, 2026-11-23, before new paid requests. Scope reference: `../../project_proposal.txt`.

Two reproducible implementation defects are addressed without changing strict paired acceptance, model, reasoning, four-call per-arm limit, context, fixed-code isolation or final target-only output:

1. The logging case's `[pytest]\nlog_cli=true\n` parses as Python, so V24–27 recursively inspect it as a child program and cannot select its `config_text` input. V28 adds an explicit `pytest_ini` literal type. It permits exactly one supported output setting to change in a bounded, flat `[pytest]` configuration. The actual literal must have one local assignment, one direct write to `tmp_path / "pytest.ini"` and one direct `sys.executable -m pytest -c str(config)` consumer. Aliases, multiple uses, rebinding, unsupported options, duplicate/default sections, continuations and Python-file replacements fail closed. Existing syntax, oracle and driver checks still apply. Only the admitted data literal is normalized for structural comparison; the materialized control must reconstruct exactly from its proposal. Whole embedded Python body replacement remains unsupported. Failed-proposal feedback lists admitted INI bindings and supported options.
2. After an early static rejection, a both-fail review can leave one call and no opportunity for a repaired generation plus fresh review. V28 schedules an advisory both-fail checkpoint only with three remaining call slots (checkpoint, generation, fresh review) and another allowed generation. Otherwise it uses the observed differential outcomes directly for revision. Mechanical target-fail/control-pass candidates still require review. The artifact auditor reconstructs the same schedule; no both-fail candidate can be accepted.

INI support follows [Python's ConfigParser documentation](https://docs.python.org/3/library/configparser.html) for strict parsing with interpolation disabled and [pytest configuration documentation](https://docs.pytest.org/en/stable/reference/customize.html) for the file role. This intentionally supports a smaller syntax subset, rather than treating arbitrary Python-looking text as configuration. The file/consumer proof extends this project's V20 source-bound argv approach; it is not semantic control proof or a new security boundary.

Before paid testing, run the complete offline suite, historical report/calibration reconstruction, and a no-API buggy-container check of the preserved rejected logging proposal, changing only its literal type to the new explicit contract. Preserve its target bytes, control construction, buggy observations, source hashes and implementation hashes. This is a diagnostic, not a changed historical study outcome, accepted export or fixed-code success.

Then freeze a two-issue V28 development study on fixture scope 5221 and logging 5227, both first-run baseline and paired arms in balanced order. Maximum 16 API calls/$0.20 local reserve. The same V27 subset is baseline 2/2, pair 0/2. The study is targeted development, not a new all-eight result or an isolated estimate of either change's effect. Do not resample or remove failed cases. Keep incomplete/error outcomes and independent worksheets blank. No fixed patch or gold test enters generation or review. Confirm only newly accepted targets on fixed code.

Starting ledger: 497 calls/$0.98492320, no pending request. Keep 550 calls/$2 local guards inside the user's authorized $5 development allowance; separate final-evaluation funds remain unused. Preserve old profiles' behavior and original study artifacts; only V28 admits INI data and uses the new scheduling policy.

## Completed results

The no-API diagnostic executes the previously rejected logging proposal with unchanged target bytes: target fails/control passes. Its separate source-bound artifact is `runs/validation/v28-frozen-ini-execution.json`; this does not change the failed V27 arm.

All four first-run study arms complete:

| Measure | Baseline | Paired |
|---|---:|---:|
| Confirmed buggy-fail/fixed-pass | 1/2 | 1/2 |
| Accepted target failing fixed code | 1 | 0 |
| Inconclusive fixed checks | 0 | 0 |
| Model calls | 6 | 5 |
| Local usage estimate | $0.00928315 | $0.01174175 |

Logging 5227 succeeds in both arms. The paired model selects `config_text` with `literal_type=pytest_ini`; construction and execution pass, review aligns the target and validates the control, and the target passes fixed code. It takes one generation and one review. The control preserves the same logging operation and logger-name oracle, adding only the supported `log_cli_format` setting. This is a recovered paired case relative to the same V27 subset's 0/2. It is targeted development evidence, not an all-eight performance improvement or statistical superiority claim.

Fixture scope 5221 remains unresolved for the pair. Generation 1 selects an invalid qualifier; generation 2 executes but both members fail. V28 skips the unusable late checkpoint and actually executes generation 3, again both-fail. No pair is accepted and no final target is exported for it. The scheduling fix provides a repair opportunity; it does not manufacture a valid control. The scripted regression separately demonstrates a successful final generation/fresh-review sequence within four calls.

The baseline scope candidate is accepted by AI review but fails fixed evaluation. It guesses the strings `module scope` and `function scope`, which the public issue does not require as an exact rendering. This is retained as a false acceptance, not revised using fixed feedback or counted as a success. It reinforces the review/oracle weakness in the comprehensive implementation audit. The fixed check and output filtering work as intended.

All eleven raw responses (seven generation, four review) and wire requests replay exactly. The study has mechanical reports/exports, explicit execution coverage, retrieval/control audits and four blank all-call calibration packets. A post-run metadata check found an inherited V27-only branch that omitted control-assessment fields from the new V28 private calibration index. That analysis-only branch is fixed and tested. The original derived index is preserved in `runs/validation/v28-calibration-original-private-index.json` with a hash-bound correction record. Evidence packets, worksheet bytes/labels, requests, responses and study outcomes are unchanged. No judgment is filled automatically.

Final validation: 665 offline tests pass; Python 3.10 syntax is checked for the changed runtime modules. Twenty-five completed reports and twenty-one calibration sets reconstruct unchanged under the final code; interrupted V15/V22 remain excluded. The V28 generation bundle matches current implementation. Older bundles bind historical implementations and are replayed without pretending they match today's source.

New paid usage: **11 calls/$0.02102490** local estimates. Cumulative ledger: **508 calls/$1.00594810**, no pending request, unchanged **550 calls/$2** guards. No image pulls/builds or final-evaluation spending. Latest all-eight evidence remains V27 baseline 7/8/pair 3/8; do not pool these two V28 cases into it.
