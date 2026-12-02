# Lesson 02 — Datasets: Batch Evaluation & Experiment Runs

**New in this lesson:** `dataset.py` — Langfuse datasets, dataset items, and experiment run linking.

In lesson 01 we processed a single hardcoded ticket.  Here we process a batch
of five tickets from a Langfuse dataset and group all traces under a named
experiment run so runs can be compared side-by-side in the UI.

## Trace tree (one tree per ticket, five total)

```
ticket-processing                    (root span)
├── classify-ticket                  (span)
│   └── ticket-classification        (generation)
├── summarize-ticket                 (span)
│   └── ticket-summary               (generation)
└── rule-based-quality-check         (span)
     → category_accuracy score       (BOOLEAN — predicted vs expected)
     → summary_quality score         (BOOLEAN)
```

Each trace is linked to its dataset item under a shared `run_name`, forming a
**dataset run** visible in Langfuse under Datasets → support-tickets-v1 → Runs.

## What's new

| File | New concept |
|---|---|
| `tickets.py` | Multiple tickets with `expected_category` ground truth |
| `dataset.py` | `create_dataset`, `create_dataset_item`, `item.link(trace, run_name=...)` |
| `pipeline.py` | `category_accuracy` score comparing prediction to expected output |
| `main.py` | Named experiment run loop — one `item.link()` call per ticket |

### Key rules

- **Dataset = named evaluation set** stored on the Langfuse server.
- **Dataset item** = one `(input, expected_output)` pair.
- **`item.link(trace, run_name=...)`** = what turns individual traces into a comparable dataset run.
- **Run name** = human-readable label; use a timestamp so runs sort chronologically.
- Create the dataset and items once; re-running produces a new run against the same items.

## Running

```bash
cp .env.example .env
uv run python main.py
```

On first run the dataset is created and seeded.  Subsequent runs create a new
experiment run against the existing items.

## Docs

- Datasets overview: <https://langfuse.com/docs/evaluation/experiments/datasets>
- Python cookbook: <https://langfuse.com/docs/evaluation/experiments/experiments-via-sdk>
- Scores via SDK: <https://langfuse.com/docs/evaluation/evaluation-methods/scores-via-sdk>
