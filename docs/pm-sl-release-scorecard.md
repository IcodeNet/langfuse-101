# PM/SL Release Scorecard Template

Use this template before approving prompt/model/tool changes.

## Release context

- Change name:
- Candidate version:
- Baseline version:
- Date:
- Owner:

## Quality summary

| Metric | Baseline | Candidate | Delta | Threshold | Status |
|---|---:|---:|---:|---:|---|
| Helpfulness |  |  |  |  |  |
| Faithfulness |  |  |  |  |  |
| Compliance |  |  |  |  |  |
| User feedback positive rate |  |  |  |  |  |

## Risk summary

| Risk dimension | Baseline | Candidate | Status | Notes |
|---|---|---|---|---|
| Guardrail hit rate |  |  |  |  |
| PII/compliance violations |  |  |  |  |
| Escalation-required traces |  |  |  |  |

## Cost and latency

| Metric | Baseline | Candidate | Delta | Accepted range | Status |
|---|---:|---:|---:|---:|---|
| Cost per request |  |  |  |  |  |
| P95 latency |  |  |  |  |  |
| Evaluator cost overhead |  |  |  |  |  |

## Evidence quality

- Dataset size used:
- Segment coverage checked:
- Human-reviewed sample size:
- Judge-human disagreement rate:
- Known blind spots:

## Practice in the course

| Scorecard field | Practical course example |
|---|---|
| Dataset size used | Seed `user-approved-responses` with `16-user-feedback-loop/backend/seed_dataset.py`, then inspect the dataset in Langfuse. |
| Human-reviewed sample size | Seed 20 review examples with `16-user-feedback-loop/backend/seed_calibration_traces.py`, then follow [annotation-queue-workshop.md](annotation-queue-workshop.md). |
| Judge-human disagreement rate | Run `16-user-feedback-loop/backend/judge_eval.py` and inspect the blind-spot output. |
| Candidate vs baseline quality | Run `16-user-feedback-loop/backend/experiment.py` from the [runbook experiment gate](retail-observable-agent-runbook.md#8-run-the-experiment-gate). |
| Release gate status | Use the root workflow described in [Run Repository CI Gates](retail-observable-agent-runbook.md#10-run-repository-ci-gates). |

## Decision

- Recommended action:
  - Go
  - Go with guardrails
  - Hold
  - Rollback
- Decision rationale:
- Required follow-up actions:
- Re-check date:

## Minimum approval conditions

- No critical compliance regressions.
- Quality thresholds met on key axes.
- Cost/latency within agreed range.
- Evidence quality is sufficient for risk level.
