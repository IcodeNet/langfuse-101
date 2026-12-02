# 14b · Correlation, Tags & Metadata

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../00a-platform-setup/).

## Concept introduced

Design the context contract that makes Langfuse traces findable, groupable, and useful for production operations.

Docs:
- [Langfuse metadata](https://langfuse.com/docs/tracing-features/metadata)
- [Langfuse sessions](https://langfuse.com/docs/tracing-features/sessions)
- [Langfuse user tracking](https://langfuse.com/docs/tracing-features/users)
- [Langfuse tags](https://langfuse.com/docs/tracing-features/tags)
- [OpenTelemetry traces and attributes](https://opentelemetry.io/docs/concepts/signals/traces/)

Lesson 03 introduced `trace_id`, `session_id`, `user_id`, and tags as propagation mechanics. Lesson 14 showed how traces become evaluation evidence. This bridge lesson turns those pieces into a deliberate design pattern before Lesson 15 uses them for sessions, costs, guardrails, and production routing.

## Correlation benefits by lesson

Correlation is valuable because it turns one trace into a doorway to the next useful action:

| Field or pattern | Immediate benefit | Where it pays off later |
|---|---|---|
| `session_id` | Replays the whole user journey instead of debugging isolated turns. | Lesson 15 session tracking, Lesson 16 feedback triage, Lesson 19 conversation-health widgets |
| `user_id` | Groups usage, cost, feedback, and repeated issues by customer or account. | Lesson 15 user/cost analysis, Lesson 16 support review, Lesson 19 user-impact dashboards |
| `trace_id` | Gives the frontend or reviewer the exact execution to score after the response is shown. | Lesson 14 post-hoc feedback, Lesson 16 user feedback scores, dataset promotion |
| `request_id` | Connects Langfuse evidence back to application logs, tickets, and support incidents. | Lesson 15 alert follow-up, Lesson 18 deployed chat release triage |
| `source_trace_id` | Preserves provenance when a trace becomes a dataset item, review case, or regression example. | Lesson 16 approved examples, Lesson 17 benchmark runs, `99-ticket-project` dataset workflows |
| Stable tags | Finds all examples for a lesson, workflow, canary, or review mode without remembering trace names. | Lesson 14b filtering, Lesson 19 dashboard drill-downs |
| Stable metadata | Lets dashboards and queues filter by environment, version, journey step, risk, policy area, or owner. | Lesson 15 guardrail routing, Lesson 16 review queues, Lesson 19 widgets |

Without correlation, a bad answer is just one bad answer. With correlation, it becomes a session to replay, a user impact to measure, a trace to score, a dataset candidate to preserve, and a dashboard trend to monitor.

## Business benefit

Correlation turns individual AI interactions into connected business evidence.

Plain-language version: correlation is how a team moves from "something went wrong somewhere in the AI app" to "this exact customer, in this exact session, saw this exact answer, from this exact prompt/model/agent version, and here is what we should do next."

That matters because AI failures are rarely useful as isolated screenshots. A user may complain about one answer, but the business needs to know the wider shape:

- Did this affect one turn, the whole session, or many users?
- Did it happen in production or only in a test/canary flow?
- Did it start after a prompt, model, tool, or guardrail change?
- Is it a low-risk quality issue, a high-risk compliance issue, or a costly workflow issue?
- Should the trace become a support case, review item, dashboard signal, dataset item, or release gate?

Correlation provides the linking fields that make those questions answerable. `session_id` links the whole conversation. `user_id` links the affected customer or account. `trace_id` points to the exact execution. `request_id` connects Langfuse to application logs or support tickets. `source_trace_id` keeps provenance when a real production example becomes review or regression evidence. Tags and metadata then make the same evidence easy to filter, route, and monitor.

In the Northwind/Flo course story, imagine a client says: "Flo gave me confusing guidance about the returns window." Without correlation, the team only has a complaint. With correlation, the team can replay the session, inspect the exact trace, see which policy snippet was retrieved, check whether the compliance review span fired, identify the prompt label and agent version, attach feedback to the trace, and decide whether the example should become a dataset item for future release checks.

The practical business benefits are:

| Benefit | What correlation makes possible |
|---|---|
| Faster support and incident response | A support analyst can move from a complaint to the exact `user_id`, `session_id`, traces, guardrail decisions, and request metadata instead of searching isolated logs. |
| Better prioritization | Product and delivery leads can separate one low-risk demo issue from a repeated problem affecting a high-value segment, regulated journey, or production release. |
| Measurable quality improvement | Scores and feedback can be tied back to the exact trace, prompt label, model, agent version, customer segment, and journey step that produced the outcome. |
| Safer releases and rollback | Teams can compare quality, cost, latency, and risk before and after a prompt, model, or agent change, then roll back with evidence when needed. |
| Reusable institutional learning | A production failure can become a reviewed example, dataset item, evaluator calibration case, dashboard signal, and release gate because its source trace remains linked. |

In business terms, correlation changes the question from "did the AI produce a bad answer?" to "which customers were affected, what operational process should respond, and what evidence protects the next release?" That is the business value: faster response, clearer ownership, safer releases, and fewer repeated mistakes.

## The operating distinction

| Concept | Use it for | Course examples |
|---|---|---|
| Correlation | Connect related work across traces, users, sessions, datasets, reviews, and releases. | `trace_id`, `session_id`, `user_id`, `request_id`, `source_trace_id`, `experiment_run_id` |
| Tags | Coarse, low-cardinality buckets you will click and filter often. | `14b-correlation-tags-metadata`, `production-shape`, `guardrail-review`, `canary` |
| Metadata | Stable structured context for filtering, routing, dashboards, and reproducibility. | `environment`, `agent_version`, `journey_step`, `policy_area`, `risk_level`, `prompt_label` |
| Scores | Judgments about quality, safety, business outcomes, or tool behavior. | `user_feedback`, `faithfulness`, `compliance_verdict`, `business-outcome` |
| Observations / events | Work that happened and has timing, input, output, level, or a meaningful timestamp. | model calls, retrieval, tool calls, guardrails, alerts |

Rule of thumb:

```text
Correlation answers: what belongs together?
Tags answer: what bucket is this in?
Metadata answers: what context makes this trace useful?
Scores answer: how did this perform?
Observations answer: what happened, when, and with what evidence?
```

## Best-practice guardrails

- Prefer Langfuse first-class fields for first-class grouping: use `session_id` for multi-turn journeys and `user_id` for user-level usage, cost, and feedback analysis.
- Keep tags few, stable, and low-cardinality. Good tags are lesson names, workflows, environments, and demo modes. Bad tags are raw user names, one-off UUIDs, or freeform error messages.
- Keep metadata keys stable across lessons and services. Dashboards and review queues break when one script writes `agentVersion` and another writes `agent_version`.
- Use metadata for short, filterable context. Do not store secrets, raw PII, complete prompts, full documents, or huge payloads in metadata.
- Put request-specific long text in trace input/output or observation input/output, not in tags or metadata.
- Use scores for judgments. `risk_level="high"` can route a trace, but `compliance_verdict="fail"` belongs as a score when it represents an evaluation result.
- Add shared context early with `propagate_attributes()` so nested observations inherit the same session, user, tags, and metadata.

## Run the lesson

```bash
uv sync
cp .env.example .env
uv run python main.py
```

The script creates three traces in one session:

1. An intake turn with shared correlation, tags, and trace-level metadata.
2. A policy-check turn with observation-specific metadata for retrieval and guardrail review.
3. A follow-up turn that records the source trace ID from the first turn, showing how later review or dataset promotion can point back to original evidence.

## What to look for in Langfuse

- Filter by the `14b-correlation-tags-metadata` tag.
- Open the session view for the printed `session_id` and confirm all three traces belong to one journey.
- Filter by `user_id` to see user-level correlation.
- Inspect trace metadata such as `environment`, `agent_version`, `journey_step`, `request_id`, and `risk_level`.
- Inspect child observations and compare shared metadata with observation-specific metadata such as `retrieval_source`, `policy_area`, and `review_reason`.
- Use the printed trace IDs to explain which field should be stored by a frontend before it later writes user feedback or promotes a dataset item.
- Use the printed benefit map to name the next course lesson that reuses each field.

## Why this matters for later lessons

Lesson 15 depends on correlation and metadata to make sessions, cost budgets, and guardrail alerting operational. Lesson 16 depends on the same contract to promote reviewed traces into datasets and experiments. Lesson 19 depends on stable tags and metadata so dashboards can filter by environment, version, risk, and journey step instead of relying on one-off trace names.

## Files

| File | Concept |
|---|---|
| `main.py` | Creates correlated traces with session/user propagation, stable tags, and filterable metadata |

## Done checklist

- You can explain the difference between correlation, tags, metadata, scores, and observations.
- You can show one session containing multiple traces in Langfuse.
- You can identify which fields are safe dashboard filters and which should stay in trace input/output.
- You can explain why tags should be low-cardinality.
- You can explain how Lesson 15 and Lesson 19 reuse the contract from this lesson.
