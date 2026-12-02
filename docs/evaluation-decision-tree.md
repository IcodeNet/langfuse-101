# Evaluation Decision Tree

Use this guide when deciding how to evaluate an AI behavior in this course or your own app.

## Goal

Pick the cheapest reliable check for each failure mode:

- Traditional test for exact, deterministic contracts.
- Deterministic evaluator (offline guardrail) for repeatable quality bars in CI.
- Human annotation for nuanced judgments or policy edge cases.
- LLM judge for semantic quality dimensions where exact matching is not possible.
- Evaluator (online guardrail) when a policy check must allow, warn, block, rewrite, or route before the user relies on the answer.

## 1) Start here

Ask this first:

1. Is there exactly one correct answer or schema?
2. Is failure immediately user-harmful and must be blocked now?
3. Is this a quality judgment where multiple answers may be acceptable?
4. Do we need a release gate across a dataset?

## 2) Decision flow

```text
failure mode
  -> exact contract? (json/schema/routing/tool args)
      -> yes: traditional test + deterministic evaluator (if run-level trend needed)
      -> no:
         -> live safety/compliance risk?
           -> yes: evaluator (online guardrail) in serving path (+ score outcome for audit)
             -> no:
                -> need nuanced quality judgment?
                    -> yes: human annotation and/or calibrated LLM judge
              -> no: deterministic rule-based evaluator (offline guardrail if it gates release or review)
```

## 3) Method matrix

| Method | Best for | Cost | Confidence | Speed | Typical lesson anchors |
|---|---|---:|---:|---:|---|
| Traditional tests | Exact contracts, parser/schema/tool behavior | Low | High (for deterministic logic) | Fast | 13 |
| Deterministic evaluators (offline guardrail) | Stable CI quality bars over datasets, experiments, or sampled traces | Low | Medium-High | Fast | 13, 14, 16 |
| Human annotation | Nuanced quality, policy interpretation, ambiguous intent | High | High (if rubric quality is good) | Slow | 14, 16, [annotation queue workshop](annotation-queue-workshop.md) |
| LLM-as-judge | Semantic quality dimensions (helpfulness, faithfulness, tone) | Medium | Medium (needs calibration) | Medium | 12, 14, 16 |
| Evaluators (online guardrail) | Real-time safety/compliance blocking/routing | Medium | Medium-High (for explicit policy checks) | Fast-Medium | 11, 15, 16 |

## 4) Live Guardrails vs Offline Guardrails

Use the word guardrail only after naming where the evaluator runs:

| Need | Term to use | Start here |
|---|---|---|
| Stop unsafe or non-compliant output before the user sees it | Evaluator (online guardrail) | [11 · Hierarchical Guardrails](../11-hierarchical-guardrails/) |
| Record guardrail decisions and route risky production traces | Evaluator (online guardrail) plus production metadata | [15 · Sessions, Users & Production](../15-sessions-users-production/) |
| Fail a prompt, model, or tool change before release | Evaluator (offline guardrail) | [13 · CI Validation & Gating](../13-ci-validation-gating/) and [16 · User Feedback Loop](../16-user-feedback-loop/) |
| Re-score datasets, experiment outputs, or sampled traces for regressions | Evaluator (offline guardrail) | [14 · Evaluation](../14-evaluation/) and [16 · User Feedback Loop](../16-user-feedback-loop/) |

Online guardrails protect the current interaction. Offline guardrails protect future releases and operations by checking representative evidence after generation.

To practice the full path, run the [Guardrail Lifecycle Exercise](guardrail-lifecycle-exercise.md): live block -> Langfuse evidence -> production alert/risk queue -> dataset -> offline evaluator -> CI gate.

## 5) Recommended combinations

- Release gating baseline:
  - Traditional tests + deterministic evaluators (offline guardrail).
- Product quality monitoring:
  - User feedback scores + sampled LLM judges.
- Regulated/safety surfaces:
  - Evaluators (online guardrail) + post-hoc annotation queue + periodic judge calibration + evaluator (offline guardrail) release checks.

## 6) Calibration rules (do not skip)

For LLM judges and annotation programs:

1. Keep one evaluator per quality axis.
2. Compare judge scores vs human scores on the same trace sample.
3. Track disagreement rate and investigate drift.
4. Use deterministic fallbacks for hard constraints.
5. Gate releases on calibrated metrics only.

Practice this with the [Annotation Queue Workshop](annotation-queue-workshop.md): it seeds 20 calibration traces, walks reviewers through queue labelling, and shows a rubric update from disagreement.

## 7) Anti-patterns

- Replacing deterministic tests with LLM judges.
- Running expensive judges on 100% of successful traffic by default.
- Using one combined mega-score for all quality axes. Decompose judgments into verdict + category + severity so routing, SLA, and escalation can each key off the right dimension. See the [Score Decomposition Pattern](../LLM-Evaluations-Score-taxonomy.md#score-decomposition-pattern).
- Saying "guardrail" without naming whether the evaluator is an online guardrail or offline guardrail.
- Shipping evaluator updates without evaluator regression checks.

## 8) Course mapping

- Lesson 11: Evaluators (online guardrail) in the serving path.
- Lesson 12: Score primitive and first judge pattern.
- Lesson 13: Deterministic evaluator (offline guardrail) CI gate mechanics.
- Lesson 14: Inline vs post-hoc vs batch methods, including offline guardrail placement.
- Lesson 15: Production metadata routing (session, user, cost, online guardrail state).
- Lesson 16: End-to-end feedback loop and experiment gating.

## 9) Quick checklist before you choose

- Failure mode is clearly named.
- Chosen method matches risk and determinism.
- Cost of method is acceptable at expected volume.
- Verification path exists (tests, calibration, drift checks).
- Routing/ownership is clear when failures occur.
