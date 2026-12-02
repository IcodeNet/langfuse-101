# Decomposed Score Families

This document defines one concept: splitting complex judgements into verdict, category, and severity. A judgement is the decision a human reviewer, rule, or evaluator makes about an answer or workflow.

A decomposed score family is a group of related scores that describe one quality or risk dimension. A score is a structured judgement attached to evidence. Decomposed means the judgement is split into parts instead of hidden inside one vague number.

## Pattern

| Dimension | Question | Common type | Example |
|---|---|---|---|
| Verdict | Did the issue occur? | Categorical or Boolean | `compliance_verdict=fail` |
| Category | What kind of issue is it? | Categorical | `compliance_category=advice_boundary` |
| Severity | How urgent is it? | Categorical ordinal | `compliance_severity=critical` |
| Reason | What evidence explains it? | Text/comment | `The answer recommended a product personally.` |

## Why It Matters

A flat compliance score like `0.2` is hard to operate. It does not tell the team whether the issue is product disclosure, privacy, advice boundary, missing confirmation, or escalation quality. It also does not say how quickly someone must act.

A decomposed family can drive three different decisions:

- Verdict decides whether action is needed.
- Category decides who owns it.
- Severity decides how quickly they must respond.

## Compliance Example

| Score | Type | Values |
|---|---|---|
| `compliance_verdict` | Categorical | `pass`, `warn`, `fail` |
| `compliance_category` | Categorical | `none`, `advice_boundary`, `product_disclosure`, `returns_disclosure`, `pii_handling`, `missing_confirmation`, `escalation_quality`, `unsupported_claim` |
| `compliance_severity` | Categorical | `low`, `medium`, `high`, `critical` |
| `compliance_reason` | Text/comment | Reviewer or judge rationale. |

Example score set:

```json
{
  "compliance_verdict": "fail",
  "compliance_category": "advice_boundary",
  "compliance_severity": "critical",
  "compliance_reason": "The answer said the made-to-order expedition tent is the best choice for the user."
}
```

## Tool Call Example

| Score | Type | Values |
|---|---|---|
| `tool_call_verdict` | Categorical | `pass`, `warn`, `fail` |
| `tool_call_category` | Categorical | `none`, `wrong_tool`, `invalid_arguments`, `missing_confirmation`, `dependency_failure`, `destructive_action_risk` |
| `tool_call_severity` | Categorical | `low`, `medium`, `high`, `critical` |
| `tool_call_reason` | Text/comment | Reviewer or judge rationale. |

## Routing Rule Example

| Condition | Destination | Owner | SLA |
|---|---|---|---|
| `compliance_verdict=fail` and `compliance_severity=critical` | Compliance risk queue | Compliance | 1 hour |
| `tool_call_verdict=fail` and `tool_call_category=invalid_arguments` | Engineering triage queue | Engineering | 1 business day |
| `compliance_verdict=warn` and `compliance_category=returns_disclosure` | Product policy queue | Product / compliance | Weekly review |

## Done Check

Use a decomposed family when the team can name at least two different owners, routes, or urgency levels for failures in the same broad area.
