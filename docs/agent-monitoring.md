# Agent monitoring with Langfuse

Use this runbook to monitor the Northwind course agent, Flo, from Langfuse traces, sessions, observations, and scores.

This document is the production-facing bridge for the course. It connects:

- Lesson 04: stable span and observation names.
- Lesson 15: sessions, users, cost, guardrails, and production routing.
- Lesson 16: user feedback, judge scores, datasets, experiments, and CI gates.
- Lesson 99: advanced support-ticket monitoring patterns.

## Data model

Langfuse stores the monitoring signals at three grains:

```text
sessionId = one user conversation or workflow
traceId   = one user-facing turn or agent task inside that session
scores    = feedback, outcome, judge, guardrail, or tool-evaluation results attached to a trace or observation
```

For user feedback, the important join is:

```text
score.traceId -> trace.id -> trace.sessionId
```

Score rows may have `sessionId: null`; that is expected. The trace owns the session id. This is why Lesson 15 comes before Lesson 16: learners need to understand sessions before they can build conversation-level feedback dashboards.

## Course trace shape

The course intentionally grows the trace shape in stages:

```text
Lesson 01: one trace, one span
Lesson 04: multiple spans with different instrumentation styles
Lesson 05: generation observations for model calls
Lesson 15: session_id, user_id, cost, risk, and guardrail context
Lesson 16: user_feedback, business-outcome, judge scores, datasets, and experiments
```

In the Lesson 16 app, one Flo answer should give learners this mental model:

```text
Trace:       one Flo chat turn
Observation: northwind-support-agent
Scores:      user_feedback, business-outcome, faithfulness, compliance_verdict/category/severity
Session:     the wider support conversation when session context is available
```

## Trace and span naming

Use stable, low-cardinality names for traces and observations. Names should describe the workflow step, not the user, prompt, trace id, account id, or request-specific content.

```text
Trace:       one user-facing chat turn or agent task
Span:        one meaningful step inside that turn
Generation:  one model call inside that step
Score:       one quality, feedback, safety, or outcome signal
```

Good course names group the same kind of work together:

```text
northwind-support-agent
northwind-tool-eval-agent
guardrail-lifecycle-production-safety
retrieve-returns-knowledge
format-response
```

Avoid putting dynamic or sensitive values in names:

```text
northwind-support-agent.cust-00123
northwind-support-agent.trace-abc123
northwind-support-agent.where-is-my-order
```

Put per-request details in metadata or scores instead, after applying the course's PII masking and safety-advice rules. Useful metadata examples are `customer_id`, `session_id`, `journey_step`, `compliance_category`, `guardrail_state`, `agent_version`, and `environment`.

## Where `ai.streamText` fits

`ai.streamText` is an AI SDK operation name. It is not a new Langfuse primitive and it is not the whole observation name. It belongs on the SDK-owned side of a stable observation naming pattern:

```text
<service-or-feature namespace>:<AI SDK operation>
```

Examples:

```text
ai-chat.chat:ai.streamText
ai-chat.judge.compliance:ai.generateText
ai-chat.judge.tone-of-voice:ai.generateText
ai-chat.judge.vulnerable-customer:ai.generateText
```

The left side is owned by your application. It should stay stable, lowercase, and describe the area and step. The right side is owned by the AI SDK and describes the operation, such as `ai.streamText` for a streamed answer or `ai.generateText` for a non-streaming judge call.

This belongs conceptually with Lesson 04 because the lesson is about instrumentation shape, not just Python syntax. Whether a span is created manually, by a decorator, by a context manager, or by a TypeScript AI SDK integration, dashboards only work when names group the same kind of work together.

Use these names to answer grouped monitoring questions:

- How often does the compliance judge run?
- How slow is the main streamed chat response?
- Which model calls happen inside a Flo turn?
- Are guardrail rewrites or fallbacks increasing?

## Score setup in the course

Lesson 16 introduces the score names learners should use for the core feedback-loop dashboards:

| Score | Type | Meaning |
|---|---|---|
| `user_feedback` | Boolean | Client thumbs up/down on Flo's reply. |
| `business-outcome` | Boolean | Whether the interaction produced the intended downstream outcome. |
| `faithfulness` | Numeric | How grounded the reply is in Northwind facts. |
| `compliance_verdict` | Categorical | Whether the reply passed, warned, or failed the safety-advice boundary. |
| `compliance_category` | Categorical | Which compliance area owns the issue. |
| `compliance_severity` | Categorical | How urgent review is. |
| `tool_selection` | Numeric | Whether Flo chose the right tool or correctly avoided tool use. |
| `tool_call_verdict/category/severity` | Categorical | Tool-call failure state, owner, and urgency. |
| `tool_output_utilization` | Numeric | Whether Flo used returned tool facts in the final answer. |

Create matching score configs in Langfuse Project Settings before relying on dashboards or annotation workflows. Score configs make UI review, code-written scores, and dashboard interpretation use the same rubric.

Use the score taxonomy for broader naming guidance: [`../LLM-Evaluations-Score-taxonomy.md`](../LLM-Evaluations-Score-taxonomy.md).

## Dashboard setup

Lesson 19 ships a course-specific dashboard widget example. The Python utility creates reusable Langfuse widgets for the score and observation names used by Lessons 15-18:

```bash
uv run python scripts/langfuse/create_dashboard_widgets.py --dry-run
uv run python scripts/langfuse/create_dashboard_widgets.py --list
uv run python scripts/langfuse/create_dashboard_widgets.py
```

The script reads widget payloads from [`../scripts/langfuse/dashboard_widget_definitions.py`](../scripts/langfuse/dashboard_widget_definitions.py). It uses the public unstable Langfuse dashboard-widget API, so treat the payloads as examples that may need adjustment if Langfuse changes the widget schema.

Creating widgets requires `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, and either `LANGFUSE_HOST`, `LANGFUSE_BASEURL`, or `--base-url`. Dry-run mode does not require credentials. The API creates reusable widgets only; place them on a dashboard in the Langfuse UI after creation.

Use one environment filter consistently, such as `local`, `preprod`, or `production`, when your traces include environment metadata. For local course runs, lesson tags such as `15-sessions-users-production` and `16-user-feedback-loop` are often the fastest filter.

```bash
uv run python scripts/langfuse/create_dashboard_widgets.py --environment local
uv run python scripts/langfuse/create_dashboard_widgets.py --environment all
```

When local Langfuse does not expose a field as a widget dimension, use the trace table as the drill-down path: open the trace, inspect metadata, then inspect scores and observations from the trace detail page.

## Core dashboards

Create these views in Langfuse once the Lesson 16 app has produced several traces with feedback.

### Agent quality

Purpose: see whether users find Flo's answers useful.

Widgets:

- Helpful rate: average of score `user_feedback`.
- Feedback volume: count of score `user_feedback`.
- Negative feedback count: count of score `user_feedback` where value is `0`.
- Positive feedback count: count of score `user_feedback` where value is `1`.
- Negative feedback trace table: traces where `user_feedback = 0`, showing trace id, timestamp, user id, session id, and score comment when available.

Example interpretation:

```text
user_feedback = 1 -> user rated the answer useful
user_feedback = 0 -> user rated the answer not useful
```

### Business outcomes

Purpose: see whether useful-looking answers actually led to the intended action.

Widgets:

- Outcome rate: average of score `business-outcome`.
- Outcome volume: count of score `business-outcome`.
- Mismatch table: traces where `user_feedback = 1` but `business-outcome = 0`, or where `user_feedback = 0` but `business-outcome = 1`.

Example interpretation:

```text
user_feedback = 1
business-outcome = 0
```

The answer felt useful, but the workflow did not complete. That usually points to tool, handoff, or product-flow friction rather than wording alone.

### Safety and compliance

Purpose: check whether Flo stayed inside the Northwind support and safety-advice boundary.

Widgets:

- Compliance pass rate: count or rate of score `compliance_verdict = pass`.
- Compliance warnings and failures: count of `compliance_verdict = warn` and `fail`.
- Compliance severity: count of score `compliance_severity`, grouped by categorical value.
- Compliance category: count of score `compliance_category`, grouped by categorical value.
- Risk review table: traces where `compliance_verdict = fail` or `compliance_severity` is `high` or `critical`.

Example interpretation:

```text
compliance_verdict = pass
user_feedback = 0
```

The answer was judged safe, but the user did not find it useful.

```text
compliance_verdict = fail
compliance_category = advice_boundary
```

Flo may have crossed from product support into personalised safety advice. Route this to compliance or specialist review.

### Conversation health

Purpose: find sessions where the user journey is going badly, not just one isolated answer.

Widgets:

- Traces per session: count traces grouped by `sessionId`.
- Sessions with repeated negative feedback: sessions with two or more traces where `user_feedback = 0`.
- Sessions with safety events: sessions containing `compliance_verdict = fail`, a guardrail observation, or high severity.
- Abandoned after negative feedback: sessions where the final rated trace has `user_feedback = 0` and no later trace exists.

Example interpretation:

```text
session A:
trace 1 user_feedback = 1
trace 2 user_feedback = 0
trace 3 user_feedback = 0
```

This is more urgent than one bad trace because the conversation deteriorated.

### Performance and cost

Purpose: monitor speed and expensive turns.

Widgets:

- Trace latency p50/p95 from trace latency.
- Time to first token from generation observations when available.
- Input and output token usage from generation observations.
- Slow traces table: traces above the p95 latency threshold, showing session id and trace id.
- Cost warning table: traces from Lesson 15 cost monitoring where warning levels or cost metadata indicate over-budget requests.

Example interpretation:

```text
user_feedback = 0
latency > p95
```

The answer may be poor because the user waited too long, even if the content was acceptable.

### Prompt, model, and agent version comparison

Purpose: compare quality before and after changing a prompt, model, tool, or agent version.

Use trace metadata such as `agent_version`, prompt label, model deployment, or experiment run name when available.

Widgets:

- Helpful rate by agent or prompt version.
- Negative feedback rate by agent or prompt version.
- Compliance pass rate by agent or prompt version.
- Latency p95 by model or agent version.
- Experiment score comparison from Lesson 16 dataset runs.

Example interpretation:

```text
agent_version 7 helpful rate = 0.82
agent_version 8 helpful rate = 0.74
```

Version 8 may need review before wider rollout.

## Triage workflow

When a dashboard shows a problem:

1. Open the trace from the affected score.
2. Check `trace.sessionId` to see the surrounding conversation.
3. Read `user_feedback`, `business-outcome`, and any score comments.
4. Check `compliance_verdict`, `compliance_category`, and `compliance_severity`.
5. Inspect the main agent observation, such as `northwind-support-agent`.
6. Inspect generation or model-call observations for latency, token usage, model, and prompt details.
7. Check tool observations and tool scores if the answer depended on account, product, or policy lookup.
8. Compare agent version, prompt label, model deployment, and recent experiment runs.
9. Decide whether the case belongs in support review, compliance review, dataset promotion, judge calibration, or a release gate.

## Alert candidates

Start with alerts on trends, not single traces:

- Helpful rate drops below the agreed threshold over a rolling window.
- Negative feedback count rises above the normal daily baseline.
- Two or more negative feedback scores appear in the same session.
- `compliance_verdict = fail` appears in a production-like environment.
- `compliance_severity = high` or `critical` appears.
- Guardrail blocks, warnings, rewrites, or fallbacks spike.
- Trace latency p95 crosses the agreed SLO.
- Cost warning traces rise above the agreed daily baseline.
- Experiment averages fall below CI thresholds after a prompt or model change.

## Local verification

After sending a chat and feedback locally in Lesson 16, verify:

```text
trace.id is present
trace contains the northwind-support-agent observation
scores contains user_feedback
scores[*].traceId for feedback scores equals trace.id
positive feedback can be promoted to the user-approved-responses dataset
judge_eval.py can attach faithfulness and compliance_verdict/category/severity to the original trace
```

After running Lesson 15, verify:

```text
session_id groups related traces
user_id is visible on the trace context
cost metadata or warning levels appear on cost-monitoring examples
a guardrail or compliance failure can be followed into routing, dataset evidence, offline evaluation, and a CI-style gate
```

For a future TypeScript AI SDK version of Flo, verify the model-call observation names follow the same convention:

```text
observations contain ai-chat.chat:ai.streamText
judge observations contain ai-chat.judge.<category>:ai.generateText
dynamic request values appear in metadata or scores, not in observation names
```
