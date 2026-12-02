# Score Type Selection

This document defines one concept: how to choose the type of a Langfuse score.

A score is a structured judgement, such as `pass`, `fail`, or `0.82`, attached to evidence. That evidence can be a trace, meaning one recorded user interaction or workflow run; an observation, meaning one step inside a trace; a dataset run item, meaning one saved example replayed in an experiment; or an experiment result, meaning the output from testing a prompt, model, tool path, or judge against saved examples. The score type determines what decisions the score can support.

## Decision Rule

Choose the type from the decision the score must support, not from the wording of the metric name.

| Type | Use when | Example | Best decision supported |
|---|---|---|---|
| Boolean | The answer is yes/no. | `risk_review_required=true` | Route or do not route. |
| Numeric | You need a threshold or trend from 0 to 1. | `faithfulness=0.82` | Compare over time or gate a release. |
| Categorical | The label determines ownership or analysis. | `compliance_category=advice_boundary` | Assign the right owner or failure class. |
| Text | A person or judge needs to explain evidence. | `compliance_reason="Personal recommendation"` | Calibrate, audit, or review. |
| Decomposed family | Verdict, category, and urgency must stay separate. | `compliance_verdict/category/severity` | Route, own, and escalate independently. |

## Practical Guidance

Use Boolean scores when a workflow needs a simple switch. Examples include `risk_review_required`, `action_confirmation_present`, or `schema_valid`.

Use Numeric scores when comparing quality across many traces or experiment runs. Examples include `faithfulness`, `grounding_to_policy`, and `tool_output_utilization`.

Use Categorical scores when the label itself is operationally meaningful. Examples include `intent_understanding=partial`, `tool_call_category=invalid_arguments`, or `compliance_severity=critical`.

Use Text scores or comments for rationale, corrected outputs, reviewer notes, and judge reasons. Text is not a good primary routing signal because it is hard to aggregate.

Use a decomposed family when a score can trigger queues, service levels, compliance review, or release blocking. A flat score may say something is bad; a decomposed family says whether it happened, what kind it was, and how urgent it is.

## Common Mistakes

| Mistake | Why it fails | Better choice |
|---|---|---|
| One overall quality score | It hides whether the issue is safety, tone, tool use, or factuality. | Separate score families. |
| Numeric score for ownership | `0.2` does not say who should act. | Add a category score. |
| Category score for release thresholds only | Categories are awkward for averages. | Add a numeric score or map verdicts deliberately. |
| Text-only review notes | Reviewers cannot filter or route reliably. | Pair text with structured scores. |

## Done Check

You have selected the right type when another person can answer:

- What does this score measure?
- What values are allowed?
- Who acts when it fails?
- Can it be trended, routed, reviewed, or gated as intended?
