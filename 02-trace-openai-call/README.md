# 02 · Trace an OpenAI Call

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../00a-platform-setup/).

## Concept introduced

Trace a model generation with input, output, and usage so you can inspect LLM behavior in Langfuse.
Docs: [Get Started with Tracing](https://langfuse.com/docs/observability/get-started).

Wrap a single LLM call so Langfuse records it.

- The LLM call is traced as a **generation** (a span aware of model + tokens).
- We capture the input messages, the output, and token usage.
- Uses Azure OpenAI through an OpenAI-compatible endpoint.

**Why it matters**
- Generations are how you see prompts, responses, latency and cost.
- This is the core pattern every real app repeats.

**Run:** `uv run python main.py`.
No `source .venv/bin/activate` is required.

## Observation type taxonomy

Every observation you open with `start_observation()` has an `as_type`. The type tells Langfuse how to render and categorise the step in the UI. In this lesson you only need two types:

| `as_type` | When to use |
|---|---|
| `"span"` | Any generic unit of work, such as the outer request wrapper. |
| `"generation"` | An LLM call with model name, prompt, response, token counts, and cost. |

Later lessons add the other observation types when they become useful:

| `as_type` | Icon | When to use |
|---|---|---|
| `"agent"` | robot | The top-level entry point for an agent workflow |
| `"tool"` | wrench | A deterministic function call made by the agent (search, API, DB) |
| `"guardrail"` | shield | A safety or compliance check on input or output |

You will meet `"tool"` in Lesson 08, `"agent"` in Lessons 09-10, and `"guardrail"` in Lesson 11 and Lesson 15.

## What to look for in Langfuse

- Filter by the `02-trace-openai-call` tag.
- Expand the parent span and find the child **generation** observation.
- Inspect the recorded messages, model name, token usage, latency, and output; these are the fields you need when debugging real LLM behavior.
- **Production debugging question:** "Are we sending the correct system prompt to the LLM, or is an upstream bug truncating our messages before they reach the model?"

## Done checklist

- You can locate the `generation` observation under the parent span.
- You can explain why this step is a `generation` and not a generic span.
- You can point to model, input, output, and token fields in Langfuse.

## Environment setup

- Copy `.env.example` → `.env` and fill in your keys.
- Full guide: [`../docs/env-setup.md`](../docs/env-setup.md)

Where to get the Azure Foundry model URL + key:

![Foundry model URL and key](../docs/images/foundry-keys-location.png)
