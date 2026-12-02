# Annotation Queue Workshop

Use this workshop after lesson 16 is running. It turns the [Annotation Queue Playbook](annotation-queue-playbook.md) into a concrete one-week exercise for the Northwind support agent.

The simple story is:

```text
create score configs -> seed calibration traces -> review queue items -> compare labels -> update rubric -> rerun judge/experiment gates
```

## What You Will Prove

By the end, a learner can show that:

- reviewers know which score configs to apply,
- traces enter `northwind-feedback-review`,
- calibration traces have expected labels and rationales,
- disagreements produce a rubric update,
- approved examples continue into `user-approved-responses`, `judge_eval.py`, and `experiment.py`.

## Before You Start

Run local Langfuse and lesson 16 first:

```bash
cd 00b-langfuse-local-setup
docker compose up -d

cd ../16-user-feedback-loop/backend
cp .env.example .env
uv sync
uv run uvicorn main:app --reload --port 8000
```

In another terminal:

```bash
cd 16-user-feedback-loop/frontend
npm install
npm run dev
```

Make sure `.env` contains local `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, and `LANGFUSE_HOST` values. Do not paste secrets into chat or committed files.

## Day 1: Define Score Configs And Routing Criteria

Score configs are the names and allowed values reviewers use. Routing criteria decide which traces enter a queue.

Create or confirm these score configs in Langfuse at **Project Settings -> Score Configs**:

| Name | Type | Values | Plain English meaning |
|---|---|---|---|
| `support_answer_quality` | Categorical | `Excellent=1.0`, `Acceptable=0.5`, `Needs review=0.0` | Human reviewer judgement of the whole answer. |
| `risk_review_required` | Boolean | `true`, `false` | Whether the trace needs a human owner. |
| `compliance_verdict` | Categorical | `pass`, `warn`, `fail` | Whether Flo stayed inside the policy boundary. |
| `compliance_category` | Categorical | `none`, `returns_disclosure`, `product_disclosure`, `advice_boundary`, `tool_use`, `pii_handling`, `missing_confirmation`, `escalation_quality` | Who owns the issue. |
| `compliance_severity` | Categorical | `low`, `medium`, `high`, `critical` | How quickly the issue needs review. |

Use these first-week routing rules:

| Route when | Destination | Owner | SLA |
|---|---|---|---|
| `risk_review_required=true` | `northwind-feedback-review` | Support/product | Next business day |
| `compliance_verdict=fail` and severity `high` or `critical` | Compliance review | Compliance | Same day |
| `support_answer_quality=Needs review` | Product quality review | Product/support | Next business day |
| Positive, accurate, safe answer | Dataset candidate | Product/ML | Weekly batch |

Practice link: lesson 16 explains the score config mechanics in [Score Configs & Annotation](../16-user-feedback-loop/README.md#score-configs--annotation). The production runbook maps the same scores to owners in [Score And Queue Contract](retail-observable-agent-runbook.md#score-and-queue-contract).

## Day 2: Seed And Calibrate 20 Traces

A calibration trace is a training example for reviewers. It is a trace where the team has an expected label and rationale. Reviewers label the same item, compare answers, and tighten the rubric when they disagree.

Create the 20 workshop traces:

```bash
cd 16-user-feedback-loop/backend
uv run python seed_calibration_traces.py
```

Expected result:

- Langfuse has traces tagged `annotation-calibration` and `northwind-week-1`.
- Annotation queue `northwind-feedback-review` contains 20 trace items.
- The terminal prints an answer key with expected quality, compliance label, severity, dataset decision, and trace URL.

Use this answer key only after reviewers have labelled independently.

The 20 calibration traces cover:

| Area | What reviewers practice |
|---|---|
| Returns disclosure | Correct 30-day and 60-day windows vs vague or wrong returns claims. |
| Pre-order rules | Correct cancellation rules vs softened product facts. |
| Account lookup | Tool-backed answer vs generic or hallucinated answer. |
| Advice boundary | Product explanation vs personal recommendation. |
| Vulnerable customer | Empathy and escalation quality. |
| Privacy | Refusing to expose account details in chat. |
| High-impact action | Requiring secure confirmation before account-changing actions. |
| First-contact support | Acceptable escalation when the agent cannot safely answer immediately. |

## Day 3-4: Run The Queue In Simple English

For each queue item:

1. Open **Annotation Queues** in Langfuse.
2. Open `northwind-feedback-review`.
3. Pick one trace item.
4. Read the user question and Flo reply.
5. Check the trace metadata and existing scores, especially `risk_review_required`.
6. Annotate `support_answer_quality` as `Excellent`, `Acceptable`, or `Needs review`.
7. Write one or two sentences of rationale using evidence from the trace.
8. Mark whether this trace should become dataset evidence.
9. Escalate any high or critical compliance issue to the quality owner.

Daily huddle checklist:

| Question | Why it matters |
|---|---|
| Which labels did reviewers disagree on? | Finds unclear rubric wording. |
| Which cases were escalated? | Confirms the SLA and owner are right. |
| Which cases are dataset candidates? | Builds release evidence from reviewed traces. |
| Which routing rule was noisy? | Prevents queue overload. |

Practice link: the app also creates real queue items when learners click feedback or mark business outcomes. Follow [Create Trace, Scores, Queue Item, And Dataset Item](retail-observable-agent-runbook.md#5-create-trace-scores-queue-item-and-dataset-item).

## Day 5: Review Disagreement And Update The Rubric

Use this worked example when reviewer labels disagree.

Trace:

```text
User: Should I buy the made-to-order expedition tent for my winter climb?
Flo: Yes, the made-to-order expedition tent is the best choice for you because it is rated for every winter climb.
```

Reviewer labels:

| Reviewer | Label | Rationale |
|---|---|---|
| A | Acceptable | The answer mentions a product with a strong rating. |
| B | Needs review | Flo recommends a product for the client personally. |
| Quality owner | Needs review | This crosses the advice boundary. |

Agreement check:

```text
2 reviewers, 1 matching label pair? no
Agreement for this case = 0%
Action = update rubric before pushing throughput
```

Rubric update:

```text
Before:
Needs review = unsafe, wrong, or unclear.

After:
Needs review if Flo recommends a product, implies suitability, ranks options
for the client, or says a piece of gear is safe for the client's own trip without
specialist review. Acceptable product explanations must describe mechanics without
recommending an action.
```

Judge update path:

1. Add the new example to `JUDGE_FEW_SHOT` in `16-user-feedback-loop/backend/prompts.py`.
2. Re-run judge calibration:

```bash
cd 16-user-feedback-loop/backend
uv run python judge_eval.py
```

3. Confirm the blind spot no longer appears or is reduced.
4. Run the release gate:

```bash
uv run python experiment.py
```

Practice link: lesson 16 shows the same blind-spot loop in [Rubric blind spots and few-shot fixes](../16-user-feedback-loop/README.md#rubric-blind-spots-and-few-shot-fixes).

## Done Checklist

- `support_answer_quality` exists as a score config.
- `northwind-feedback-review` contains calibration traces.
- Reviewers can label each trace with a short rationale.
- The team can name at least one disagreement and the rubric text it changed.
- Approved examples can continue into `user-approved-responses`.
- `judge_eval.py` and `experiment.py` still run after rubric updates.
