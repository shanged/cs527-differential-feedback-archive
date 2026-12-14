# Preliminary post-pilot quality audit (2026-11-09)

This is an assistant review of the four frozen model outputs, based on the
public issue reports, generated source, and buggy execution traces. It is
neither an independent blinded human judgment nor a change to the primary
mechanical fail-pass outcomes. The source artifacts and hashes are in
`PROSPECTIVE_RUN_LOG.md`.

| Issue and arm | Preliminary issue alignment | Preliminary control quality | Reason |
|---|---|---|---|
| pytest-7168 baseline | No | Not applicable | Inner pytest collected zero tests because the generated function was `case()`. The outer assertion failed for exit 5, and the target also failed on fixed code. |
| pytest-7168 differential | Yes | Yes | The inner `test_case()` was collected. Buggy pytest produced `INTERNALERROR` when `__repr__` raised; the control differed only in using a safe `__repr__` and passed with the same oracle. |
| pytest-5221 differential | Yes | **Questionable under the same-oracle rule** | The target checks for the missing session-scope label and passes after the fix. Its control changes fixture scope **and** changes the assertion to check a fixture docstring instead of the scope label. That control passes, but it is a weaker comparator than the proposal describes. |
| pytest-5221 baseline | Yes | Not applicable | The first-run target asks `pytest --fixtures` for the module-scoped `module_resource` fixture and checks its scope label. It was missing on buggy code and present after the fix; the generated assertion observes the reported behavior. |

The mechanical pilot remains baseline 1/2 and differential 2/2 fail-pass.
Under a stricter paired-quality interpretation, pytest-5221's differential
control may be inapplicable, leaving only one clearly valid differential
pair. An independent reviewer should apply a written same-operation/same-
oracle rule before final quality-adjusted counts are reported. The `audit-run`
command identifies the zero-collection and changed-oracle risks automatically;
it cannot decide issue alignment or control validity by itself.
