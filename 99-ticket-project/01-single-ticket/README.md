# Lesson 01 — Single Ticket: Foundations

**New in this lesson:** everything.
This is the baseline — a single ticket processed through a fully-instrumented
pipeline.  Every subsequent lesson adds one concept on top of what you learn here.

## Trace tree

```
ticket-processing                    (root span — one per ticket)
├── classify-ticket                  (span — the classification step)
│   └── ticket-classification        (generation — LLM call, category label)
├── summarize-ticket                 (span — the summarization step)
│   └── ticket-summary               (generation — LLM call, one-sentence summary)
└── rule-based-quality-check         (span — deterministic, no LLM)
     → summary_quality score         (BOOLEAN, attached to root span)
```

## Concepts demonstrated

| File | Concept |
|---|---|
| `config.py` | Client initialisation — one Langfuse client + one LLM client per process |
| `prompts.py` | Prompt identity discipline — fetch by name + label, fall back to inline default |
| `quality.py` | Deterministic rule evaluation — no randomness, no network, CI-safe |
| `pipeline.py` | Trace boundary modeling, nested spans, multiple generations, metadata, scores |
| `main.py` | Flush correctness — `langfuse.flush()` called once, after `trace.end()` |

### Key rules

- **Trace boundary** — one root `start_observation()` per logical unit of work.
- **Nesting** — call `start_observation()` on the *parent*, not on `langfuse`.
- **Generation identity** — stable name every run so Langfuse can aggregate.
- **Metadata = context** — `environment`, `workflow`, `priority`; not execution details.
- **Flush last** — after all `trace.end()` calls, before process exit.

## Running

```bash
cp .env.example .env   # fill in credentials
uv run python main.py
```

## Required environment variables

```
LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_HOST
AZURE_OPENAI_API_KEY, AZURE_OPENAI_BASE_URL, AZURE_OPENAI_MODEL
```

## Docs

- Tracing SDK: <https://langfuse.com/docs/observability/sdk/overview>
- Observation types: <https://langfuse.com/docs/observability/features/observation-types>
- Prompt management: <https://langfuse.com/docs/prompt-management/get-started>
- Scores via SDK: <https://langfuse.com/docs/evaluation/evaluation-methods/scores-via-sdk>
- Flush / background processing: <https://langfuse.com/docs/observability/data-model#background-processing>
