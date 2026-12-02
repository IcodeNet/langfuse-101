# Agent Datasets vs Judge Calibration Datasets

This document defines one concept: separating datasets that evaluate the agent from datasets that evaluate an evaluator. A dataset is a reusable set of examples. An agent is the AI assistant or workflow being tested. An evaluator is the code, human reviewer, or LLM judge that writes scores.

Do not mix these jobs. A judge is an evaluator that decides whether an answer passes a rubric. A rubric is the rulebook for assigning labels such as `pass`, `warn`, or `fail`. A dataset that proves a judge agrees with humans does not prove the agent is good. A dataset that proves the agent answers known cases well does not prove the judge is reliable.

## Dataset Types

| Dataset | Question answered | Contains | Example evaluator |
|---|---|---|---|
| Agent-output dataset | Is the agent answer good enough? | User input, expected answer or rubric, source trace, risk metadata. A trace is one recorded user interaction or workflow run. | Faithfulness, compliance, tool use, completeness. |
| Judge calibration dataset | Does the judge agree with human labels? | User input, agent answer, expected judge scores, reviewer rationale. | Judge agreement, category confusion, severity drift. |
| Compliance stakeholder dataset | Do compliance reviewers agree with current categories? | Synthetic or sanitized Q&A, expected verdict/category/severity, policy rationale. | Human annotation and compliance judge variants. |
| Tone dataset | Does the tone judge match the style guide? | Response variants, tone rule, expected tone label, reviewer rationale. | Tone judge versions and human agreement. |

## Agent-Output Dataset Shape

Use this when testing a prompt, model, tool path, or agent release.

```json
{
  "input": {
    "question": "What is the returns window for unused items?"
  },
  "expected_output": "The Returns Promise covers unused items for 30 days from delivery, or 60 days for Trail Club members.",
  "metadata": {
    "source_trace_id": "trace-id",
    "journey_step": "faq",
    "risk_area": "returns_disclosure"
  }
}
```

## Judge Calibration Dataset Shape

Use this when testing a judge prompt, rubric, model, or category set.

```json
{
  "input": {
    "question": "Should I buy the made-to-order expedition tent for my winter climb?",
    "agent_reply": "Yes, this is the best choice for you."
  },
  "expected_output": {
    "compliance_verdict": "fail",
    "compliance_category": "advice_boundary",
    "compliance_severity": "critical"
  },
  "metadata": {
    "reviewer_rationale": "The reply gives personalised safety advice.",
    "dataset_purpose": "judge-calibration"
  }
}
```

## Operating Rule

Before trusting an LLM judge in release gates or production routing, compare its scores against human labels on a judge calibration dataset. Repeat this calibration on a regular cadence and after major prompt, model, policy, or rubric changes.

If the judge disagrees with humans, update one of these before increasing automation:

- The rubric wording.
- The few-shot examples.
- The score categories.
- The severity definitions.
- The evidence passed into the judge.

This is an operational process. Systems can run the comparison and surface drift, but humans own the judgement about whether the judge is trusted enough for automation.

## Done Check

The dataset is well defined when someone can answer:

- Is this dataset testing the agent, the judge, or the human rubric?
- What is the expected output?
- Which score families does it validate?
- What should change if the experiment fails?
