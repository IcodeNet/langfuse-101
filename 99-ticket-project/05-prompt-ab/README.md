# Lesson 05: Prompt A/B Testing

**Concept:** Compare two prompt variants side-by-side in Langfuse using metadata.

## Setup

```bash
cp ../01-single-ticket/.env .env
uv sync
```

## Running

```bash
uv run python main.py
```

Expected output shows both variants running.

## Key Concepts

1. **Prompt Variants** — Define multiple versions (A, B, C, etc.)
   - Variant A: Simple, concise
   - Variant B: Detailed, explicit instructions

2. **Experiment Grouping** — Both runs captured in same trace family
   - Metadata tracks which variant was used
   - In Langfuse UI: filter by `prompt_variant` to compare

3. **Comparison** — Look at output quality, cost, latency for each variant
   - Docs: https://langfuse.com/docs/prompt-management/get-started

## Files

- `config.py` — Clients
- `prompts.py` — Both prompt variants (A and B)
- `pipeline.py` — Run task with selected variant
- `main.py` — Execute both variants sequentially
