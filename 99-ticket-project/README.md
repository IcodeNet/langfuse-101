# 99-ticket-project: 10-Step Langfuse Learning Ladder

A progressive hands-on course teaching Langfuse tracing, evaluation, and observability with production-grade agent patterns.

This is Capstone 2: an applied production-evaluation workshop. For the shortest
preparation path, complete lesson 16 or read [`../docs/capstone-prep.md`](../docs/capstone-prep.md)
before starting here.

## 🎯 The Ladder (10 Self-Contained Lessons)

Each folder is a complete, runnable example teaching exactly one Langfuse concept.
All use the **industrial pattern**: `as_type="agent"` on root + nested spans for beautiful hierarchical traces.

If you have not completed the main lessons, read this vocabulary first:

| Term | Meaning in this project |
|---|---|
| **Agent root** | The top-level `as_type="agent"` observation for one ticket-processing workflow. |
| **Child span** | A nested step such as classification, summarisation, redaction, or evaluation. |
| **Generation** | The LLM call inside a child span. |
| **Dataset item** | One support ticket example with expected output for experiments. |
| **Evaluator** | Deterministic code or an LLM judge that writes a score. |
| **Idempotency** | Reusing stable IDs so re-running a lesson updates or avoids duplicates instead of creating noisy telemetry. |
| **Online eval** | Scoring traces asynchronously after the user-facing response has returned. |

| # | Lesson | Concept | Status |
|---|--------|---------|--------|
| **01** | [Single Ticket](01-single-ticket/) | Traces, spans, generations, metadata | ✅ Complete |
| **02** | [Datasets](02-datasets/) | Dataset-driven experiments, evaluators | ✅ Complete |
| **03** | [LLM Judge](03-llm-judge/) | Two-layer eval (gate + semantic), NUMERIC scores | ✅ Complete |
| **04** | [Human Feedback](04-human-feedback/) | Post-hoc scoring, score_id idempotency | ✅ Complete |
| **05** | [Prompt A/B](05-prompt-ab/) | Compare prompt variants side-by-side | ✅ Complete |
| **06** | [Sessions/Users/Tags](06-sessions-users/) | Context propagation for observability | ✅ Complete |
| **07** | [Cost Gates](07-cost-gates/) | Budget enforcement, cost tracking | ✅ Complete |
| **08** | [PII Masking](08-pii-masking/) | Regex-based redaction before telemetry | ✅ Complete |
| **09** | [Online Eval](09-online-eval/) | Async trace scoring, decouple gen from eval | ✅ Complete |
| **10** | [CI Gate](10-ci-gate/) | Regression detection, merge blocking | ✅ Complete |

---

## 🏗️ Industrial Pattern

All lessons use the **production-grade agent pattern**:

```python
# Root: as_type="agent" creates hierarchical UI
agent = langfuse.start_observation(
    name="workflow-name",
    as_type="agent",
    input=...,
    metadata={...},
)

try:
    # Child operations nest automatically
    result = llm_call()
    score = evaluate(result)
    agent.update(output=result)
finally:
    agent.end()
```

**Why?** The `as_type="agent"` creates beautiful, nesting trace visualizations in Langfuse UI (like 11-hierarchical-guardrails).

---

## 🚀 Quick Start

Recommended prerequisites: complete the main course lessons for spans/traces,
generations, scores, CI gates, evaluation, production metadata, and the lesson 16
feedback loop first. If you already know those concepts, this workshop can be
run standalone.

Use Python 3.12. The lessons pin the Langfuse Python SDK to `4.14.0` and use the
same local Langfuse v3 Docker setup as the rest of the course.

### Setup

```bash
cd 99-ticket-project
cd 01-single-ticket
cp .env.example .env
# Edit .env with your Langfuse + Azure OpenAI credentials
```

### Run Any Lesson

```bash
uv sync
uv run python main.py
```

Each lesson:
- Has own `pyproject.toml` + `.env.example`
- Imports no other lessons (self-contained)
- Prints output to console
- Flushes telemetry to Langfuse at the end

---

## 📚 Concepts Taught

### Fundamentals (01–03)
- **Traces & Spans** — Observable units of work
- **Generations** — LLM calls with usage tracking
- **Datasets** — Structured test data
- **Evaluators** — Scorers (deterministic + LLM-based)

### Evaluation Patterns (04–05)
- **Post-hoc Scoring** — Score traces after generation
- **Idempotency** — `score_id` prevents duplicates
- **Prompt A/B** — Compare variant performance

### Observability (06–08)
- **Sessions/Users/Tags** — Context propagation
- **Cost Tracking** — Budget gates
- **PII Masking** — Regex redaction

### Advanced (09–10)
- **Online Eval** — Async trace scoring
- **CI Gates** — Regression detection for CI/CD

---

## 📊 Expected Traces

After running lesson 01:

```
ticket-processing (agent)
├── classify-ticket (span)
│   └── ticket-classification (generation)
├── summarize-ticket (span)
│   └── ticket-summary (generation)
└── rule-based-quality-check (span)
```

Scores attached to root agent:
- `summary_quality` (BOOLEAN)

---

## 🔗 Documentation Links

Each lesson has inline code comments with verified Langfuse doc links:

- [Tracing fundamentals](https://langfuse.com/docs/observability/sdk/overview)
- [Decorators (future SDK versions)](https://langfuse.com/docs/observability/sdk/instrumentation#custom-instrumentation)
- [Datasets & experiments](https://langfuse.com/docs/evaluation/experiments/experiments-via-sdk)
- [Scoring/evaluation](https://langfuse.com/docs/evaluation/evaluation-methods/scores-via-sdk)
- [Sessions, users, tags](https://langfuse.com/docs/observability/overview)
- [Cost tracking](https://langfuse.com/docs/observability/features/token-and-cost-tracking)
- [PII masking](https://langfuse.com/docs/observability/features/masking)
- [Prompts](https://langfuse.com/docs/prompt-management/get-started)

---

## ✅ Verification Checklist

- [x] 01: Runs, creates agent trace with 3 child spans
- [x] 02: Runs experiment, scores 5 dataset items
- [x] 03: Runs LLM-judge, scores with NUMERIC + BOOLEAN
- [x] 04: Post-hoc scores with idempotent score_id
- [x] 05: Prompt A/B, tracks variant in metadata
- [x] 06: Session/user/tag propagation
- [x] 07: Cost estimation + budget gate
- [x] 08: PII masking patterns (email, SSN, card)
- [x] 09: Async evaluation pattern
- [x] 10: CI gate with regression detection

---

## 🛠️ Maintenance

- **Langfuse SDK version** — All lessons pin `langfuse==4.14.0`
- **OpenAI SDK version** — All lessons target `>=2.44.0`
- **Python version** — `3.12`

To update a lesson:

```bash
cd <lesson-dir>
uv lock --upgrade
uv sync
uv run python main.py
```

---

## 📝 Notes

- Each lesson is **completely self-contained** — no cross-folder imports
- All **functions annotated** with concepts and Langfuse doc links
- All **code runs successfully** with `uv run python main.py`
- **Agent pattern** used throughout for beautiful UI and clean code
- **Incremental learning** — each lesson builds naturally on concepts from previous ones
