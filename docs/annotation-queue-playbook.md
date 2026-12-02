# Annotation Queue Playbook

This playbook helps product and delivery teams run human annotation queues in a repeatable way. To practice the steps with runnable course material, use the [Annotation Queue Workshop](annotation-queue-workshop.md).

## Purpose

Use annotation queues when:

- Automated evaluators disagree with user feedback.
- Policy/compliance nuance is too subtle for deterministic checks.
- You need high-confidence labels for dataset curation.

Do not use annotation for every trace by default. Use routing and sampling.

## Operating model

| Role | Responsibility |
|---|---|
| PM / Delivery lead | Defines scope, SLAs, routing policy, and review cadence |
| Reviewer | Applies score rubric and leaves concise rationale |
| Quality owner | Audits agreement, resolves ambiguous cases, updates rubric |
| Engineer | Maintains queue ingestion, trace links, and score write-back |

## Setup checklist

1. Define score configs first (name, type, allowed values, rubric meaning).
2. Define queue routing criteria:
   - low user feedback,
   - guardrail-triggered traces,
   - evaluator disagreement,
   - high-value user segments.
3. Define review SLA by severity:
   - high risk: same day,
   - medium risk: next business day,
   - low risk: batched weekly.
4. Define escalation path for compliance or policy conflicts.
5. Define acceptance criteria for adding traces to datasets.

## Rubric design rules

- One quality axis per score. For complex judgment families (compliance, tone, faithfulness, relevance, vulnerable customer), apply the [Score Decomposition Pattern](../LLM-Evaluations-Score-taxonomy.md#score-decomposition-pattern): separate verdict, category, and severity into three score configs so routing and SLA can each key off the right dimension.
- Keep definitions short and concrete.
- Include positive and negative examples.
- Include tie-break guidance for uncertain cases.
- Version the rubric when meaning changes.

## Queue workflow

```text
trace routed -> reviewer assigns scores -> rationale added -> quality audit ->
(optional) dataset promotion -> evaluator calibration update
```

## Reviewer workflow (per item)

1. Open trace and inspect agent/tool/guardrail evidence.
2. Apply rubric score per axis.
3. Add 1-2 sentence rationale tied to trace evidence.
4. Flag escalation if policy/compliance risk is present.
5. Mark whether trace is dataset-eligible.

## Quality control

Track these metrics weekly:

- Review throughput (items/day)
- SLA adherence by severity
- Inter-reviewer agreement rate
- Escalation rate
- Dataset acceptance rate
- Judge-human disagreement rate

If agreement falls, pause throughput goals and tighten rubric clarity first.

## Disagreement policy

When reviewers disagree:

1. Keep both provisional labels.
2. Escalate to quality owner for adjudication.
3. Record final decision and rationale.
4. Update rubric examples to prevent repeated ambiguity.

## Integration with lessons

- Lesson 14: human post-hoc feedback method selection.
- Lesson 15: use session/user/cost/guardrail metadata to prioritize review.
- Lesson 16: queue output becomes calibration and dataset input.

## Practice in the course

| Playbook idea | Practical course example |
|---|---|
| Define score configs before review starts. | Lesson 16 [Score Configs & Annotation](../16-user-feedback-loop/README.md#score-configs--annotation). |
| Route traces into an annotation queue. | Lesson 16 feedback endpoints and [Create Trace, Scores, Queue Item, And Dataset Item](retail-observable-agent-runbook.md#5-create-trace-scores-queue-item-and-dataset-item). |
| Train reviewers with calibration traces. | [Annotation Queue Workshop](annotation-queue-workshop.md#day-2-seed-and-calibrate-20-traces) and `16-user-feedback-loop/backend/seed_calibration_traces.py`. |
| Update rubrics from disagreement. | [Annotation Queue Workshop](annotation-queue-workshop.md#day-5-review-disagreement-and-update-the-rubric) and lesson 16 [Rubric blind spots and few-shot fixes](../16-user-feedback-loop/README.md#rubric-blind-spots-and-few-shot-fixes). |
| Turn reviewed examples into release evidence. | Lesson 16 `seed_dataset.py`, `judge_eval.py`, and `experiment.py` via [retail-observable-agent-runbook.md](retail-observable-agent-runbook.md#golden-path-commands). |

## Common anti-patterns

- Mixing multiple quality dimensions into one score.
- No rationale requirement for labels.
- Sampling only easy traces and missing edge cases.
- Feeding unreviewed labels directly into release gates.
- Ignoring evaluator-human disagreement trends.

## Minimal launch plan (one week)

1. Day 1: define score configs and routing criteria.
2. Day 2: train reviewers on rubric with 20 calibration traces.
3. Day 3-4: run queue with daily quality huddle.
4. Day 5: review agreement/disagreement metrics and update rubric.

For a step-by-step version of this week, run the [Annotation Queue Workshop](annotation-queue-workshop.md).
