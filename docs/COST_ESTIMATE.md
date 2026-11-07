# API cost estimate (2026-10-18)

This is a planning estimate, **not a bill or a guaranteed maximum**. Two
completed GPT-5.6 Luna calls for the one-issue pilot used 1,868 input and 1,814
output tokens, for a local usage-based estimate of **$0.0026438** combined.
The earlier HTTP 429 has a separate $0.05 conservative *local ledger debit*;
that is not a confirmed provider charge. Prices can change; check the linked model pages before
each paid batch. `generate-one` is one request per invocation; `run-one` can make
up to four calls for the single allowlisted pilot issue. Both use a shared
append-only local ledger with a default $1/40-call project guard. The one-issue
controller has produced one accepted target-fail/control-pass pair on the buggy
Docker image. The broader benchmark/fixed-revision runner is not implemented.

The midterm target of one initial pair plus three revisions permits **four**
calls for one issue. The larger two-arm cost table below is a separate draft
with three calls per issue per arm; it does not price that exact midterm run.

## Workload assumption

The current draft experiment uses two arms (single-test baseline and
target/control differential), the same model in both arms, at most three model
calls per issue per arm, and an intended limit of 30,000 input plus 6,000
output tokens per issue per arm. Those limits are in `config.example.toml` for
the *future* controller; they are not currently enforced across calls.

| Phase | Scope | Calls | Input tokens | Output tokens |
|---|---|---:|---:|---:|
| Development / prompt revisions | 20 extra one-shot calls at the original 2026-10-18 preview's 6,675 estimated input and 4,000 max output tokens | 20 | 133,500 | 80,000 |
| Pilot | 5 issues x 2 arms x up to 3 calls | 30 | 300,000 | 60,000 |
| Main experiment | 25 more issues x 2 arms x up to 3 calls | 150 | 1,500,000 | 300,000 |
| Total planning scenario | 30 distinct issues plus 20 exploratory calls | 200 | 1,933,500 | 440,000 |

The actual prompt is likely shorter than the 30k-token issue/arm planning
allowance; the full experiment may cost less. Conversely, changing the sample,
repeating the entire experiment, using larger prompts, or exceeding these
budgets costs more. In particular, 100 distinct issues at the same per-issue
limits would use 6M input and 1.2M output tokens before extra development calls.

Cost formula: `(input_tokens x input_price + output_tokens x output_price) /
1,000,000`. Rates below are Standard, short-context, uncached text rates in USD
per million tokens. No Batch/Flex discount, cache hit, or data-sharing discount
is assumed. A cache write can cost more than ordinary input, so the first-run
command uses the published cache-write rate as a conservative input estimate.

| Model | Input / output rate | Pilot | Main 25 | Extra revisions | Total scenario |
|---|---:|---:|---:|---:|---:|
| `gpt-5-nano` | $0.05 / $0.40 | $0.039 | $0.195 | $0.039 | $0.273 |
| `gpt-6-luna` | $0.10 / $0.50 | $0.060 | $0.300 | $0.053 | $0.413 |
| `gpt-4o-mini` | $0.15 / $0.60 | $0.081 | $0.405 | $0.068 | $0.554 |
| `gpt-5.6-luna` | $0.20 / $1.20 | $0.132 | $0.660 | $0.123 | $0.915 |
| `gpt-5.4-nano` | $0.20 / $1.25 | $0.135 | $0.675 | $0.127 | $0.937 |
| `gpt-5.4-mini` | $0.75 / $4.50 | $0.495 | $2.475 | $0.460 | $3.430 |
| `gpt-6.1-sol` | $2.00 / $10.00 | $1.200 | $6.000 | $1.066 | $8.266 |
| `gpt-5.6-terra` | $2.00 / $12.00 | $1.320 | $6.600 | $1.226 | $9.146 |
| `gpt-5.6-sol` | $4.00 / $20.00 | $2.400 | $12.000 | $2.132 | $16.532 |
| `gpt-6-astra` | $10.00 / $50.00 | $6.000 | $30.000 | $5.329 | $41.329 |

This table covers general-purpose text models relevant to this task, not every
historical, fine-tuned, audio, image, realtime, or specialized GPT variant.
Several older models may be deprecated or less capable at code generation; a
lower price does not guarantee a lower *cost per valid reproduction*. Begin with
the older `gpt-5.6-luna` for the project and compare quality in the small pilot.
`gpt-5-nano` is cheaper but may be too weak for generating valid tests. Avoid
switching model between baseline and differential arms within an experiment.

## Costs outside the table

- Current dry runs, unit tests, and local Docker execution create no OpenAI API
  model charge. Local disk, bandwidth, electricity, and time still matter.
- Cloud compute, paid storage, built-in model tools, hosted containers, image
  downloads from paid registries, and any external evaluation service are not
  included. The current one-shot request disables tools.
- An API account may require paid billing access even for a fractions-of-a-cent
  request. The [GPT-5.6 Luna model page](https://developers.openai.com/api/docs/models/gpt-5.6-luna)
  currently lists the API free tier as unsupported.
- The existing `max_cost_usd_per_issue = 0.50` is a future-controller draft,
  not the forecast and not enforced by `generate-one`. If it were interpreted
  per arm, 30 issues x 2 arms x $0.50 would allow $30, far above the Luna
  token-price scenario. The controller should use a smaller explicit budget and
  a carefully designed experiment-wide cap before any bulk run. The present
  $1/40-call ledger is for the narrow pilot, not a bulk experiment budget.
- A single first live GPT-5.6 Luna request at the current preview size (6,675
  estimated input plus 4,000 maximum output) is about $0.0061 at standard
  uncached rates, or about $0.0065 using the $0.25/M cache-write input rate.
  The input count is a heuristic, not a provider-enforced token ceiling.

## Spending safeguards

1. Keep `generate-one` in preview mode until the user explicitly chooses to
   fund a call. No API key should appear in chat, files, or Git.
2. Before `--send`, set a small project **hard spend limit** in the API
   dashboard. An alert alone does not stop requests. [OpenAI's spend-limit
   guide](https://developers.openai.com/api/docs/guides/spend-limits) says
   enforcement is not instantaneous, so this is a backstop, not an exact cap.
3. The first two completed calls and their outputs have been inspected. Make
   additional calls only for a specific evaluation need. A timeout may have
   been billed; check usage before retrying.
4. Do not begin a bulk pilot until additional images, fixed-revision evaluation,
   and the experiment-wide protocol are implemented and tested. The current
   spend journal is a local guard, not a provider billing ceiling.

Pricing sources: [current OpenAI API pricing](https://developers.openai.com/api/docs/pricing),
[GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna),
[GPT-5 nano](https://developers.openai.com/api/docs/models/gpt-5-nano),
[GPT-4o Mini](https://developers.openai.com/api/docs/models/gpt-4o-mini),
[GPT-5.6 Luna](https://developers.openai.com/api/docs/models/gpt-5.6-luna),
[GPT-5.4 nano](https://developers.openai.com/api/docs/models/gpt-5.4-nano),
[GPT-5.4 Mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini),
and [GPT-5.6 Terra](https://developers.openai.com/api/docs/models/gpt-5.6-terra).
