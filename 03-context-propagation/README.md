# 03 · Context Propagation

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../00a-platform-setup/).

## Concept introduced

Use `propagate_attributes()` to attach shared context to multiple traces without passing the same metadata into every span by hand.

Lessons 01 and 02 showed one trace at a time. Real applications need a little more structure:

- A `tag` makes lesson traffic easy to filter.
- A `user_id` links traces to the same person or account.
- A `session_id` links multiple traces into one conversation or workflow.
- A `trace_id` is the exact execution ID you can hand to a UI, support tool, or feedback endpoint.

**Why it matters**

- Context is the bridge between one isolated trace and a user journey.
- Feedback, support review, and production debugging all need stable IDs.
- Later lessons reuse this same pattern for tools, agents, scores, sessions, and capstones.

**Run:** `uv run python main.py`, then view traces and sessions at http://localhost:3000.
No `source .venv/bin/activate` is required.

## What this script does

The script simulates two Northwind support turns from the same user. Each turn creates its own trace, but both traces share the same `session_id` and `user_id`.

```text
user_id=cust-demo-03
session_id=session-...
  trace 1: question about the returns window
  trace 2: follow-up about delivery options
```

This is deliberately smaller than the production session lesson. Here the goal is only to understand how context flows.

## Key pattern: shared context around each trace

```python
with propagate_attributes(
    session_id=session_id,
    user_id=user_id,
    tags=["03-context-propagation"],
):
    span = langfuse.start_observation(...)
```

Everything created inside the block receives the shared attributes. The returned span also exposes `trace_id`, which is the value a frontend would store when it wants to attach feedback to this exact response later.

## What to look for in Langfuse

- Filter by the `03-context-propagation` tag.
- Confirm two traces appear.
- Open each trace and confirm the same `session_id` and `user_id` are present.
- Open the Sessions view and find the printed session ID.
- Notice that each turn has a different `trace_id`; trace IDs identify executions, while session IDs group executions.

**Production debugging question:** "This customer says the second answer contradicted the first. Which traces belong to the same session, and what exact output did each trace produce?"

## Done checklist

- You can show two traces with the same `session_id` and `user_id`.
- You can explain the difference between `trace_id` and `session_id`.
- You can identify how this context enables later feedback and support workflows.

## Environment setup

- Copy `.env.example` -> `.env`. This example only needs the Langfuse keys.
- Full guide: [`../docs/env-setup.md`](../docs/env-setup.md)

## Bridge to Lesson 04

Lesson 04 returns to tracing style. Now that context propagation is explicit, you can compare manual spans, decorators, and context managers without losing sight of the metadata that makes traces useful across a real workflow.