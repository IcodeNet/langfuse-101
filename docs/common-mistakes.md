# Common Mistakes and Recovery Guide

This guide lists frequent mistakes learners hit while progressing through Langfuse 101, plus fast checks and fixes.

## How to use this guide

For each issue:

1. Confirm the symptom.
2. Check the likely root cause.
3. Apply the recovery steps.
4. Re-run the lesson and validate in Langfuse.

## Frequent mistakes by area

| Area | Symptom | Likely cause | Recovery |
|---|---|---|---|
| Tracing basics (01-04) | Trace exists but useful context is missing | No tags or missing propagated attributes | Add tags and use `propagate_attributes()` consistently. |
| Context propagation (03, 15) | Multi-turn view is fragmented | Inconsistent `session_id`/`user_id` per turn | Generate once per conversation and reuse across turns. |
| LLM instrumentation (05) | Cost/token insights look wrong | Model metadata or usage not attached as expected | Verify generation observation captures model and token fields. |
| Prompt management (06-07) | Behavior changed but no code diff | Prompt version/label changed in Langfuse UI | Track prompt label/version in run metadata and compare runs. |
| Tool calling (08) | Agent output fails silently | Tool errors not traced with level/status | Record tool observations with explicit error/warning metadata. |
| Multi-agent routing (10) | Wrong specialist chosen repeatedly | Routing rationale/confidence not visible | Trace routing decisions and include classifier confidence in metadata. |
| Guardrails (11, 15) | Unsafe output slips through or safe output is blocked | Guardrail criteria too loose/tight or not tested | Add adversarial test prompts and inspect false positives/negatives. |
| Evaluations (12-14) | Scores exist but are not actionable | Mixed quality axes or unclear rubric definitions | Keep one score per axis and define score configs/rubrics clearly. |
| CI gating (13, 16) | Regressions pass CI or good changes fail | Thresholds mis-set or evaluator drift | Tune thresholds using baseline runs and calibrate evaluators periodically. |
| Feedback loop (16) | User feedback is disconnected from execution | `trace_id` not propagated back to frontend/workflow | Persist and return trace identifiers wherever feedback is collected. |

## Lesson checkpoints that prevent rework

- 01-04:
  - You can find your trace quickly by lesson tag.
  - You can identify span vs generation in one trace.
- 05-08:
  - You can explain where token/cost and tool error data live in the trace.
  - You can map one output issue to a specific tool/model step.
- 09-11:
  - You can explain route decisions and guardrail outcomes from trace evidence.
- 12-16:
  - You can explain which score comes from which method and why.
  - You can show the chain: trace -> score -> dataset -> experiment -> gate.

## When to use tests vs evals

- Use traditional tests for deterministic contracts:
  - Schema validity, exact routing rules, parser output, API contract checks.
- Use evals for quality judgments:
  - Helpfulness, faithfulness, compliance quality, tone, usefulness.

If in doubt, start with deterministic checks and add sampled evaluators for semantic quality.

## Operational guardrails

- Separate CI telemetry from production telemetry.
- Avoid high-cardinality tags for unbounded identifiers.
- Sample expensive evaluators first, then scale.
- Keep human annotation rubrics short and explicit.

## Escalation path for hard failures

1. Reproduce in the smallest lesson script possible.
2. Verify trace completeness (inputs, outputs, metadata, scores).
3. Compare against a known-good baseline run.
4. Escalate with trace IDs, score evidence, and exact scenario.
