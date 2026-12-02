# PM/SL Weekly Evaluation Ritual

Use this ritual to turn evaluation signals into product and delivery decisions every week.

## Objective

Run a short, repeatable cycle that answers:

- What quality/risk changed this week?
- What should ship, pause, or rollback?
- Which failures should become dataset and evaluator updates?

## Weekly cadence (45-60 minutes)

1. Review top-level score trends:
   - quality,
   - safety/compliance,
   - user feedback,
   - business outcomes,
   - cost and latency.
2. Review disagreement hotspots:
   - user vs evaluator,
   - evaluator vs human review.
3. Inspect top failing traces by severity.
4. Decide actions for each failure theme:
   - prompt update,
   - tool fix,
   - guardrail/routing change,
   - rubric change,
   - queue routing update.
5. Record release recommendation:
   - go,
   - go with guardrails,
   - hold,
   - rollback.

## Inputs to bring

- Score trend dashboard (current vs previous period)
- Annotation queue summary
- Evaluator disagreement summary
- Experiment and CI gate results
- Top customer-impact incidents or escalations

## Practice in the course

| Ritual input | Practical course example |
|---|---|
| Score trend dashboard | Lesson 16 [Score Configs & Annotation](../16-user-feedback-loop/README.md#score-configs--annotation) and Langfuse Score Analytics after running `judge_eval.py`. |
| Annotation queue summary | [Annotation Queue Workshop](annotation-queue-workshop.md), especially Day 3-4 queue running and daily huddle. |
| Evaluator disagreement summary | Lesson 16 [Rubric blind spots and few-shot fixes](../16-user-feedback-loop/README.md#rubric-blind-spots-and-few-shot-fixes). |
| Experiment and CI gate results | [retail-observable-agent-runbook.md](retail-observable-agent-runbook.md#8-run-the-experiment-gate) and [Run Repository CI Gates](retail-observable-agent-runbook.md#10-run-repository-ci-gates). |
| Guardrail/risk escalations | [guardrail-lifecycle-exercise.md](guardrail-lifecycle-exercise.md). |

## Decision outputs

Capture these in one weekly note:

- Top 3 quality risks and owners
- Top 3 product opportunities and owners
- Changes approved for next release
- Changes blocked pending evidence
- Dataset updates required for regression protection

## Escalation triggers

Escalate immediately when:

- compliance or safety score crosses threshold,
- high-value segment quality drops,
- disagreement rate spikes,
- cost rises without quality gain,
- CI gate repeatedly fails on same theme.

## Good operating behavior

- Keep one owner per action.
- Keep one due date per action.
- Keep one metric to confirm each action worked.
- Re-check previous week's actions first in each ritual.

## Suggested artifacts to maintain

- Weekly scorecard snapshot
- Open risk register (quality, compliance, cost)
- Evaluator calibration log
- Dataset curation backlog
