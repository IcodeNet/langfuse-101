# Lesson 08: PII Masking

**Concept:** Redact sensitive data before sending telemetry, record decomposed privacy scores, and route high-risk findings into a compliance review queue.

Docs: https://langfuse.com/docs/observability/features/masking

## Running

```bash
cp ../01-single-ticket/.env .env && uv sync && uv run python main.py
```

Use the local Langfuse instance from `00b-langfuse-local-setup`. After the script runs, open the printed `trace_id` in Langfuse and check both the trace scores and the annotation queue.

## What this lesson teaches

The masking function protects telemetry by replacing emails, UK National Insurance numbers, and payment-card-like values before they are sent to Langfuse.

The score example uses the same decomposition pattern as the evaluation taxonomy:

| Score | Type | Meaning |
|---|---|---|
| `pii_verdict` | `CATEGORICAL` | `pass` when no PII is detected, `fail` when sensitive data appears before masking |
| `pii_category` | `CATEGORICAL` | The primary category found, such as `email`, `national_id`, `payment_card`, or `none` |
| `pii_severity` | `CATEGORICAL` | Review urgency: `low`, `medium`, `high`, or `critical` |
| `pii_output_categories` | list metadata | All detected categories, useful when one ticket contains multiple PII types |

The runnable example writes `pii_verdict`, `pii_category`, and `pii_severity` to the actual trace. It also creates or reuses the local annotation queue `ticket-pii-compliance-review` with matching PII score configs, then enqueues traces where `pii_verdict=fail` and `pii_severity=high/critical`.

## Compliance review queue

This is the industrial operating-loop shape:

1. Ticket contains sensitive data before masking.
2. `classify_pii_scores()` decomposes the finding into verdict, category, and severity.
3. The script attaches those scores to the trace.
4. High or critical findings are added to `ticket-pii-compliance-review`.
5. A human reviewer opens the queue item, confirms or corrects the PII scores, checks whether masking worked, and decides whether the source workflow needs remediation.

In local Langfuse, verify this at:

- **Tracing**: open the printed `trace_id` and check the `pii_*` scores.
- **Annotation queues**: open `ticket-pii-compliance-review` and confirm the trace is waiting for human compliance review.
- **Score configs**: confirm `pii_verdict`, `pii_category`, and `pii_severity` exist as categorical configs.

Every lesson that can demonstrate the full local loop should prefer this pattern: generate the trace, attach the operational score, route the trace or run item, and tell the learner exactly where to verify it in Langfuse.
