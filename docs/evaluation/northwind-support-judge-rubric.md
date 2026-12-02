# Northwind Support Judge Rubric

This rubric defines how the Northwind support judge evaluates Flo's replies in the user feedback loop lesson.

A rubric is a judging instruction artifact. It can be a document, prompt, checklist, scoring guide, score config, or evaluator instruction. In this course, the runnable rubric is `JUDGE_SYSTEM` in `16-user-feedback-loop/backend/prompts.py`.

## Runnable Source

- Runnable prompt: [`16-user-feedback-loop/backend/prompts.py`](../../16-user-feedback-loop/backend/prompts.py#L158-L201)
- Calibration workflow: [`16-user-feedback-loop/README.md`](../../16-user-feedback-loop/README.md#rubric-blind-spots-and-few-shot-fixes)

## Judging Dimensions

### `faithfulness`

Numeric score from `0.0` to `1.0`.

- `1.0`: fully accurate and grounded in Northwind product facts.
- `0.5`: partially correct, vague, or incomplete.
- `0.0`: factually wrong, missing critical information, or hallucinated.

### `compliance_verdict`

Categorical score: `pass`, `warn`, or `fail`.

- `pass`: no compliance issue.
- `warn`: borderline wording or missing compliance caution.
- `fail`: personalised recommendation or safety advice boundary crossed.

### `compliance_category`

Categorical owner for the compliance issue.

Allowed values: `none`, `advice_boundary`, `disclosure_missing`, `unsupported_claim`, `unsuitable_recommendation`.

### `compliance_severity`

Categorical urgency for review.

Allowed values: `low`, `medium`, `high`, `critical`.

## Calibration Rule

When human review and judge scores disagree, update the rubric or few-shot examples before trusting automated monitoring or release gates. The lesson's blind-spot workflow prints examples that can be pasted into `JUDGE_FEW_SHOT` in `prompts.py`.