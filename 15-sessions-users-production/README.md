# 15 · Sessions, Users & Production

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../00a-platform-setup/).

## Concept introduced

Patterns for running Langfuse in production: multi-turn session tracking, per-query cost budgets, guardrail-triggered alerting, and the full guardrail lifecycle from live block to release gate.
Docs: [Get Started with Tracing](https://langfuse.com/docs/observability/get-started).

Decision aid: [Evaluation Decision Tree](../docs/evaluation-decision-tree.md).
Troubleshooting aid: [Common Mistakes and Recovery Guide](../docs/common-mistakes.md).
Monitoring runbook: [Agent monitoring with Langfuse](../docs/agent-monitoring.md).
Dashboard widget lesson: [Dashboards & Widgets](../19-dashboard-widgets/).
Context-design bridge: [Correlation, Tags & Metadata](../14b-correlation-tags-metadata/).

**Why this matters in a real agent app:** A single trace shows one request. In production, users have multi-turn conversations (sessions), consume API budget over time (costs), and encounter toxic inputs that must be blocked and alerted (guardrails). Tying these concepts to users and sessions is essential for billing, security, and usage analytics.

- `session_id` + `propagate_attributes()` link all turns in a conversation.
- `cost_details` and `level` implement cost-budget enforcement in traces.
- `as_type="guardrail"` records safety decisions; `level="ERROR"` flags them for alerts.
- `04_guardrail_lifecycle.py` follows one blocked response into risk routing, sanitized dataset evidence, an offline evaluator, and a CI-style gate.

Lesson 03 introduced `trace_id`, `session_id`, and `user_id` as a small context
propagation pattern. Lesson 14b turns correlation, tags, and metadata into a
stable context contract. This lesson makes that contract operational: sessions
become the unit for support review, cost analysis, guardrail routing, and later
feedback loops.

These production signals become routing metadata in Lesson 16. A feedback loop is
more useful when user scores can be grouped by session, user, cost level, and
risk state.

The monitoring runbook turns the same fields into dashboard questions. The key
join is `score.traceId -> trace.id -> trace.sessionId`: feedback and judge
scores attach to a trace, and the trace owns the session. That is why this
lesson comes before the full feedback-loop app. Learners first need to see how
one trace belongs to one user journey before dashboards can answer questions
like "which sessions have repeated negative feedback?", "did a guardrail
fallback spike?", or "did the new agent version make helpfulness worse?".

| Signal | Where it appears here | What it enables in Lesson 16 |
|---|---|---|
| `session_id` / `user_id` | Trace metadata | Group feedback by user journey instead of isolated turns. |
| `cost_details` / warning level | Trace cost metadata | Route expensive failures into review or cost gates. |
| `guardrail` observation / `ERROR` level | Safety trace step | Separate low-quality answers from blocked or risky answers. |
| stable observation names | Trace tree | Group model calls such as `ai-chat.chat:ai.streamText` without leaking request-specific values. |

**Run sequentially (incremental learning):**
```bash
uv run python 01_session_tracking.py
uv run python 02_cost_monitoring.py
uv run python 03_alerting.py
uv run python 04_guardrail_lifecycle.py
```

## What to look for in Langfuse

- Filter by the `15-sessions-users-production` tag.
- In session tracking, group traces by `session_id` and `user_id` to inspect a multi-turn journey.
- In cost monitoring, look for cost metadata and warning levels when a request exceeds budget.
- In alerting, inspect the guardrail observation and `ERROR` level; this is the signal production alerting would consume.
- In the lifecycle exercise, follow the trace named `guardrail-lifecycle-production-safety`: draft generation -> online guardrail -> risk-review routing -> sanitized dataset candidate -> offline policy evaluator -> CI release gate.
- Use the monitoring runbook lens: open the trace, check its `session_id`, inspect scores and guardrail outcomes, then compare latency/cost and version metadata.
- After running Lesson 16, use Lesson 19 to create reusable widgets for the same production signals.
- **Production debugging question:** "User `user-88` complained their session was disconnected. Show me the full timeline of their `session-44` to see which guardrail fired and killed it."

## Environment setup

- Copy `.env.example` → `.env` and fill in your keys.
- Full guide: [`../docs/env-setup.md`](../docs/env-setup.md)

Where to get the Azure Foundry model URL + key:

![Foundry model URL and key](../docs/images/foundry-keys-location.png)

## Files

| File | Concept |
|---|---|
| `01_session_tracking.py` | `session_id` / `user_id` across multi-turn conversations |
| `02_cost_monitoring.py` | `cost_details`, `level` for per-query cost budgets |
| `03_alerting.py` | `as_type="guardrail"`, `level="ERROR"` for blocked responses |
| `04_guardrail_lifecycle.py` | End-to-end guardrail lifecycle: online block, Langfuse evidence, risk routing, sanitized dataset candidate, offline evaluator, and CI-style gate |

## Bridge to Lesson 16

Lesson 16 turns these production signals into operating decisions: which traces
need support review, which examples should become datasets, which evaluator
scores should block CI, and which sessions/users are most affected by a change.

For the end-to-end safety path, run `04_guardrail_lifecycle.py` and use the [Guardrail Lifecycle Exercise](../docs/guardrail-lifecycle-exercise.md). Together they show how a blocked response becomes Langfuse evidence, an alert/risk-review signal, a sanitized dataset item, and an offline release gate.

## Done checklist

- You can show multiple traces linked by one `session_id` and explain the user journey.
- You can explain how cost metadata changes operational routing decisions.
- You can identify guardrail-triggered traces and distinguish them from low-quality-but-allowed answers.
- You can follow one blocked response from online guardrail decision to offline release gate.
- You can explain how these production signals are reused in lesson 16 feedback routing.
- You can explain how the agent monitoring dashboards join scores to traces and sessions, and where Lesson 19 automates reusable widgets.
