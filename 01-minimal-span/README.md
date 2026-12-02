# 01 · Minimal Span

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../00a-platform-setup/).

## Concept introduced

Create one minimal span to confirm tracing works end-to-end with your Langfuse project.
Docs: [Get Started with Tracing](https://langfuse.com/docs/observability/get-started).

The smallest possible Langfuse trace.

- A **trace** is one recorded unit of work.
- A **span** is a timed step inside a trace.
- Here we just open one span, wait, and close it.

**Why it matters**
- Confirms your keys + host are wired up correctly.
- The span is the primitive everything else builds on.
- **Production debugging question:** "Did this particular block of code finish executing, or is it getting stuck indefinitely and never recording an end time?"

**Run:** `uv run python main.py`, then view the trace at http://localhost:3000.
No `source .venv/bin/activate` is required.

## Key pattern: `propagate_attributes`

The code wraps `start_observation()` in `with propagate_attributes(tags=[...])`. For now, read this as: "add the lesson tag to everything created inside this block."

```python
with propagate_attributes(tags=["01-minimal-span"]):
    span = langfuse.start_observation(...)
```

The tag `"01-minimal-span"` flows through to the trace, so you can filter all Lesson 01 traces in the Langfuse UI with a single click. All later lessons use this same pattern to add their own tag. You'll see `propagate_attributes` again in Lesson 03, where its `session_id` and `user_id` arguments are introduced directly.

The underlying implementation uses OpenTelemetry context propagation, but you do
not need to understand OpenTelemetry yet. Lesson 15 returns to this idea when
session and user metadata become production signals.

## What to look for in Langfuse

- Open the trace tagged `01-minimal-span`.
- Confirm there is one span named `01-minimal-span` with a short duration.
- Check the span input and output; this is the smallest shape every later lesson builds on.
- **Production debugging question:** "Did this particular block of code finish executing, or is it getting stuck indefinitely and never recording an end time?"

## Done checklist

- You can find one trace with the `01-minimal-span` tag.
- You can identify the trace and its single span.
- You can explain what a span is and why it is useful for debugging.

## Environment setup

- Copy `.env.example` → `.env`. This example only needs the **Langfuse** keys.
- Full guide (incl. the Azure Foundry keys later examples use): [`../docs/env-setup.md`](../docs/env-setup.md)
