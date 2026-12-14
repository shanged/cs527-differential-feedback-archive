# V29: preserve paired repair opportunities

Prospective development protocol, 2026-11-23, before new paid requests. Goal: improve paired reproduction within the existing proposal, using actual observed bottlenecks rather than a more permissive acceptance rule.

The saved V27 username pair first fails because its outer function uses tmp_path without requesting that fixture. It spends call two on semantic review of the resulting NameError. Generation three repairs only the signature, then both members pass: its Windows-style backslash username is a valid filename on the pinned Linux runner. There is no remaining generation-plus-review opportunity. This is not evidence that a previously working target was destroyed; initial setup never reached the reported operation.

V29 adds a bounded compiler-scope check for unresolved builtin-fixture globals in outer test scopes. Both baseline and paired arms use it. It distinguishes arguments, locals, closures, imports and module bindings, examines no literal child program, and skips dynamic namespaces. It does not execute, rewrite or inject fixture arguments, nor does it promise to find every undefined name. Existing source/oracle/control checks and fresh target/control review remain unchanged. Statically finding this setup error permits immediate generation repair without spending a semantic review on it.

Generation and revision prompts in both arms now disclose that the approved immutable runner is Linux. A Windows path separator cannot simply be copied as a Linux-invalid filename. The model must justify a platform-equivalent trigger from public issue/buggy source, preserve the environment and tested operation, and acknowledge unsupported platform assumptions rather than fabricate a contrast. Pair-only child-driver requirements remain explicit. The model, low reasoning, context, review prompt/schema, four total calls and all acceptance conditions stay unchanged from V28.

The implementation uses [Python compiler symbol tables](https://docs.python.org/3.10/library/symtable.html), and [pytest's documented fixture argument mechanism](https://docs.pytest.org/en/stable/how-to/tmp_path.html). [getpass.getuser documentation](https://docs.python.org/3.10/library/getpass.html) establishes environment-variable precedence; preserving the parent environment also retains the project's fixed-source safeguards. These are scoped engineering fixes, not a new semantic verifier or a guarantee of meaningful controls.

Before paid work, run the full suite, historical report/calibration reconstruction and a source-bound replay of the actual rejected username proposal under old/new static policies. Then freeze four issues: fixture scope 5221, logging 5227, repr 7168 and username 8365. Run all eight first arms, balanced order, maximum 32 model requests/$0.40 local reserve. Do not select cases or resample using new outcomes. These four cases cover an unresolved control, preservation of the recovered INI case, the known semantic-review weakness, and the observed setup/platform bottleneck. Keep all failures and unclear outcomes. This is targeted development, not an all-eight update or an isolated effect estimate for either change.

Primary outcome is exported target fail-on-buggy/pass-on-fixed over all four declared issues, with false acceptance, inconclusive checks, execution/review/static rejection counts and cost. Compare descriptive results with the same V27 four cases (baseline 4/4, pair 0/4), while separately preserving V28's two-case 1/2 versus 1/2 result. No fixed patch/outcome enters generation, no favorable replay changes an original decision, and independent judgments remain blank.

Starting ledger: 508 calls/$1.00594810. Keep the existing 550 calls/$2 local guards within the user's $5 development allowance. Worst-case new study fits at 540 calls/$1.40594810. No use of separate final-evaluation funds or image pulls/builds. Freeze implementation before calls and archive every raw request/response.

## Completed targeted results

| Issue | Baseline confirmed fail-pass | Paired confirmed fail-pass |
|---|---|---|
| 5221 fixture scope | No | No |
| 5227 logging format | Yes | Yes |
| 7168 repr reporting | Yes | Yes |
| 8365 username/temp directory | Yes | Yes |
| Total | 3/4 | 3/4 |

Both arms have zero accepted fixed failures and zero inconclusive fixed checks. Each uses nine model calls. Baseline costs $0.01583825 and paired $0.02247040, total **18/$0.03830865** local estimates. All eighteen raw request/response analyses replay exactly, and all first arms remain saved.

The username pair requests the outer tmp_path fixture, copies the parent environment, overrides LOGNAME with `contoso/john_doe`, and runs a child test that calls tmp_path_factory.mktemp. Target failure is a FileNotFoundError on the username-derived directory; control `john_doe` passes. Its fresh target/control review accepts the contrast and the target passes fixed code with fixed-source checks active. This is a concrete recovery relative to V27's missing-fixture/Windows-separator sequence. The missing-fixture gate has **zero activations in the fresh run**: the initial model output is already correctly bound. Its prevention effect is supported by the frozen-source replay and scripted four-call test, not by claiming it fired in this new success.

The repr pair keeps the public reproducer's failing attribute access and changes a shared repr-mode input from `raise` to `safe`. Both execute the same child pytest operation and common ordinary-failure oracle. Review recognizes the secondary exception as the public reporting failure chain; the target passes fixed code. The semantic review prompt/code are unchanged, and identical-input instability was previously established. Therefore a favorable new generated case is not proof that reviewer reliability is fixed.

Logging retains the earlier INI recovery. Scope still spends an initial construction repair and ends both-fail; its baseline spends a syntax repair and receives unclear semantic review. Both remain unsuccessful in the denominator. No control viability judgments are invented.

The same V27 four-case subset was baseline 4/4/pair 0/4. This targeted run recovers three paired cases, but it is stochastic development evidence, not a causal estimate of the fixture gate, platform guidance, or any single prior change. V28's logging recovery is not newly credited to V29. No results are stitched into an eight-issue score. An unchanged-method broader run is separately predeclared in `V30_V29_BROADER_DEVELOPMENT.md`.

Seven all-call calibration packets plus independent quality/control/viability worksheets are prepared and blank. Cumulative ledger after this run is **526/$1.04425675**, no pending request. Final-evaluation funds remain untouched.
