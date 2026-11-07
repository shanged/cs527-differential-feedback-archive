# Requirements and Rubric Traceability

## What is official

The Fall 2026 course-project handout is the controlling local document. It specifies:

- the project must build a generative-AI-based software-QA technique;
- proposal: one page plus five-minute presentation (10%);
- midterm: three-page PDF plus ten-minute presentation (10%);
- final: five-page PDF plus ten-minute presentation (30%);
- grading considers both effort/workload and final results.

The midterm report must include progress, faced challenges and solutions, changes since proposal, and the final-report plan.

No separate point-by-point Fall 2026 rubric was found in the local files or on the public course pages searched on October 18, 2026. Canvas may contain a private rubric; verify the assignment page before submission.

## Historical guidance (not the current rubric)

A public Spring 2023 version of UIUC CS527 asked midterm teams to prepare 8-9 slides for about eight minutes plus two minutes of questions and cover problem, current solution, evaluation, current results versus the midterm goal, and the next-month plan. This is useful structural evidence, but its timing and weights differ from Fall 2026 and must not override the current handout.

The supplied presentation guide recommends roughly two slides per three minutes, opening with motivation and a precise problem statement, minimizing text, visualizing complex workflows, and clearly explaining quantitative plots.

## Working rubric inferred from official requirements

This is a self-check, not an instructor-issued scoring rubric.

| Criterion | Evidence to include | Status now |
|---|---|---|
| Generative-AI QA technique | LLM pair-generation/revision workflow | one live model-revised pair executed on buggy and fixed code |
| Concrete technical progress | runnable decision module, tests, execution logs | gated pipeline, six Docker isolation cases, full three-revision Docker smoke, and 85 passing tests |
| Progress | completed artifacts and pilot evidence | one confirmed fail-pass example; baseline and broader pilot pending |
| Challenges and solutions | concrete problem -> action -> evidence | first candidate's unsupported fixture/oracle prompted validator and prompt repairs; revision succeeded |
| Changes since proposal | original vs revised workflow and rationale | documented |
| Evaluation design | baseline, treatment, sample, metrics, budgets | drafted |
| Final plan | remaining tasks, milestones, fallback scope | drafted |
| Effort/workload | commits/logs, issue attempts, experiment records | progress log, two completed calls, run artifact, and conclusive fixed-result JSONL |
| Results | pilot table, examples, failures, interpretation | one issue-aligned buggy target fail/control pass and fixed target pass; no baseline result |
| Report compliance | three-page PDF | pending |
| Presentation compliance | ten minutes; visual workflow/results | pending |

## Submission gate

- [ ] Check Canvas for a private rubric, due date, file naming, and submission rules.
- [ ] Report is exactly three pages unless Canvas says otherwise.
- [ ] Every required midterm topic is explicitly headed or easy to locate.
- [ ] Claims of progress link to code, tests, logs, or result tables.
- [ ] Planned and completed work are clearly distinguished.
- [ ] Presentation rehearses under ten minutes with room for questions if required.
- [ ] Figures remain readable when exported to PDF.
- [ ] Sources, borrowed visuals, tools, and collaborators are acknowledged.

## Sources consulted

- Local Fall 2026 course-project handout: `../Course Project cs527.pdf`
- Local presentation guide: `../guide-presentations.pdf`
- Public UIUC CS527 Spring 2023 course page: https://lingming.cs.illinois.edu/courses/cs527-s23.html
- Official Fall 2026 course listing: https://courses.illinois.edu/schedule/2026/fall/CS/527

