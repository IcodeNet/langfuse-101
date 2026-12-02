# 04 · Basic Tracing

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../00a-platform-setup/).

## Concept introduced

Start giving our customer support AI agent visibility into its workflows by creating traces three ways — manual SDK, decorator, and context manager.
Docs: [Get Started with Tracing](https://langfuse.com/docs/observability/get-started).

**Why this matters in a real agent app:** When a complex agent fails, you need to know exactly which step broke (e.g. data fetching vs. answer formatting). Treating the agent as a single black box is impossible to debug. Spans let you profile timing and input/outputs for every function independently.

- A **trace** is one recorded unit of work (e.g. one support ticket handled).
- A **span** is a timed step inside a trace (e.g. "fetch_customer_data").
- `start_observation()` gives you explicit control; `@observe()` wraps a function automatically;
  `start_as_current_observation()` is a safe context manager.

## Inline production pattern: stable AI SDK span names

The production monitoring runbook in [`../docs/agent-monitoring.md`](../docs/agent-monitoring.md) uses `ai.streamText` as an example of an AI SDK operation name. It is not a new Langfuse primitive. It is the operation label that appears in an observation name when an AI SDK integration records a streamed model call.

Use the same mental model from this lesson:

```text
Trace:       chat-turn
Span:        ai-chat.chat:ai.streamText
Generation:  model call details inside that step
```

The important production convention is the full observation name:

```text
<service-or-feature namespace>:<AI SDK operation>
```

For example:

```text
ai-chat.chat:ai.streamText
ai-chat.judge.compliance:ai.generateText
```

The left side is owned by your application and should stay stable, lowercase, and low-cardinality. The right side is owned by the SDK and describes the operation, such as `ai.streamText` for a streamed chat response or `ai.generateText` for a non-streaming judge call.

This belongs here because Lesson 04 teaches the shape of instrumentation, not just Python syntax. Whether a span is created manually, by a decorator, by a context manager, or by a TypeScript AI SDK integration, the same monitoring rule applies: names should group workflow steps, while request-specific values belong in metadata or scores.

**Run sequentially (incremental learning):**
```bash
uv run python 01_simple_trace.py
uv run python 02_decorator_tracing.py
uv run python 03_context_manager.py
```

## What to look for in Langfuse

- Filter by the `04-basic-tracing` tag.
- Compare the trace trees from the three files; they produce similar observability with different coding styles.
- Notice the stable names such as `support-session` and `question-1`; later AI SDK observations should follow the same low-cardinality naming rule, for example `ai-chat.chat:ai.streamText`.
- **Production debugging question:** "Which sub-step of this 5-minute agent workflow took the longest?" (The trace tree answers this instantly by showing span durations).

## Done checklist

- You can run all three scripts and find their traces.
- You can compare manual, decorator, and context-manager instrumentation styles.
- You can explain why the telemetry shape is similar even when code style differs.
- You can explain why `ai.streamText` is an SDK operation name inside a stable observation name, not a place to put user, prompt, or trace-specific values.

## Environment setup

- Copy `.env.example` → `.env`. This module only needs the **Langfuse** keys.
- Full guide: [`../docs/env-setup.md`](../docs/env-setup.md)

## Files

| File | Concept |
|---|---|
| `01_simple_trace.py` | Manual `start_observation` / `update` / `end` |
| `02_decorator_tracing.py` | `@observe` decorator for automatic nesting |
| `03_context_manager.py` | `start_as_current_observation` context manager |
