# 05 · LLM Instrumentation

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../00a-platform-setup/).

## Concept introduced

Trace LLM calls as **generation** observations so Langfuse captures prompts, responses, token usage, and cost estimates.
Docs: [Get Started with Tracing](https://langfuse.com/docs/observability/get-started).

**Why this matters in a real agent app:** When an agent produces a bad result, you need to know exactly what prompt was sent to the LLM and what the LLM returned. Additionally, tracking token usage and cost is crucial for identifying expensive, runaway agent loops.

- `as_type="generation"` records model name, input messages, output, and token counts.
- Langfuse calculates cost estimates automatically from the model name + token counts.
- The same pattern works for any provider (Azure OpenAI, Anthropic, etc.).

**Run sequentially (incremental learning):**
```bash
uv run python 01_openai_tracing.py
uv run python 02_anthropic_tracing.py
uv run python 03_multi_model_comparison.py
```

## What to look for in Langfuse

- Filter by the `05-llm-instrumentation` tag.
- Open each **generation** and inspect provider, model, input, output, and token usage.
- In the multi-model example, compare sibling generations under one parent trace; this is the pattern for model evaluation and provider migration.
- **Production debugging question:** "Are we spending too much on GPT-4o for simple classification tasks, and how many tokens is each task consuming?"

If the direct Anthropic example fails with an SSL certificate error in a corporate network, treat that as an environment issue. The multi-model example still records the Anthropic failure as trace data while the Azure OpenAI path succeeds.

## Done checklist

- You can identify generation observations for at least two model providers.
- You can inspect token usage and explain cost estimation at a high level.
- You can compare sibling generations in the multi-model trace.

## Environment setup

- Copy `.env.example` → `.env` and fill in your keys.
- Full guide: [`../docs/env-setup.md`](../docs/env-setup.md)

Where to get the Azure Foundry model URL + key:

![Foundry model URL and key](../docs/images/foundry-keys-location.png)

## Files

| File | Concept |
|---|---|
| `01_openai_tracing.py` | Generation spans for Azure OpenAI calls |
| `02_anthropic_tracing.py` | Generation spans for Anthropic Claude calls |
| `03_multi_model_comparison.py` | Compare models under one parent trace |
