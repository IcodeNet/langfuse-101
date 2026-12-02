# Lesson 04: Human Feedback & Score Idempotency

**Concept:** Post-hoc scoring with `score_id` prevents duplicate scores when humans review traces.

## Setup

```bash
cp ../01-single-ticket/.env .env
uv sync
```

## Running

```bash
uv run python main.py
```

Expected output:
```
[trace_id]  trace-xxx
[category]  account
[summary]   Customer unable to sign in after password reset...
[quality]   True (word count OK)
[score]     Attached score_id=trace-xxx:human-clarity-feedback, rating=0.9
[score]     Attached score_id=trace-xxx:human-clarity-feedback, rating=0.95
[done]      feedback scored & flushed.
```

In the Langfuse UI, you'll see:
- One trace with the agent root + nested LLM calls
- Two scores attached to the root trace (category, summary_quality)
- A third score "human_clarity_feedback" that was updated (not duplicated) on the second call

## Key Concepts

1. **Score Idempotency** — Use `score(id=...)` to make scoring safe.
   - First call: creates the score
   - Second call with same `id`: updates the score (no duplicate)
   - Docs: https://langfuse.com/docs/evaluation/evaluation-methods/scores-via-sdk#preventing-duplicate-scores

2. **Post-hoc Evaluation** — Scores attached after trace generation
   - Trace ID stored and used for later human review
   - Decouples generation from evaluation

## Files

- `config.py` — Langfuse + OpenAI clients
- `ticket.py` — Sample ticket
- `prompts.py` — Prompt templates
- `quality.py` — Deterministic check
- `pipeline.py` — Agent root + post-hoc scoring
- `main.py` — Entry point with manual feedback simulation
