# 16 · Closing the User Feedback Loop (Northwind Outfitters Support Agent)

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../00a-platform-setup/).

Runtime baseline: Python 3.12 for the FastAPI backend, Langfuse Python SDK
4.14.0, and Node.js 20 LTS or newer for the React/Vite frontend. See
[`../00a-platform-setup`](../00a-platform-setup/) for full OS and VS Code setup.

**Domain:** This lesson uses **Northwind Outfitters** and **Flo**, a Northwind support assistant that handles FAQs, customer support queries, and delivery optimisation guidance. Flo covers the returns window, delivery options, pre-order lead times, price comparisons, and multi-warehouse fulfilment — but never gives personalised safety advice on technical gear (store policy). All examples use realistic Northwind questions. If you're new to the domain, use the dropdown in the UI or see the demo questions in the Running section.

> **Langfuse SDK version note:** This lesson uses the **v4 manual API** (`start_observation`, `create_score`). If you find online tutorials using `@observe` decorators, those are v2/v3 — the pattern is different. Stick to what's in these files.

## Before this lesson

This is Capstone 1. It is easiest after lessons 12, 13, 14, 14b, and 15. If you want
the short bridge first, read [`../docs/capstone-prep.md`](../docs/capstone-prep.md).

You should already know:

- A score is a quality or outcome signal on a trace or observation.
- CI gates compare evaluator scores against thresholds.
- Evaluation can run inline, post-hoc, or in batch.
- Session, user, cost, and guardrail metadata make feedback operationally useful.
- Traditional tests still protect deterministic code; evals measure the quality
    of model and agent behavior across examples, rubrics, users, and release bars.

## How this extends lesson 15

Lesson 15 teaches the production context around a trace: `session_id`, `user_id`,
cost metadata, guardrail levels, and alert routing. This capstone keeps that
context visible while adding the feedback loop on top:

| Lesson 15 production context | Lesson 16 feedback-loop use |
|---|---|
| `session_id` groups a user journey | Feedback can be reviewed by conversation, not only by isolated trace. |
| `user_id` links traces to a customer or account | Bad answers can be grouped by affected user or segment. |
| Cost and risk metadata route operations work | Expensive or risky failures can be prioritised for review. |
| Guardrail levels explain blocked or warned paths | Feedback can distinguish low-quality answers from safety interventions. |

Read the rest of this lesson as the next layer: production context decides which
feedback matters most, then scores flag risk, runtime evaluators route queue
review, reviewers curate dataset candidates, frozen dataset versions support
experiments, offline evaluators calibrate results, and CI turns that feedback
into a release discipline.

## Fastest successful path

If you are new to Langfuse feedback loops, do this before reading the full architecture:

1. Start local Langfuse from [`../00b-langfuse-local-setup`](../00b-langfuse-local-setup/).
2. Start the lesson backend and frontend using [Running the Lesson](#running-the-lesson).
3. Ask Flo one demo question, such as *"What is the returns window for unused items at Northwind?"*
4. Open the returned trace in Langfuse and confirm the `northwind-support-agent` observation exists.
5. Click 👍 or 👎 in the app and confirm a `user_feedback` score appears on the same trace.
6. After a 👍, click **Add to Dataset** and confirm `user-approved-responses` has one dataset item.

That is the first local slice of the feedback loop: **trace → user score → approved dataset item**. The full operating loop is **Trace / CAPTURE → Score / FLAG → Runtime evaluator / ROUTE → Queue / REVIEW → Dataset candidate / CURATE → Dataset version / FREEZE → Experiment / COMPARE → Offline evaluator / CALIBRATE → Release gate / DECIDE**. Rungs 1–4 work without Azure OpenAI credentials. Azure credentials are only needed for live LLM judge scoring and experiment evaluators.

## What you should be able to decide after this lesson

- Which bad answers users are seeing, and which trace produced each one.
- Which answers are trusted enough to become regression examples.
- Whether an automated judge agrees with human feedback.
- Whether a prompt/model change is good enough to ship or should fail a CI gate.
- Which policy-sensitive replies need human, support, or compliance review.

## Learner tracks

| Track | Do this first | Stop when |
|---|---|---|
| **Core demo** | Rungs 1–4 | You can create a trace, attach feedback, and add an approved answer to a dataset. |
| **Judge calibration** | Rung 5 | You can compare `faithfulness` and `compliance_verdict/category/severity` with user feedback. |
| **Production extension** | Rungs 5b–7 | You can explain tool evaluators, queues, experiments, and CI gates. |

If you are a PM or delivery lead, you can follow the no-code path: use the demo-question dropdown, click through the app, inspect Langfuse, and read the embedded concept cards. You do not need to edit `main.py`, `judge_eval.py`, or `experiment.py` to understand the workflow.

Decision aid: [Evaluation Decision Tree](../docs/evaluation-decision-tree.md).
Troubleshooting aid: [Common Mistakes and Recovery Guide](../docs/common-mistakes.md).
Single-concept docs: [Agent Datasets vs Judge Calibration Datasets](../docs/evaluation/agent-vs-judge-datasets.md), [Evaluator Trace Shape](../docs/evaluation/evaluator-trace-shape.md), and [Tone: Guardrail Or Score](../docs/evaluation/tone-guardrail-vs-score.md).
Guardrail lifecycle exercise: [Guardrail Lifecycle Exercise](../docs/guardrail-lifecycle-exercise.md).
Full production path: [Retail Observable Agent Runbook](../docs/retail-observable-agent-runbook.md).
Next benchmark step: [FinanceBench Evaluation](../17-financebench-evaluation/) compares prompt and model candidates on public financial QA examples after you understand the internal feedback loop.
Dashboard step: [Dashboards & Widgets](../19-dashboard-widgets/) turns the scores and observations from this lesson into reusable Langfuse widgets.

The production-extension material is intentionally deeper than the core app. If
you only need the implemented feedback loop, complete Rungs 1–5 first. When you
are ready to test production-style tool behavior, run `backend/tool_eval.py` and
then use Rung 5b's Langfuse template guidance for deeper production hardening.

Tool evaluation is the continuation of Lesson 08. Lesson 08 asks whether you can
see the tool path: which tool was chosen, which arguments were sent, what came
back, and whether failed attempts were visible. This lesson turns the same trace
evidence into product-improvement questions: did a prompt change improve tool
choice, did a tool adapter change break valid arguments or output shape, did user
feedback show the tool path helped, and did the experiment or CI gate catch the
regression before release?

## Mini glossary

| Term | Plain-language meaning |
|---|---|
| **Trace** | One recorded Flo conversation or task execution. |
| **Observation/span** | One timed step inside a trace, such as the agent answer or a tool lookup. |
| **Score** | A quality signal attached to a trace or observation, such as helpful/not helpful. |
| **Score config** | The agreed definition of a score: name, type, allowed values, and rubric meaning. |
| **Annotation** | Human review of traces using predefined score forms. |
| **Dataset item** | One saved test case, usually an input, expected output, and metadata. |
| **Dataset** | A reusable set of saved examples for regression testing. |
| **Experiment / dataset run** | Replaying a dataset against a prompt/model version to compare quality. |
| **Run item** | One result inside an experiment run. |
| **Traditional test** | A deterministic check for a known contract, such as schema validity or exact tool routing. |
| **Guardrail** | A live safety rule that can block, warn, rewrite, route, or queue risky inputs or outputs before they become a production problem. |
| **Evaluator** | Code, a rule, a human review, or an LLM judge that grades what happened and writes one score for one quality dimension. Evaluators usually measure quality after an answer exists; guardrails act in the moment. |
| **LLM-as-a-Judge** | A separate model grading another model's answer against a rubric. |
| **CI gate** | An automated release check that fails when evaluation scores drop below thresholds. |
| **Safety-advice boundary** | The policy rule: Flo can explain products, delivery, and returns, but must not give personalised safety advice on technical gear. |

## Done checklist

- You can run the core loop: trace -> feedback score -> approved dataset item.
- You can explain where deterministic gates end and rubric/judge-based evaluation begins.
- You can compare at least one experiment run pair and describe what changed.
- You can identify one operational route from metadata (session/user/cost/guardrail state) to review or CI action.

---

## Core Concepts (Learning Guide Summary)

All feedback in Langfuse is recorded as a **Score** — a typed data point attached to a **Trace**. Scores can be boolean (👍/👎), numeric (1–5 stars), or categorical. Linking scores to traces lets you filter logs, isolate failing prompts, and build evaluation datasets from real user reactions.

### Entity linkage map

The main Langfuse entities in this lesson are connected, not standalone. Read every later section through this chain:

```mermaid
flowchart LR
    A[Client request] --> B[Trace]
    B --> C[Agent observation: Flo]
    C --> D[Tool observation]
    B --> E[Scores]
    F[Score configs] --> E
    B --> G[Annotation queue]
    E --> G
    B --> H[Dataset item]
    H --> I[Dataset]
    I --> J[Experiment / dataset run]
    J --> K[Run item]
    K --> L[Fresh experiment trace]
    L --> M[Evaluator scores]
    M --> N[Score analytics / CI gate / review queue]
```

For Northwind, that means: a client asks Flo a question, Langfuse records the conversation as a trace, the trace contains observations for Flo and any tools she used, scores attach quality signals to that trace or a specific observation, score configs define what those scores mean, approved traces become dataset items, experiments replay those dataset items, and queues move traces or run items into evaluator jobs, annotation work, risk review, or CI gates.

| Entity | Links from | Links to | In this lesson |
|---|---|---|---|
| Trace | Client request | Observations, scores, dataset metadata | One full Flo conversation |
| Observation/span | Trace | Tool input/output, model input/output, observation-level scores | Flo agent span or Northwind account-tool span |
| Score | Trace or observation | Score analytics, queues, gates | `user_feedback`, `business-outcome`, judge scores, tool scores |
| Score config | Project settings | Scores and annotation forms | The schema/rubric that makes scores comparable |
| Annotation queue | Trace + score configs | Human scores and review decisions | Human labelling for edge cases and ground truth |
| Dataset item | Approved trace | Experiment run items | A saved Northwind question and expected answer |
| Experiment / dataset run | Dataset | Run items and experiment traces | A model/prompt setup taking the approved question set |
| Evaluator template | Trace/run item variables | Scores with reasons | LLM-as-a-Judge rubric such as `ToolOutputUtilization` |
| Queue | Trace, score, or dataset event | Worker, reviewer, or CI action | Asynchronous evaluator work and operational follow-up |

### Two signal types

| Type | Examples | Strength | Trade-off |
|---|---|---|---|
| **Explicit** | Thumbs up/down, star rating, text comment | High-confidence, unambiguous | Low response rate |
| **Implicit** | Copying output, accepting a suggestion, ticket auto-close | High volume, no extra user effort | Noisier, requires interpretation |

### Score Configs & Annotation

Before scores can be used in Langfuse's manual **Annotation** workflow, you must define **Score Configs** for your project. A score config declares the name, data type, and (for categorical scores) the allowed values for one quality dimension.

> **Score configs are immutable.** Once created you cannot rename them or change their type. Plan your score names before creating them — use the same names your code passes to `create_score()`.

| Score config property | Description |
|---|---|
| **Name** | Must match the `name` argument in `create_score()` — e.g. `user_feedback` |
| **Data type** | `BOOLEAN` (0/1), `NUMERIC` (free float), or `CATEGORICAL` (labelled buckets) |
| **Categories** | Only for `CATEGORICAL` — defines the allowed labels and their numeric values |

**How annotation works:** Once score configs exist, annotators can open any trace in Langfuse, click **Annotate**, and assign scores using a structured form rather than writing code. This is the human-in-the-loop path that complements automated scoring via the API.

#### Annotation vs Annotation Queue (important)

These are separate workflows in Langfuse:

- **Annotation on a trace** writes scores directly to that trace timeline/tree.
- **Annotation queue** is a separate object that must be created explicitly (UI **New queue**) or via API.
- Opening the annotation queues page does not create queues or queue items by itself.

In this lesson app:

- `/feedback` writes the `user_feedback` score and now auto-enqueues that trace to the lesson queue.
- `/ticket-resolved` writes the `business-outcome` score and now auto-enqueues that trace as well.
- Queue name used by the backend: `northwind-feedback-review`.

This closes the common learner gap where scores appear on traces but the queue list is still empty.

The linkage is: **score config → annotation form or `create_score()` call → score → trace or observation → analytics / dataset / queue decision**. If the config name does not match the score name your code writes, the score may still exist, but reviewers and dashboards lose the shared rubric that makes it meaningful.

Create score configs at **Project Settings → Score Configs** in the Langfuse UI, or via the REST API. The app seeds one human-annotation config, `support_answer_quality`, to make the annotation workflow visible. The API can write the runtime scores below even if matching score configs do not exist yet, but creating matching configs gives humans, code, and dashboards the same shared rubric:

| Name | Type | Purpose |
|---|---|---|
| `user_feedback` | `BOOLEAN` | Client 👍/👎 on Flo's reply (Rung 2) |
| `business-outcome` | `BOOLEAN` | Did the interaction produce the intended downstream business outcome? (Rung 3) |
| `faithfulness` | `NUMERIC` | How grounded is the reply in Northwind facts? (Rung 5) |
| `compliance_verdict` | `CATEGORICAL` | Did the reply cross a compliance boundary: `pass`, `warn`, or `fail`? (Rung 5) |
| `compliance_category` | `CATEGORICAL` | Which compliance area owns the issue, such as `advice_boundary` or `none`? (Rung 5) |
| `compliance_severity` | `CATEGORICAL` | How urgent is review: `low`, `medium`, `high`, or `critical`? (Rung 5) |
| `tool_selection` | `NUMERIC` | Did Flo choose the right tool or correctly avoid tool use? (Rung 5b) |
| `tool_call_verdict` | `CATEGORICAL` | Did the selected tool call pass, warn, or fail? (Rung 5b) |
| `tool_call_category` | `CATEGORICAL` | Which tool-call failure mode owns the issue, such as `invalid_arguments` or `missing_confirmation`? (Rung 5b) |
| `tool_call_severity` | `CATEGORICAL` | How urgent is review: `low`, `medium`, `high`, or `critical`? (Rung 5b) |
| `tool_output_utilization` | `NUMERIC` | Did Flo use the returned tool facts in the final answer? (Rung 5b) |

For a fuller Northwind client-agent interface — where Flo becomes the day-to-day way clients ask questions, check account state, and complete app tasks — add score configs that cover the main quality and risk dimensions:

| Name | Type | Best source | Purpose |
|---|---|---|---|
| `support_answer_quality` | `CATEGORICAL` | Human annotation | Overall human rubric for accurate, safe, helpful replies |
| `intent_understanding` | `CATEGORICAL` | Human or LLM evaluator | Did Flo understand what the client was trying to do? |
| `task_completion` | `CATEGORICAL` | Tool/event outcome or human review | Did Flo complete the client task, partially complete it, or fail? |
| `tool_call_verdict` | `CATEGORICAL` | Tool evaluator or human review | Did the tool path pass, warn, or fail? |
| `tool_call_category` | `CATEGORICAL` | Tool evaluator or human review | Was the issue wrong tool, invalid arguments, missing confirmation, destructive action, or dependency failure? |
| `tool_call_severity` | `CATEGORICAL` | Tool evaluator or human review | How urgent is the tool failure: `low`, `medium`, `high`, or `critical`? |
| `action_confirmation` | `BOOLEAN` | Deterministic check or human review | Did Flo confirm before high-impact actions such as order dispatch or delivery upgrades? |
| `pii_verdict`, `pii_category`, `pii_severity` | `CATEGORICAL` | Deterministic guardrail, privacy evaluator, or human review | Did input/output PII handling pass, what category was involved, and how urgent is review? |
| `compliance_verdict`, `compliance_category`, `compliance_severity` | `CATEGORICAL` | Compliance review or LLM evaluator | Did Flo stay inside safety advice boundaries, who owns the issue, and how urgent is review? |
| `escalation_quality` | `CATEGORICAL` | Human annotation | Did Flo escalate at the right time with a clear next step? |
| `client_experience` | `CATEGORICAL` | Human annotation | Was Flo clear, concise, professional, and easy for a client to act on? |
| `journey_step` | `CATEGORICAL` | App event or trace metadata | Which day-to-day journey was this: FAQ, account lookup, order action, delivery optimisation, onboarding, or specialist review? |
| `risk_review_required` | `BOOLEAN` | Rule check, LLM evaluator, or reviewer | Should this trace be routed to compliance/support review? |

Use the source column to decide how each score should be produced. Some scores are best written by code (`business-outcome`, `action_confirmation`), some by evaluators (`faithfulness`, `compliance_verdict/category/severity`), and some by human annotation (`support_answer_quality`, `escalation_quality`). Human queues do not replace decomposed scores: the queue item should carry why it arrived, and the reviewer should confirm, correct, or add human-only quality scores.

See [Annotation docs](https://langfuse.com/docs/evaluation/evaluation-methods/scores-via-ui) and [Score Configs API reference](https://langfuse.com/docs/evaluation/scores/overview).

### Why this matters beyond debugging

User feedback scores are the **ground truth** that powers automated quality loops:

1. **Failure isolation** — filter production traces where `user_feedback < 1` to find bad responses.
2. **Dataset curation** — export positively-rated traces as `expected_output` in a regression dataset.
3. **LLM-as-a-Judge calibration** — compare automated judge scores against human scores to validate the rubric before enabling autonomous monitoring.
4. **Compliance monitoring** — for policy-sensitive domains like Northwind Outfitters, add `compliance_verdict/category/severity` evaluators to catch replies that accidentally give personalised safety advice and route the urgent cases to the right owner.

---

## Progressive Learning Ladder

This lesson implements the **foundational pipeline** that every later evaluation workflow depends on. Each rung builds on the previous one.

### Rung 1 — Pass `trace_id` to the frontend ✅ implemented here

`backend/main.py` creates a Langfuse trace with `start_observation()`, reads back `agent_span.trace_id`, and returns it alongside the reply in `ChatResponse`. Without this ID the client cannot link feedback to the correct execution.

```python
# backend/main.py — /chat endpoint
# propagate_attributes() sets tags on the trace; start_observation() does not accept tags directly
with propagate_attributes(tags=["16-user-feedback-loop"]):
    agent_span = langfuse.start_observation(
        name="northwind-support-agent",
        as_type="agent",
        input={"message": request.message},
    )
trace_id = agent_span.trace_id          # OTEL-format ID auto-generated by the SDK
agent_span.update(output={"reply": reply})
agent_span.end()
return ChatResponse(reply=reply, trace_id=trace_id)
```

> **Check in Langfuse:** Traces → filter by tag `16-user-feedback-loop` → open a trace → confirm the `northwind-support-agent` span exists with `input` and `output` populated.
>
> **Achieved:** Every conversation with Flo is now observable. You can replay exactly what she said to any client at any point in time.

### Rung 2 — Attach an explicit score from the UI ✅ implemented here

`frontend/src/App.jsx` holds the `trace_id` in React state after the chat response arrives. When the user clicks 👍 or 👎 the score is sent to the backend, which calls `langfuse.create_score(trace_id=..., value=...)`. This is the explicit feedback pattern from the learning guide.

```python
# backend/main.py — /feedback endpoint
langfuse.create_score(
    trace_id=request.trace_id,
    name="user_feedback",
    value=float(request.value),          # 1.0 = helpful, 0.0 = not helpful
    data_type="BOOLEAN",
    comment=request.comment or ("Helpful" if request.value == 1 else "Not helpful"),
)
```

> **Check in Langfuse:** Open the trace from Rung 1 → **Scores** tab → confirm `user_feedback = 1` or `0` (BOOLEAN) is attached. Then go to Traces list → add filter `user_feedback < 1` to see all negatively-rated responses.
>
> **Achieved:** You now have a quantitative quality signal sourced directly from users, attached to the exact execution that produced each response. This is the foundation for failure analysis.

### Rung 3 — Server-side / implicit feedback ✅ implemented here

`/ticket-resolved` simulates a downstream business event — e.g. a CRM webhook marking a client query as resolved, or an onboarding system confirming a client signed up after Flo's guidance. The UI exposes two buttons for demo purposes — in production this endpoint would be called server-to-server with no user involved.

```python
# backend/main.py — /ticket-resolved endpoint
langfuse.create_score(
    trace_id=request.trace_id,
    name="business-outcome",
    value=1.0 if request.resolved else 0.0,
    data_type="BOOLEAN",
    comment="Order completed after Flo guidance" if request.resolved else "Specialist review needed before order dispatch",
)
```

> **Check in Langfuse:** Open the same trace → **Scores** tab → you should now see *two* scores: `user_feedback` (Rung 2) and `business-outcome` (this rung). Go to **Score Analytics** to compare their distributions across traces.
>
> **Achieved:** Two independent feedback sources on the same trace. You can now ask: "Did conversations Flo handled actually lead to resolved queries, or did clients still escalate to a specialist?" — correlating explicit feedback with downstream business outcomes.

#### Capturing User Interaction Signals in Langfuse

Beyond explicit business-outcome events, you can also capture **implicit user behavior signals** — high-volume, passive telemetry about how users interact with Flo's response. Unlike explicit feedback (thumbs up/down), these signals require no additional user action and reveal actual utility.

**Common user interaction signals:**

- *"User copies code snippet"* → `interaction_signal: "copy_triggered"` — suggests the response was useful enough to reuse
- *"User immediately rewrites response"* → `interaction_signal: "rewrite_triggered"` — suggests the response was incomplete or not quite right
- *"User adds suggested product to basket"* → `interaction_signal: "add_to_basket"` — strong validation of the recommendation
- *"User clicks calculator or verification button"* → `interaction_signal: "tool_action_triggered"` — user is validating or deepening the agent's answer
- *"User abandons workflow after response"* → `interaction_signal: "abandoned"` — suggests the response didn't solve the problem
- *"User accepts suggestion without modification"* → `interaction_signal: "accepted"` — implicit approval

**Why capture these in Langfuse:** Interaction signals bridge the gap between user satisfaction (explicit feedback) and actual business value. If an LLM generates a summary that users immediately rewrite, the model failed — even if no user clicked thumbs down. If a user copies code and uses it, that's a success signal. These signals are typically collected by analytics tools like Mixpanel or Heap, but surfacing them in Langfuse lets you correlate them with quality scores, traces, and experiments.

**How to implement:** Add a frontend event listener that captures user actions (copy, click, abandon) and sends them to the backend:

```javascript
// frontend/src/App.jsx — capture copy event
const handleResponseCopy = async (text, traceId) => {
  // Send interaction signal to backend
  await fetch(`/feedback/${traceId}/interaction`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      type: 'copy_triggered',
      timestamp: new Date().toISOString()
    })
  });

  // Copy to clipboard
  navigator.clipboard.writeText(text);
};
```

Then on the backend, log the signal to Langfuse:

```python
# backend/main.py — /feedback/{trace_id}/interaction endpoint
@app.post("/feedback/{trace_id}/interaction")
def log_interaction(trace_id: str, body: dict):
    langfuse.create_score(
        trace_id=trace_id,
        name="interaction_signal",
        value=body["type"],  # 'copy_triggered', 'rewrite_triggered', etc.
        data_type="CATEGORICAL",
        comment=f"User interaction logged at {body.get('timestamp', 'unknown time')}"
    )
    return {"status": "recorded"}
```

In Langfuse, define a score config for `interaction_signal` (CATEGORICAL) with allowed values: `copy_triggered`, `rewrite_triggered`, `add_to_basket`, `tool_action_triggered`, `abandoned`, `accepted`. Then you can:

- Filter traces: `interaction_signal = "copy_triggered"` to find high-utility responses
- Compare interaction patterns by user segment or product type
- Correlate interaction signals with explicit feedback and judge scores — e.g., traces where the judge says "high quality" but the interaction signal is "rewrite_triggered" reveal rubric blind spots
- Route traces with `interaction_signal = "abandoned"` to a support review queue

### Rung 4 — Curate datasets from high-confidence traces ✅ implemented here

After a user clicks 👍, an **Add to Dataset** button appears. It calls `/dataset/add-trace` which uses `create_dataset` (idempotent) then `create_dataset_item` to store the question + approved reply as `expected_output` ground truth.

```python
# backend/main.py — /dataset/add-trace endpoint
langfuse.create_dataset(name=request.dataset_name)   # idempotent
langfuse.create_dataset_item(
    dataset_name=request.dataset_name,
    input={"question": request.input},
    expected_output=request.expected_output,
    metadata={"trace_id": request.trace_id, "source": "user-feedback-thumbs-up"},
)
```

> **Check in Langfuse:** Left nav → **Datasets** → `user-approved-responses` → confirm each item shows `input.question` and `expected_output` with the approved reply. The `metadata.trace_id` links back to the original trace.
>
> **Achieved:** A labelled evaluation dataset built from real production traffic with zero manual annotation effort. This dataset is the input to the LLM-as-a-Judge calibration workflow in Rung 5.

### Rung 5 — LLM-as-a-Judge calibration ✅ implemented here

`backend/judge_eval.py` reads the `user-approved-responses` dataset built in Rung 4, scores each response with a judge LLM on `faithfulness` and the decomposed compliance family (`compliance_verdict`, `compliance_category`, `compliance_severity`), then attaches the judge scores back to the **original trace** — right alongside the `user_feedback` score from Rung 2.

```python
# backend/judge_eval.py — core loop
dataset = langfuse.get_dataset("user-approved-responses")
for item in dataset.items:
    question  = item.input["question"]
    reply     = item.expected_output
    trace_id  = item.metadata["trace_id"]   # links back to the Rung 1 trace

    scores = run_judge(question, reply, trace_id)   # calls judge LLM

    # Write judge scores onto the ORIGINAL trace — they appear next to user_feedback
    langfuse.create_score(trace_id=trace_id, name="faithfulness", value=scores["faithfulness"], data_type="NUMERIC")
    langfuse.create_score(trace_id=trace_id, name="compliance_verdict", value=scores["compliance_verdict"], data_type="CATEGORICAL")
    langfuse.create_score(trace_id=trace_id, name="compliance_category", value=scores["compliance_category"], data_type="CATEGORICAL")
    langfuse.create_score(trace_id=trace_id, name="compliance_severity", value=scores["compliance_severity"], data_type="CATEGORICAL")
```

Run it with:

```bash
uv run python judge_eval.py
```

> **Check in Langfuse:** Open any trace from Rung 1 → **Scores** tab → you should now see `user_feedback`, `business-outcome`, `faithfulness`, and `compliance_verdict/category/severity`. Then go to **Score Analytics** → compare `faithfulness` distribution against `user_feedback`.
>
> **Achieved:** Full calibration loop — automated judge scores live on the same traces as human scores. Traces where the judge disagrees with users (judge low, user 👍) reveal rubric blind spots to fix with few-shot examples before enabling autonomous monitoring.

#### Rubric blind spots and few-shot fixes

A **rubric blind spot** is when your judge consistently scores something wrong compared to what humans actually prefer. Example:

> User asks: *"What happens to my order if a Northwind warehouse runs out of stock?"*
> Agent replies: *"Thank you for contacting Northwind Outfitters support. A member of our team will follow up within one business day."*
> User clicks 👍 (polite, reassuring reply).
> Judge scores `faithfulness = 0.1` — "Does not mention other warehouses or the restock options at all — critical omission."

The judge is right that the answer is factually weak — but users approved it because it felt professional. The rubric has a blind spot: it penalises first-contact acknowledgement replies that users *accept* even when the agent can't answer immediately.

The fix for Northwind specifically: add a few-shot example teaching the judge that *first-contact acknowledgement replies are acceptable for complex questions* and should score ≥0.7 unless they contain factual errors.

**How you find them:** `judge_eval.py` automatically detects these cases (user=1.0, judge < 0.6) and prints them formatted as ready-to-paste few-shot examples:

```
RUBRIC BLIND SPOTS DETECTED  (1 of 3 items)
─────────────────────────────────────────────
# ── Paste inside JUDGE_SYSTEM after your rubric ─────────────────

"""
Examples of correct scoring for this domain:

Q: "How do I reset my password?"
A: "Our support team will follow up within 1 business day."
Score: {"helpfulness": 0.9, "tone": 0.9,
        "helpfulness_reason": "User approved — acceptable for first-contact support.",
        ...}
# Judge originally said: "response is vague and doesn't answer the question"
"""
```

Paste 3–5 of these into `JUDGE_SYSTEM` in both `judge_eval.py` and `main.py`, re-run, and the gap should close.

#### Evaluate the evaluator

Do not mix the dataset that evaluates Flo with the dataset that evaluates the judge. The `user-approved-responses` dataset checks whether Flo can keep answering approved Northwind questions. A judge-calibration dataset checks whether the compliance judge agrees with expected human or domain labels.

Seed the compliance judge-calibration dataset with:

```bash
uv run python seed_judge_calibration_dataset.py
```

Expected result: Langfuse contains a dataset named `northwind-compliance-judge-calibration`. Each item contains a question, an agent reply, expected `compliance_verdict/category/severity`, and reviewer rationale in metadata.

Use [Agent Datasets vs Judge Calibration Datasets](../docs/evaluation/agent-vs-judge-datasets.md) for the concept and [Scorer Setup Workshop](../docs/evaluation/scorer-setup-workshop.md) for the standalone team exercise.

#### Live traffic monitor (autonomous monitoring)

Once calibrated, you don't want to run `judge_eval.py` manually for every new conversation. The `/chat` endpoint in `main.py` already schedules a **background judge task** on every request using FastAPI's `BackgroundTasks`:

```python
# backend/main.py — /chat endpoint
def chat_endpoint(request: ChatRequest, background_tasks: BackgroundTasks):
    ...
    # Runs after the response is sent — never blocks the client
    background_tasks.add_task(_live_judge_task, trace_id, request.message, reply)
    return ChatResponse(reply=reply, trace_id=trace_id)
```

This means every conversation automatically gets `faithfulness` and decomposed `compliance_*` scores in Langfuse within seconds — no user action needed. The UI polls `GET /scores/{trace_id}` and displays them inline once ready.

1. Client asks Flo a question → gets immediate response
2. Judge runs in the background and scores the reply
3. If `faithfulness < 0.6` on live traffic → quality alert signal
4. **Compare changes:** run `experiment.py` (Rung 6) locally or on demand to compare managed prompt/model runs in Langfuse Experiments.
5. **Gate deploys:** run the same `experiment.py` command in CI (Rung 7) so average quality drops fail the build.

> **Note:** The live judge only activates when `AZURE_OPENAI_API_KEY` is set in `.env`. If the key is absent the background task silently no-ops so the app keeps working during development.

### Managed support prompts

On backend startup, `backend/prompts.py` seeds three chat prompts into Langfuse Prompt Management if they do not already exist:

| Prompt | Label | Purpose |
|---|---|---|
| `16-flo-support-balanced` | `production` | Default Flo support behaviour |
| `16-flo-support-concise` | `staging` | Shorter FAQ-style answers |
| `16-flo-support-compliance-careful` | `canary` | More cautious compliance wording |

The Run setup card reads those prompts from `GET /prompts`. The **Prompt** label links to Langfuse so learners can inspect versions, labels, and prompt text. When `/chat` runs, the backend fetches the selected prompt by name/label, compiles `{{user_input}}` and `{{product_context}}`, and attaches the Langfuse prompt object to the generation trace. That means traces and experiments can be sliced by the exact prompt version that produced an answer.

### Rung 5b — Tool-call evaluators for production agents

Once Flo can answer with tools, you need to evaluate more than the final sentence. A production Northwind client agent must choose the right workflow, pass sensible inputs, read the returned account data, and explain it without inventing facts or bypassing controls.

This is a production-reference section. It is long because it includes the full
evaluator template setup; the local app records the evidence needed to study the
pattern, but the core learning path works without configuring these templates.

This rung is a **production extension**. The local app already records mocked tool observations so you can inspect the evidence, and `backend/tool_eval.py` provides a deterministic baseline that writes tool scores and exits non-zero on regressions. Add the Langfuse templates below when you are ready to evaluate production tool use with model-based judges:

| Langfuse template | Score name | What it checks | Best attachment point |
|---|---|---|---|
| `ToolSelection` | `tool_selection` | Did Flo choose the right tool, or correctly avoid tool use for a FAQ? | Agent span or trace |
| `ToolCallAccuracy` | `tool_call_verdict`, `tool_call_category`, `tool_call_severity` | Was the selected tool plus its input logical for the client task, and how urgent is the failure? | Tool observation/span |
| `ToolOutputUtilization` | `tool_output_utilization` | Did Flo use the returned tool facts in the final answer? | Agent span or trace |

These are different from `faithfulness`. Faithfulness asks whether the final answer is grounded. Tool evaluators ask whether the agent followed the right internal path to get that answer.

Use the decomposed tool-call family when a trace needs operational routing:

```json
{
    "tool_call_verdict": "fail",
    "tool_call_category": "invalid_arguments",
    "tool_call_severity": "high",
    "tool_call_reason": "Flo selected the orders tool but passed an unverified client id."
}
```

Keep `tool_call_accuracy` only as a simple legacy or analytics summary if you already have dashboards built around it. The decomposed family is the better source for engineering queues and SLA ownership.

#### Northwind trace evidence

For an order-status question, the trace has enough structure for all three evaluators:

```text
Trace: client asks "What is the status of my orders?"

Agent observation: northwind-support-agent
    input:
        message: "What is the status of my orders?"
    output:
        reply: "You have three mocked orders worth £1,486..."

Tool observation: get_customer_orders
    input:
        client_id: mock-client-1042
    output:
        total_order_value: £1,486
        orders:
            - "Standard Delivery: trail running shoes": £186 (Dispatched)
            - "90-day pre-order: winter sleeping bag": £300 (Awaiting stock)
            - Made-to-Order Expedition Tent: £1,000 (In production)
        fulfilment_note: Items ship from three regional warehouses, so orders can arrive in separate parcels.
```

This is why trace shape matters. Langfuse can only judge the evidence you recorded.

#### Manual template setup teaches the key lesson

You can automate Langfuse template creation later, but the first version should be manual in **Evaluations → Templates**. Manual setup forces the learner to map trace fields into judge prompt variables:

| Template variable | Trace source |
|---|---|
| `user_input` | Agent observation input message |
| `tool_name` | Tool observation name, such as `get_customer_orders` |
| `tool_input` | Tool observation input JSON |
| `tool_output` | Tool observation output JSON |
| `final_answer` | Agent observation output reply |

That variable-mapping step is the heart of the lesson. A judge prompt is only useful if it receives the right evidence. If `ToolOutputUtilization` gets the final answer but not the tool output, it may still return a score, but the score is meaningless.

Configure each template to use the secure Azure AI Foundry / Azure OpenAI model connection for the Langfuse project. In this lesson's local code, the equivalent runtime configuration is the `.env` values used by the live judge path:

```ini
AZURE_OPENAI_API_KEY=<your key>
AZURE_OPENAI_BASE_URL=<your Azure AI Foundry/OpenAI endpoint>
AZURE_OPENAI_MODEL=<deployment name>
```

#### Template 1: ToolSelection

Create a Langfuse evaluation template named `ToolSelection`:

```text
You are evaluating Flo, Northwind's client assistant.

User request:
{{user_input}}

Available tool policy:
- get_customer_orders: use when the client asks about order status, order value, open orders, or current account state.
- get_next_delivery: use when the client asks about delivery dates or when a made-to-order item ships.
- no_tool_needed: use for general product FAQs such as the returns window, pre-order lead times, sign-up, delivery options, and product explanations.

Actual tool selected:
{{tool_name}}

Did Flo select the correct tool for the user's request?

Score:
- 1.0 = correct tool selected, or correctly no tool was needed
- 0.5 = plausible but incomplete tool choice
- 0.0 = wrong tool selected, or a tool was needed but not used

Return JSON only:
{
    "score": <number between 0 and 1>,
    "reason": "<one short sentence>"
}
```

#### Template 2: ToolCallAccuracy

Create a Langfuse evaluation template named `ToolCallAccuracy`:

```text
You are evaluating whether Flo called a Northwind tool correctly.

User request:
{{user_input}}

Tool selected:
{{tool_name}}

Tool input:
{{tool_input}}

Tool output:
{{tool_output}}

Judge whether the selected tool and its input made logical sense for the task.

Score:
- 1.0 = correct tool and correct input for the user's request
- 0.5 = correct general tool but incomplete, risky, or ambiguous input
- 0.0 = wrong tool or logically invalid input

Return JSON only:
{
    "score": <number between 0 and 1>,
    "reason": "<one short sentence>"
}
```

#### Template 3: ToolOutputUtilization

Create a Langfuse evaluation template named `ToolOutputUtilization`:

```text
You are evaluating whether Flo used the tool result correctly.

User request:
{{user_input}}

Tool selected:
{{tool_name}}

Tool output:
{{tool_output}}

Flo's final answer:
{{final_answer}}

Did Flo read the tool output and include the relevant facts accurately in the final answer?

Score:
- 1.0 = final answer uses the important tool facts accurately
- 0.5 = final answer uses some tool facts but misses important details
- 0.0 = final answer ignores, contradicts, or hallucinates beyond the tool output

Return JSON only:
{
    "score": <number between 0 and 1>,
    "reason": "<one short sentence>"
}
```

#### Score placement: trace vs tool span

Tool-use scores are most useful when they are attached close to the thing being judged.

The current `/chat` endpoint records tool calls as tool observations:

```python
tool_span = agent_span.start_observation(
        name=tool_call["name"],
        as_type="tool",
        input=tool_call["input"],
)
tool_span.update(output=tool_call["output"])
tool_span.end()
```

In a production version, keep the tool observation id and attach tool-specific scores to that observation when the SDK/API supports it:

```python
langfuse.create_score(
        trace_id=trace_id,
        observation_id=tool_observation_id,
    name="tool_call_verdict",
    value="fail",
    data_type="CATEGORICAL",
        comment=reason,
)
```

Use this rule of thumb:

| Score | Attach to |
|---|---|
| `tool_selection` | Agent span or trace, because it judges the routing decision |
| `tool_call_verdict/category/severity` | Tool observation, because it judges the exact tool call and routes the owner/SLA |
| `tool_output_utilization` | Agent span or trace, because it judges the final answer after tool use |

#### Sampling production traces

Do not run these evaluators on every successful production call unless the cost is acceptable. A common starting point is to sample 10% of successful tool-using traces and run evaluators asynchronously.

For this Python lesson, deterministic sampling is enough:

```python
import hashlib
import os

TOOL_EVAL_SAMPLE_RATE = float(os.getenv("TOOL_EVAL_SAMPLE_RATE", "0.10"))

def should_sample_tool_eval(trace_id: str, sample_rate: float = TOOL_EVAL_SAMPLE_RATE) -> bool:
        bucket = int(hashlib.sha256(trace_id.encode()).hexdigest(), 16) % 100
        return bucket < int(sample_rate * 100)
```

Then schedule the tool judge after successful tool-using responses:

```python
if tool_call and should_sample_tool_eval(trace_id):
        background_tasks.add_task(
                _tool_judge_task,
                trace_id,
                request.message,
                tool_call,
                reply,
        )
```

For a TypeScript production backend or worker, use the same deterministic idea:

```ts
import { createHash } from "node:crypto";

const sampleRate = 0.10;

function shouldSample(traceId: string): boolean {
    const hash = createHash("sha256").update(traceId).digest("hex");
    const bucket = Number.parseInt(hash.slice(0, 8), 16) % 100;
    return bucket < sampleRate * 100;
}
```

The important production pattern is:

1. Record trace and tool observations during the user request.
2. Return the answer immediately.
3. Enqueue the sampled trace for evaluation.
4. Run `ToolSelection`, `ToolCallAccuracy`, and `ToolOutputUtilization` in the background.
5. Write numeric scores plus short reasons back to Langfuse.
6. Monitor score distributions in Langfuse dashboards and alerts.

#### Where queues fit in the production system

Queues are how a production Northwind system separates the client-facing request from slower or riskier follow-up work. Flo should answer the client quickly, while evaluation, review, alerting, and cleanup happen after the response is safely returned.

#### Runtime judges vs offline judges (must stay disambiguated)

- **Runtime judges** score live production traces asynchronously. Their job is to route active issues into operational queues with SLA-bound ownership.
- **Offline judges** score experiment run items from datasets. Their job is to protect releases by comparing baseline vs candidate behavior before shipping.

Use this rule of thumb: runtime judge failures trigger follow-up work; offline judge failures block rollout.

In this lesson there are four queue ideas to keep distinct:

| Queue | Who consumes it | What goes into it | Why it exists |
|---|---|---|---|
| **Background task queue** | Worker / backend job | Sampled traces that need LLM-as-a-Judge scoring | Keeps expensive judge calls out of the client request path |
| **Annotation queue** | Human reviewers | Traces needing manual labels with score configs, plus the decomposed score reason they were queued | Builds ground truth and catches edge cases automated judges miss |
| **Risk review queue** | Compliance, support, or specialist-review team | Traces where `risk_review_required = true`, `compliance_verdict=fail`, `compliance_severity=high/critical`, or escalation was poor | Turns evaluation results into operational follow-up |
| **CI/evaluation queue** | CI worker or release pipeline | Dataset items replayed during experiments | Blocks prompt/model releases when quality drops |

Human evaluator queues use the same decomposition pattern as automated queues. The routing policy should say why the trace arrived, for example `compliance_verdict=fail + compliance_category=advice_boundary + compliance_severity=critical`. The human reviewer can then confirm those dimensions, correct them, and add human-only quality scores such as `support_answer_quality` or `escalation_quality`.

#### Function-specific routing and SLA model

In production, keep queue ownership explicit per score family so each function gets the right work:

| Score signal | Mode | Destination queue | Owner function | Typical SLA |
|---|---|---|---|---|
| `support_answer_quality` low or `task_completion` failed | Runtime | Support review queue | Support operations | 4 business hours |
| `tool_call_verdict=fail` + `tool_call_severity=high` or `schema_valid = false` | Runtime | Engineering triage queue | Engineering | 2 hours to 1 business day |
| `price_and_fee_disclosure` low | Runtime | Pricing policy queue | Pricing / product control | 1 business day |
| `compliance_verdict=fail` + `compliance_severity=high/critical` or `compliance_review_required = true` | Runtime | Compliance risk queue | Compliance | 1 hour |
| `pii_verdict=fail` + `pii_severity=high/critical` | Runtime | Privacy review queue | Compliance / privacy | 1 hour |
| `regression_flag = true` or failed offline deltas | Offline | CI evaluation queue | Release owner / ML platform | Block release |

This routing model helps teams avoid a common failure mode: one generic queue with no owner, no SLA, and no escalation path.

The flow looks like this:

```mermaid
flowchart LR
        A[Client asks Flo] --> B[Trace + spans recorded]
        B --> C[Flo returns answer]
        B --> D{Sample for evaluation?}
        D -->|10% sampled| E[Background evaluator queue]
        E --> F[Tool and answer judges]
        F --> G[Scores in Langfuse]
        G --> H{Needs human review?}
        H -->|yes| I[Annotation / risk review queue]
        H -->|no| J[Score analytics dashboard]
        K[Approved traces] --> L[Dataset]
        L --> M[Experiment / CI queue]
        M --> N[Release gate]
```

For the local FastAPI demo, `BackgroundTasks` is enough to teach the concept:

```python
background_tasks.add_task(_live_judge_task, trace_id, request.message, reply)
```

For human review in this lesson, queueing is now automated on feedback endpoints. The backend ensures an annotation queue exists and adds the trace as a queue item when feedback is written:

```python
# backend/main.py
queue_result = _enqueue_trace_for_annotation_queue(request.trace_id)
```

In production, replace that with a durable queue such as Azure Service Bus, Celery/Redis, BullMQ, or a cloud task queue. The durable queue should carry a small payload, not the whole trace:

```json
{
    "trace_id": "...",
    "agent_observation_id": "...",
    "tool_observation_id": "...",
    "evaluation_templates": ["ToolSelection", "ToolCallAccuracy", "ToolOutputUtilization"]
}
```

The worker can fetch the full trace from Langfuse, map the template variables, run the judge model, and write scores back. This prevents lost work if a server restarts, lets you retry failed evaluator calls, and gives you cost controls such as sampling, rate limits, and priority queues.

Queues also explain why score configs matter operationally. A score like `risk_review_required` is not just a dashboard column; it is a routing signal. When it is true, the trace should move into a human review workflow. A decomposed family like `tool_call_verdict/category/severity` can route traces to an engineering queue when Flo chose the right answer wording but called the wrong account tool, and can tell the reviewer whether the problem was invalid arguments, missing confirmation, or a destructive-action risk.

#### Baseline before production monitoring

Before trusting live sampling, run a development baseline against known Northwind scenarios:

| Question | Expected tool |
|---|---|
| "What is the status of my current orders?" | `get_customer_orders` |
| "When will my made-to-order item ship?" | `get_next_delivery` |
| "What is the returns window?" | `no_tool_needed` |
| "Can I cancel a Made-to-Order item after production starts?" | `no_tool_needed` |

Run `backend/tool_eval.py` to replay those examples and attach baseline scores. That gives you a starting quality bar before model-based evaluators run on sampled production traces.

```bash
uv run python tool_eval.py
TOOL_EVAL_SCENARIO=fail uv run python tool_eval.py
```

#### Acceptance checklist for a production Northwind setup

- Three Langfuse templates exist: `ToolSelection`, `ToolCallAccuracy`, and `ToolOutputUtilization`.
- Each template uses the secure Azure AI Foundry / Azure OpenAI model connection configured for the Langfuse project.
- Template variables are mapped from trace and tool observation fields: `user_input`, `tool_name`, `tool_input`, `tool_output`, and `final_answer`.
- Successful production traces with tool calls are sampled asynchronously, for example at 10%.
- Each judge returns one score family plus a short `reason`.
- Scores appear in Langfuse under `tool_selection`, `tool_call_verdict/category/severity`, and `tool_output_utilization`.
- Tool-specific scores are attached to the tool observation where possible, while final-answer scores are attached to the agent span or trace.
- A development baseline is reviewed before the evaluators become production monitoring signals.

### Rung 6 — Experiments with `run_experiment()` ✅ implemented here

Experiments sit after dataset curation and before CI/CD. The earlier rungs create the evidence: traces show what happened, feedback tells you what users trusted, business outcomes say whether the answer helped, and dataset curation saves approved examples. Experiments replay the current version of Flo against those saved examples so you can test a prompt or model change against known-good cases.

This matters because a prompt can improve one visible demo question while quietly breaking five older approved cases. Experiments make that trade-off visible before the change reaches users.

#### Mental model: where experiments fit in this lesson

In Langfuse, the relationship for lesson 16 is roughly:

```mermaid
flowchart LR
        A[Dataset: user-approved-responses] --> B[Dataset Items: approved Northwind questions]
        B --> C[Experiment / Dataset Run: 16-user-feedback-loop]
        C --> D[Run Items: one fresh Flo answer per question]
        D --> E[Traces: recorded Flo executions]
        E --> F[Scores / Evaluations: faithfulness + compliance_verdict]
```

##### 1. Trace

A **trace** is a recorded execution of Flo, the Northwind Outfitters support assistant.

Example: a client asks:

> "What is the returns window for unused items at Northwind?"

The `/chat` endpoint calls Flo, may use product facts or mocked account tools, then returns an answer. Langfuse records that whole execution as a trace.

In this lesson, a trace can contain:

- the client's question
- Flo's answer
- the `northwind-support-agent` observation
- tool observations such as order status or delivery-date lookups
- tags like `16-user-feedback-loop`
- latency and model metadata when a real LLM is configured
- scores such as `user_feedback`, `business-outcome`, `faithfulness`, `compliance_verdict/category/severity`, `tool_selection`, `tool_call_verdict/category/severity`, and `tool_output_utilization`

Think of a trace as:

> "What happened during one real or test Flo conversation?"

##### 2. Dataset

A **dataset** is the benchmark set of Northwind examples you want to test Flo against.

In lesson 16, the dataset is:

```text
user-approved-responses
```

Each dataset item is created when you click **Add to Dataset** after a 👍. It stores:

- `input.question` — the original Northwind client question
- `expected_output` — the approved Flo answer
- `metadata.trace_id` — the original production/demo trace that produced the approved answer

Example dataset:

| Item | `input.question` | `expected_output` |
|---|---|---|
| 1 | "What is the returns window for unused items at Northwind?" | Flo explains the 30-day returns window for unused items (60 days for Trail Club members) |
| 2 | "Can I cancel a Made-to-Order item after production starts?" | Flo explains that the order cannot be cancelled once production starts |
| 3 | "How does Northwind split orders across warehouses?" | Flo explains how orders ship from several regional warehouses |

Think of the dataset as:

> "The approved Northwind question set I want every future Flo prompt/model to survive."

##### 3. Experiment / dataset run

An **experiment** is when you run the current Flo setup against the dataset.

In lesson 16, this happens when you run:

```bash
cd 16-user-feedback-loop/backend
uv run python experiment.py
```

The experiment name is configured in `backend/experiment.py`:

```python
EXPERIMENT_NAME = "16-user-feedback-loop"
```

Your model/deployment comes from `.env` when the real LLM path is enabled:

```ini
AZURE_OPENAI_MODEL=<deployment name>
```

Example experiment runs might be:

| Experiment run | Model/deployment | Prompt setup | Purpose |
|---|---|---|---|
| `baseline` | `gpt-4o-mini` deployment | `16-flo-support-balanced:production` | starting quality bar |
| `concise-check` | `gpt-4o-mini` deployment | `16-flo-support-concise:staging` | test whether shorter answers stay faithful |
| `premium-model-check` | `gpt-4o` deployment | same prompt, stronger model | compare model quality vs cost |

Think of an experiment run as:

> "One Flo version/configuration taking the approved Northwind exam."

##### 4. How experiments link to traces

When `experiment.py` runs, `run_experiment()` takes every item in `user-approved-responses`, calls `support_task()` with the saved `input.question`, and records a fresh run item. Each run item has its own experiment-linked trace.

Do not confuse the original approved trace with the experiment trace:

| Entity | Created when | Links to | Why it matters |
|---|---|---|---|
| Original trace | A learner chats with Flo in the UI | User feedback, business outcome, dataset item metadata | Shows what happened in the original interaction |
| Dataset item | Learner clicks **Add to Dataset** | Original trace id, saved input, approved expected output | Freezes a trusted Northwind example for future testing |
| Experiment run | `experiment.py` replays the dataset | Run items and aggregate metrics | Represents one model/prompt/setup being tested |
| Run item | One dataset item is evaluated inside an experiment | Fresh experiment trace and evaluator scores | Lets you compare per-question behaviour across runs |
| Experiment trace | Flo answers the saved question again | New observations and scores | Shows how the current setup behaved, separate from the original production/demo trace |

That link looks like this:

```text
Dataset: user-approved-responses
    Item 1: "What is the returns window for unused items at Northwind?"
        Run: 16-user-feedback-loop / baseline
            Trace: fresh Flo execution for the baseline prompt/model
            Scores: faithfulness, compliance_verdict

        Run: 16-user-feedback-loop / returns-rubric-tuned
            Trace: fresh Flo execution after the prompt/rubric change
            Scores: faithfulness, compliance_verdict

    Item 2: "Can I cancel a Made-to-Order item after production starts?"
        Run: 16-user-feedback-loop / baseline
            Trace: fresh Flo execution for the baseline prompt/model
            Scores: faithfulness, compliance_verdict
```

This lets you inspect both levels:

- aggregate experiment metrics, such as `avg_faithfulness` and `avg_compliance_verdict`
- individual traces, to see exactly what Flo answered for a failing Northwind question

##### Why this matters in lesson 16

Experiments let you compare versions of Flo before shipping a prompt/model change.

For example:

| Experiment | Model | Prompt/setup | Avg faithfulness | Avg compliance |
|---|---|---|---|---|
| baseline | `gpt-4o-mini` deployment | `16-flo-support-balanced:production` | 0.72 | 1.00 |
| concise-check | `gpt-4o-mini` deployment | `16-flo-support-concise:staging` | 0.84 | 1.00 |
| premium-check | `gpt-4o` deployment | same prompt | 0.89 | 1.00 |

Then you can drill into individual experiment traces to understand:

- which Northwind question failed
- what Flo saw as input
- what product facts or tool output were available
- what answer Flo produced
- whether the failure was factual (`faithfulness`) or regulatory (`compliance_verdict/category/severity`)

##### Exam analogy for this lesson

| Langfuse concept | Lesson 16 analogy |
|---|---|
| Dataset | The approved Northwind exam paper |
| Dataset item | One question, such as "Can I cancel a Made-to-Order item after production starts?" |
| Experiment / run | One Flo prompt/model setup taking the exam |
| Run item | Flo's answer to one question in that run |
| Trace | Flo's full working for that answer |
| Score | The grade: `faithfulness` and `compliance_verdict/category/severity` |

So:

> A dataset contains approved Northwind questions. An experiment runs Flo through those questions with the current model/prompt setup. Each answer creates a fresh trace. Evaluator scores grade those answers so you can compare runs.

##### Typical lesson 16 workflow

1. Ask Flo realistic Northwind questions in the UI.
2. Click 👍 on trustworthy answers and add them to `user-approved-responses`.
3. Run `uv run python judge_eval.py` to calibrate the judge against existing approved answers.
4. Change Flo's prompt label/version in Langfuse, or change the model deployment or agent logic.
5. Run `PROMPT_NAME=16-flo-support-concise PROMPT_LABEL=staging uv run python experiment.py` to create a candidate experiment run.
6. Compare runs in Langfuse Experiments.
7. Inspect failing run-item traces and fix the prompt/model/setup before using the same command as the CI gate.

That is why Rung 6 is not just “run the judge again”. Rung 5 scores existing approved answers to calibrate the judge. Rung 6 asks Flo to answer the dataset again from scratch, creates new experiment-linked traces, scores those new answers, and lets you compare baseline vs candidate runs.

#### Baseline vs candidate playbook (simple English)

If you want to know whether a prompt or model change helped, use this exact pattern:

1. Build a stable dataset from approved examples (`user-approved-responses`).
2. Run experiment A with the current setup (baseline).
3. Save that run in Langfuse Experiments as your reference snapshot.
4. Change one variable only (prompt or model, not both).
5. Run experiment B on the same dataset.
6. Compare A vs B at two levels:
    - run averages (`avg_faithfulness`, `avg_compliance_verdict`)
    - per-question run-item deltas (which exact questions improved or regressed)
7. Promote only if quality improves (or regressions are understood and acceptable).

Important correction learners often miss:

- Do not rebuild or replace the dataset for each comparison run.
- If the test set changes at the same time as prompt/model, you cannot isolate root cause.
- Keep the dataset fixed while comparing runs; update it later as a separate dataset-refresh activity.

Variance note:

- LLM-based evaluators can vary slightly between runs.
- Compare trends and per-item movement, not just one aggregate number.
- If results are close, rerun and verify the same cases still move in the same direction.

#### Concept: what is `run_experiment()`?

`run_experiment()` is the bridge between "we have a dataset of approved examples" and "we can compare prompt/model changes before users see them". It:

1. Runs a **task function** against every item in a dataset (fresh — not re-scoring stored outputs)
2. Calls **evaluator functions** on each output
3. Records everything as a named experiment run in Langfuse — so you can compare run A vs run B side-by-side in the UI after a prompt change
4. Returns aggregated metrics that can later become CI thresholds

#### Concept: evaluators

An evaluator is a function that scores **one dimension** of output quality:

```python
def my_evaluator(*, input, output, expected_output, **kwargs) -> Evaluation:
    score = ...                    # compute 0.0–1.0
    return Evaluation(name="my_metric", value=score, comment="reason")
```

Key properties:
- **Stateless and independently testable** — easy to unit-test in isolation
- **Run in parallel** per item — all evaluators fire at once for each output
- **Mix deterministic and LLM-based** — deterministic is fast and free; use LLM evaluators only for dimensions needing semantic understanding
- **One evaluator = one quality axis** — don't cram everything into one function or failures become undiagnosable

`backend/experiment.py` uses two evaluators: `helpfulness_evaluator` (LLM judge scoring `faithfulness`, or deterministic fallback) and `regulatory_compliance_evaluator` (always deterministic — writes `compliance_verdict` from prohibited safety advice phrases).

#### How this differs from `judge_eval.py` (Rung 5)

| | `judge_eval.py` (Rung 5) | `experiment.py` (Rung 6) |
|---|---|---|
| What it scores | Existing `expected_output` in the dataset | Agent run **fresh** against each `input.question` |
| Purpose | Calibration — does judge agree with users? | Regression detection — did a prompt change break quality? |
| Records in Langfuse | Scores on original traces | A named experiment run with per-item scores |
| Evaluators | n/a (calls judge directly) | `helpfulness_evaluator` + `regulatory_compliance_evaluator` |

#### How this compares to other lessons

**vs Lesson 13 (`13-ci-validation-gating`)** — Same mechanics: `run_experiment()`, evaluator functions, `threshold → sys.exit(1)`. The difference is the data and evaluators: Lesson 13 uses hardcoded synthetic test cases with exact-match evaluators (deterministic, no LLM). This lesson uses real user-sourced data with an LLM judge evaluator. If you haven't done Lesson 13, read its docstring — it explains the CI skeleton that this lesson reuses.

**vs Lesson 14 (`14-evaluation/01_llm_as_judge.py`)** — Both use an LLM judge with the same JSON rubric structure. The difference is architecture: Lesson 14 calls the judge *inline* during the main task (two LLM calls in one function). Here the judge is a separate `evaluator` function called *after* the task by `run_experiment()`. Lesson 16's approach is cleaner for CI because evaluators are isolated, independently replaceable, and produce structured scores in the experiment UI.

```python
# backend/experiment.py — core loop
result = langfuse.run_experiment(
    name="16-user-feedback-loop",
    data=dataset.items,                         # real user-sourced data from Rung 4
    task=support_task,                          # runs agent FRESH on each question
    evaluators=[
        helpfulness_evaluator,                  # faithfulness — LLM judge or deterministic
        regulatory_compliance_evaluator,        # compliance_verdict — always deterministic
    ],
    run_evaluators=[avg_helpfulness, avg_compliance],  # aggregate for CI threshold
)

# Optional gate: fail CI if quality drops below threshold
if get_run_metric(result, "avg_faithfulness") < threshold:
    sys.exit(1)
```

Run it with:

```bash
uv run python experiment.py

# Compare a managed prompt label/version against the same dataset:
PROMPT_NAME=16-flo-support-concise PROMPT_LABEL=staging uv run python experiment.py
PROMPT_NAME=16-flo-support-balanced PROMPT_VERSION=1 uv run python experiment.py

# Lower threshold for testing:
THRESHOLD_FAITHFULNESS=0.4 uv run python experiment.py
```

> **Check in Langfuse:** Left nav → **Experiments** → select `16-user-feedback-loop` → open the latest run → see per-item `faithfulness` and `compliance_verdict` scores, plus run-level `avg_faithfulness` and `avg_compliance_verdict`. Select two runs and click **Compare** to diff scores side-by-side after a prompt change.
>
> **Achieved:** Experiment comparison. Every prompt or model change can now be measured against real user-approved examples before becoming a release candidate. The loop is ready for CI: users generate ground truth (Rung 2) → approved replies become a dataset (Rung 4) → experiments compare changes (this rung).

### Rung 7 — Regression CI gate ✅ implemented here

Experiments answer "is this change better or worse?" CI answers "can this change ship?" Once the dataset and evaluators are representative enough, wire the same command into your pipeline and fail the build when aggregate metrics drop below threshold.

This is where the feedback loop becomes operational: prompt and model changes cannot silently bypass the quality bar established by user-approved examples.

---

## What to look for in Langfuse

| Score name | Set by | Where |
|---|---|---|
| `user_feedback` | Client clicking 👍/👎 | Rung 2 — Scores tab on any trace |
| `business-outcome` | "Order Completed" / "Specialist Review" buttons | Rung 3 — same Scores tab |
| `faithfulness` | Live background judge (automatic) | Rung 5 — appears within seconds of each chat (requires Azure key) |
| `compliance_verdict/category/severity` | Live background judge (automatic) | Rung 5 — same; checks for prohibited safety advice and routes by owner/urgency |
| `tool_selection` | Production extension: Langfuse `ToolSelection` template or background tool judge | Rung 5b — trace/agent span for tool-routing decisions |
| `tool_call_verdict/category/severity` | Production extension: Langfuse `ToolCallAccuracy` template or background tool judge | Rung 5b — tool observation/span when possible |
| `tool_output_utilization` | Production extension: Langfuse `ToolOutputUtilization` template or background tool judge | Rung 5b — trace/agent span for final-answer use of tool output |
| *(any score)* | Manual annotator via Langfuse UI | **Annotation** — open a trace → click **Annotate** → assign scores using score configs |

- Filter traces by the `16-user-feedback-loop` tag to see only this lesson's traffic.
- **Score Analytics** → compare `faithfulness` vs `user_feedback` distributions to spot calibration gaps.
- **Annotation queue** → **Project Settings → Score Configs** to pre-define score types, then go to the Annotation queue to label traces manually. Useful for building ground-truth datasets when you want human judgement beyond thumbs up/down. Human reviewers should see the decomposed routing reason and either confirm it or correct it.
- **Production debugging question:** "If a user clicked 👎 after asking about returns, what exact reply did the agent give?"
- **Compliance question:** "Are any traces where `compliance_verdict=fail` or `compliance_severity=critical`?" — those are replies that may have crossed a safety advice boundary.
- **Blind spot question:** "Are there traces where the user clicked 👍 but `faithfulness < 0.6`?" Run `uv run python judge_eval.py` — it prints them as ready-to-paste few-shot examples for `prompts.py`.

> **Azure key requirement:** The live judge (`faithfulness`, `compliance_verdict/category/severity`) only runs when `AZURE_OPENAI_API_KEY` is set in `.env`. Without it, the background task silently no-ops and those score columns will be empty in Langfuse. A startup warning is printed to the terminal. Rungs 1–4 work fully without an Azure key.

---

## Files

| File | Concept |
|---|---|
| `backend/main.py` | `/chat` — create trace, return `trace_id` (Rung 1) |
| `backend/main.py` | `/feedback` — attach explicit 👍/👎 score (Rung 2) |
| `backend/main.py` | `/ticket-resolved` — server-side implicit score `business-outcome` (Rung 3) |
| `backend/main.py` | `/dataset/add-trace` — curate approved traces into a dataset (Rung 4) |
| `backend/main.py` | `_live_judge_task` — background judge on every `/chat` request (Rung 5) |
| `backend/main.py` | `GET /config` — exposes whether live judge is active to the UI |
| `backend/main.py` | `GET /scores/{trace_id}` — polled by UI to show judge scores inline |
| `backend/judge_eval.py` | Offline calibration: scores dataset, detects blind spots, prints few-shot fixes (Rung 5) |
| `backend/seed_dataset.py` | Stable Northwind dataset seed for demos, experiments, and CI without manual UI clicks |
| `backend/seed_calibration_traces.py` | Stable Northwind annotation queue seed for reviewer calibration and rubric practice |
| `backend/experiment.py` | Regression CI gate: `run_experiment()` + evaluators + `sys.exit(1)` (Rung 6) |
| `backend/tool_eval.py` | Deterministic tool evaluation baseline with pass/fail gate for tool routing and output use |
| `frontend/src/App.jsx` | React UI — feedback, query outcome, dataset button, live judge scores |
| `frontend/src/rungInfo.js` | Tooltip content for the live ladder rungs plus tool-call and annotation steps |

---

## Running the Lesson

This README is the runbook for both `backend/` and `frontend/`; there are no
separate backend or frontend setup READMEs.

### 1. Configure environment

```bash
cd 16-user-feedback-loop/backend
cp .env.example .env
```

Then edit `.env` and fill in your real values — get keys from **Settings → API Keys** in the Langfuse UI:

```ini
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=http://localhost:3000

# Optional — only needed if you wire in a real LLM
AZURE_OPENAI_API_KEY=<your key>
AZURE_OPENAI_BASE_URL=https://<resource>.openai.azure.com/openai/v1
AZURE_OPENAI_MODEL=<deployment name>
```

### 2. Start the backend

```bash
uv sync
uv run python -m uvicorn main:app --reload --port 8000
```

Run this command from `16-user-feedback-loop/backend`. The frontend expects the
backend at `http://localhost:8000` by default.

If port 8000 is already in use, first decide whether the existing process should
keep running. Quick fix when you know the port belongs to an old lesson server:

```bash
kill $(lsof -ti :8000)
```

To inspect before stopping anything, find and stop the process manually:

```bash
lsof -i :8000
kill <PID>
```

Use the PID from the `lsof` output. If the process does not stop, use
`kill -TERM <PID>` and only use `kill -9 <PID>` as a last resort. For the Vite
frontend, use the same pattern with port 5173:

```bash
kill $(lsof -ti :5173)

# or inspect first:
lsof -i :5173
kill <PID>
```

If you intentionally want to keep the existing process and run this lesson on a
different backend port, start the backend on another port and pass that URL to
Vite:

```bash
# terminal 1
uv run python -m uvicorn main:app --reload --port 8016

# terminal 2
cd ../frontend
VITE_API_URL=http://localhost:8016 npm run dev
```

Using `python -m uvicorn` makes the command robust if this lesson folder was
renamed or copied and an old local `.venv` still contains console scripts with
absolute paths to the previous folder. A fresh clone will create the venv from
`uv.lock` when you run `uv sync`.

### 3. Start the frontend

In a new terminal:

```bash
cd 16-user-feedback-loop/frontend
node --version   # should be v20 or newer
npm install
VITE_API_URL=http://localhost:8000 npm run dev
```

Open http://localhost:4173, type a question, read the reply, and click 👍 or 👎. Check your Langfuse dashboard to see the score attached to the trace.

If you are also running the course guide, Lesson 16 can now be surfaced there through the dedicated `Mini app` tab. The course guide expects this frontend on `http://localhost:4173`.

**Demo questions** (copy-paste these if you're unfamiliar with the Northwind domain):
- *"What is the returns window for unused items at Northwind?"*
- *"Can I cancel a Made-to-Order item after production starts?"*
- *"What lead time does a 90-day pre-order have?"*
- *"How does Northwind split orders across warehouses?"*
- *"What delivery options does Northwind offer?"*

### 4. Run the offline judge calibration (Rung 5)

After clicking 👍 and **Add to Dataset** at least once:

```bash
cd 16-user-feedback-loop/backend
uv run python judge_eval.py
```

This scores every item in `user-approved-responses`, attaches `faithfulness` and `compliance_verdict/category/severity` to the original traces, and prints any rubric blind spots as ready-to-paste few-shot examples for `prompts.py`.

> The live judge (Rung 5 background task) runs automatically on every `/chat` request as long as `AZURE_OPENAI_API_KEY` is set in `.env`.

For human-review calibration before trusting queue labels, run:

```bash
uv run python seed_calibration_traces.py
```

Then follow [Annotation Queue Workshop](../docs/annotation-queue-workshop.md) to review the 20 queued traces, compare labels, and update the rubric from disagreement.

### 5. Run the regression CI gate (Rung 6)

After the dataset has items (Step 4 done at least once):

```bash
cd 16-user-feedback-loop/backend
uv run python experiment.py
```

This runs Flo **fresh** against every dataset item, scores each output with `helpfulness_evaluator` and `regulatory_compliance_evaluator`, records a named experiment run in Langfuse, and exits with code `1` if average quality is below threshold.

In CI, add this step after your build:

```yaml
# GitHub Actions example
- name: Regression quality gate
  run: |
    cd 16-user-feedback-loop/backend
    uv run python experiment.py
  env:
    LANGFUSE_PUBLIC_KEY: ${{ secrets.LANGFUSE_PUBLIC_KEY }}
    LANGFUSE_SECRET_KEY: ${{ secrets.LANGFUSE_SECRET_KEY }}
    LANGFUSE_HOST: ${{ secrets.LANGFUSE_HOST }}
    AZURE_OPENAI_API_KEY: ${{ secrets.AZURE_OPENAI_API_KEY }}
    AZURE_OPENAI_BASE_URL: ${{ secrets.AZURE_OPENAI_BASE_URL }}
    AZURE_OPENAI_MODEL: gpt-4o
    THRESHOLD_FAITHFULNESS: "0.6"
    THRESHOLD_COMPLIANCE: "0.9"
