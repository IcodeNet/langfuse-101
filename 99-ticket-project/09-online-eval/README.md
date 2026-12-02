# Lesson 09: Online Evaluation

**Concept:** Score live traces asynchronously, decoupling generation from evaluation.

This lesson uses an evaluator (offline guardrail): it checks traces after the user-facing generation has finished. It can route review work, detect regressions, and feed dashboards, but it does not protect the current interaction the way an evaluator (online guardrail) in lesson 11 does.

Docs: https://langfuse.com/docs/evaluation/evaluation-methods/scores-via-sdk

## Key Pattern

1. **Generation** — Traces created in real-time (lessons 01–05)
2. **Async Evaluation** — Later, fetch traces and score them with an evaluator (offline guardrail)
3. **Benefits** — Doesn't block user; can use slow evaluators

The runnable example is a scaffold for the orchestration shape. A production version should replace the demo trace lookup with real sampled traces, queue items, or Langfuse API queries.

## Running

```bash
cp ../01-single-ticket/.env .env && uv sync && uv run python main.py
```
