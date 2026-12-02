# Lesson 03 — LLM-as-Judge: Two-Layer Evaluation

**New in this lesson:** `judge.py` — an LLM call that scores the summary's
semantic quality after the deterministic gate passes.

## Trace tree (one tree per ticket, five total)

```
ticket-processing                    (root span)
|-- classify-ticket                  (span)
|   `-- ticket-classification        (generation)
|-- summarize-ticket                 (span)
|   `-- ticket-summary               (generation)
|-- rule-based-quality-check         (span - deterministic, no LLM)
`-- llm-judge                        (span - added here)
    `-- judge-verdict                (generation - semantic score)
     -> category_accuracy score      (BOOLEAN)
     -> summary_quality score        (BOOLEAN)
     -> summary_clarity score        (NUMERIC 0.0-1.0)
```

## What's new

| File | New concept |
|---|---|
| `judge.py` | LLM-as-judge — a second LLM call that grades the summary on clarity |
| `pipeline.py` | Conditional evaluation — judge only runs if the deterministic gate passes |

## Key rules

- **Two layers, in order:** cheap deterministic gate first, expensive LLM judge only on outputs that pass.
- **NUMERIC score:** `summary_clarity` uses `data_type="NUMERIC"` so Langfuse can average it across a dataset run.
- **Judge is a sibling span** at the root level — not nested inside `summarize-ticket`. Its latency shows up separately in the trace tree.
- **Judge generation has stable identity** (`judge-verdict`) so its token usage aggregates correctly across runs.
- **`temperature=0`** on the judge call — we want a deterministic verdict, not a creative one.

## Running

```bash
cp .env.example .env
uv run python main.py
```

## Docs

- LLM-as-judge: <https://langfuse.com/docs/evaluation/evaluation-methods/llm-as-a-judge>
- Scores via SDK: <https://langfuse.com/docs/evaluation/evaluation-methods/scores-via-sdk>
- Datasets: <https://langfuse.com/docs/evaluation/experiments/experiments-via-sdk>
