# Capstone Prep: From Scores to Feedback Loops

Use this short guide before lesson 16 or `99-ticket-project`. It does not replace any lesson; it shows how the evaluation and production lessons combine into the capstone workflows.

## Why this exists

Lesson 16 is larger than a normal lesson because it combines four ideas:

1. Scores make quality measurable.
2. CI gates use scores to stop regressions.
3. Evaluation methods decide how scores are produced.
4. Production metadata tells you which traces matter operationally.
5. Guardrails must be named by where they run: evaluator (online guardrail) before the user relies on output, or evaluator (offline guardrail) over datasets, experiment outputs, and sampled traces.

The course treats traditional tests and evals as complementary. Tests protect
deterministic contracts. Evals measure whether model, prompt, and agent behavior
is good enough across real or representative examples.

If those ideas are clear, lesson 16 reads as one connected workflow instead of a pile of features.

## Decision aids before capstones

- Use [`retail-observable-agent-runbook.md`](retail-observable-agent-runbook.md)
  when you want the full production path with plain-English next steps from
  trace to feedback, queue, dataset, experiment, CI, owner routing, and rollback.
- Use [`evaluation-decision-tree.md`](evaluation-decision-tree.md) to pick the
  right evaluation method by failure mode, risk, and cost.
- Use [`evaluation/scorer-setup-workshop.md`](evaluation/scorer-setup-workshop.md)
  when the team needs a standalone exercise for choosing score families, score
  types, owners, routes, datasets, trace evidence, and first validation commands.
- Use [`guardrail-lifecycle-exercise.md`](guardrail-lifecycle-exercise.md) to
  connect live guardrail blocking, Langfuse evidence, production alerting,
  datasets, offline evaluators, and CI gates.
- Use [`annotation-queue-workshop.md`](annotation-queue-workshop.md) to practice
  score configs, calibration traces, queue review, disagreement handling, and
  rubric updates with concrete lesson 16 traces.
- Use [`common-mistakes.md`](common-mistakes.md) when traces/scores look wrong,
  CI results are surprising, or feedback loops do not behave as expected.

## The bridge into lesson 16

| Prior lesson | What it teaches | How lesson 16 uses it |
|---|---|---|
| [11 · Hierarchical Guardrails](../11-hierarchical-guardrails/) | Run an evaluator (online guardrail) in the serving path so unsafe content can be allowed, warned, or blocked before the user relies on it. | Lesson 16 keeps the same distinction when it decides which checks belong before response, after trace capture, or inside release gates. |
| [12 · Evaluations & Scores](../12-evaluations-scores/) | Attach quality scores to generations. Flat scores vs. decomposed verdict/category/severity triples. | User thumbs-up/down, business outcomes, and judge scores all become trace scores. Decomposed scores drive queue routing by category and SLA by severity. |
| [13 · CI Validation & Gating](../13-ci-validation-gating/) | Compare evaluator (offline guardrail) scores to thresholds and fail CI. | Experiments and judge scores decide whether a prompt/model change should ship. |
| [14 · Evaluation](../14-evaluation/) | Choose inline, post-hoc, and batch evaluation methods. | Feedback arrives from UI clicks, backend events, offline judges, and experiment evaluators (offline guardrail). |
| [15 · Sessions, Users & Production](../15-sessions-users-production/) | Track sessions, users, cost, and online guardrail levels. | Feedback can be routed by user journey, risk state, cost level, affected sessions, and evaluator (online guardrail) decisions. |

For the human-review branch of this bridge, run the [Annotation Queue Workshop](annotation-queue-workshop.md) before the full lesson 16 gate.

## The lesson 16 operating loop

```text
trace -> user score -> approved dataset item -> judge calibration -> experiment -> CI gate
```

Read that chain as one product workflow:

1. Flo answers a Northwind question and Langfuse records the trace.
2. A user gives feedback on the exact trace.
3. Trusted answers become dataset items.
4. Judges are calibrated against user feedback.
5. Experiments replay the dataset against prompt/model changes.
6. Evaluators (offline guardrail) block releases when quality drops.

## Before starting lesson 16

You are ready if you can answer these questions:

- What is the difference between a trace, observation, generation, and score?
- Why is a user feedback score stronger evidence than a developer saying an answer "looks good"?
- When should a behavior be covered by a traditional test, and when does it need an eval rubric or dataset?
- Is this evaluator an online guardrail that protects the current user interaction, or an offline guardrail that protects a future release?
- How does a dataset item become reusable regression evidence?
- Why should CI use deterministic or calibrated evaluator scores instead of manual inspection?
- How do `session_id`, `user_id`, cost, and online guardrail levels help route review work?

If any answer feels fuzzy, review lessons 12, 13, 14, 14b, and 15 before running the full lesson 16 app.

## Done checklist for this prep guide

- You can explain why tests and evals are complementary, not substitutes.
- You can choose a first evaluation method for one failure mode in your app.
- You can describe the chain: trace -> score -> dataset -> experiment -> CI gate.
- You know which lesson to revisit if one link in that chain is unclear.

## Bridge into `99-ticket-project`

`99-ticket-project` is the advanced workshop. It takes the same ideas from lesson 16 and applies them to a production-style support ticket workflow.

| Main-course concept | Where it appears in `99-ticket-project` |
|---|---|
| Trace tree | `01-single-ticket` agent root with child spans and generations |
| Dataset-driven eval | `02-datasets` |
| LLM judge | `03-llm-judge` |
| Human/post-hoc scoring | `04-human-feedback` |
| Prompt comparison | `05-prompt-ab` |
| Session/user context | `06-sessions-users` |
| Cost governance | `07-cost-gates` |
| Privacy controls | `08-pii-masking` |
| Async production scoring | `09-online-eval` evaluator (offline guardrail over sampled traces) |
| Merge/release gate | `10-ci-gate` evaluator (offline guardrail for releases) |

## Recommended path

For the smoothest route:

```text
01 -> 02 -> 03 -> 04 -> 05 -> 06 -> 07 -> 08 -> 09 -> 10 -> 11 -> 12 -> 13 -> 14 -> 14b -> 15 -> this guide -> 16 -> 99
```

Folder numbers now match the main learning ladder. The `99-ticket-project` folder remains an intentionally separate advanced workshop.
