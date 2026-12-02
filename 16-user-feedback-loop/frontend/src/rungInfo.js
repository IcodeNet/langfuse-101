/**
 * rungInfo.js — Tooltip content for each learning ladder rung.
 *
 * Kept separate from App.jsx so the component stays focused on UI logic
 * and these educational descriptions can be updated independently.
 */

const RUNG_INFO = {
    1: `📍 Rung 1 — Trace ID
The backend wrapped this response in a Langfuse trace. The trace_id returned here lets the UI link any future score back to this exact execution.

Check in Langfuse: Traces → filter tag "16-user-feedback-loop" → open a trace → confirm the northwind-support-agent span shows input & output.

Achieved: every conversation with Flo is now observable and replayable.`,

    tools: `🛠️ Tool Call — Mock orders lookup
Some questions need private account state, not static product knowledge. In this demo, order-status and delivery-date questions call a mocked Northwind orders tool.

Check in Langfuse: Open this trace → expand the northwind-support-agent span → confirm a tool observation such as get_customer_orders or get_next_delivery appears with input and output.

Achieved: Flo can answer account-state questions from tool output instead of inventing order values, delivery dates, or open orders. If the client acts on that answer, the UI links the action to Rung 3 as an implicit business outcome.`,

    2: `📍 Rung 2 — Explicit client feedback
Clicking 👍 or 👎 calls POST /feedback, which attaches a user_feedback score (BOOLEAN, value 1.0 or 0.0) to this trace via create_score().

Check in Langfuse: Open this trace → Scores tab → see user_feedback. In the Traces list, filter user_feedback < 1 to find all negatively-rated responses.

Achieved: quantitative quality signal sourced directly from clients, attached to the exact conversation that produced each response.`,

    3: `📍 Rung 3 — Implicit / server-side feedback
In production this score comes from a downstream Northwind system — e.g. the platform confirming an order was completed, a delivery was upgraded, or a specialist review was required. In this demo, the tool-call rung exposes the same idea with a button.

Check in Langfuse: Open this trace → Scores tab → you should see TWO scores: user_feedback (Rung 2) and business-outcome (this rung).

Achieved: correlate explicit client ratings with downstream business outcomes on the same trace. This is the business OKR signal: did Flo help the customer complete an order, upgrade a delivery, or route to specialist review?`,

    4: `📍 Rung 4 — Dataset curation
Only available after 👍. Calls POST /dataset/add-trace which stores this question + approved reply as expected_output in the "user-approved-responses" dataset.

Check in Langfuse: Left nav → Datasets → user-approved-responses → confirm input.question and expected_output are present.

Achieved: labelled ground-truth dataset built from real client conversations — zero manual annotation effort. Used by judge_eval.py (Rung 5) and experiment.py (Rung 6).`,

    5: `📍 Rung 5 — LLM-as-a-Judge + Live Monitor
The backend scores every reply automatically after it is sent (FastAPI BackgroundTasks).

Four judge scores are written to Langfuse:
• faithfulness — is Flo's reply grounded in Northwind product facts?
• compliance_verdict — pass, warn, or fail on the advice boundary
• compliance_category — which compliance area owns the issue
• compliance_severity — low, medium, high, or critical review urgency

Requires AZURE_OPENAI_API_KEY in .env. Without it the background task silently skips and scores will not appear.

Check in Langfuse: Trace → Scores tab → see user_feedback, business-outcome, faithfulness, and compliance_verdict/category/severity.

Offline calibration: run "uv run python judge_eval.py" to find rubric blind spots and print few-shot fixes for prompts.py.`,

    6: `📍 Rung 6 — Experiments
Experiments are where the previous rungs turn into a repeatable quality check.

Langfuse relationship:
Dataset → Dataset Items → Experiment / Dataset Run → Run Items → Traces → Scores

In this lesson:
• Dataset = user-approved-responses
• Dataset items = approved Northwind questions + expected replies from Rung 4
• Experiment / run = one Flo prompt/model setup tested by uv run python experiment.py
• Run item = one fresh Flo answer for one saved Northwind question
• Trace = the recorded execution for that run item
• Scores = faithfulness and compliance_verdict evaluations

Example runs you might compare:
• baseline = 16-flo-support-balanced:production + current AZURE_OPENAI_MODEL
• concise-check = 16-flo-support-concise:staging + current AZURE_OPENAI_MODEL
• premium-check = same prompt on a stronger model deployment

How it fits:
• Rung 1 creates the trace for one real Flo answer.
• Rung 2 records whether a client liked or disliked it.
• Rung 4 saves approved answers into user-approved-responses.
• Rung 5 defines the judge-style quality scores.
• Rung 6 replays Flo against that approved dataset after a prompt or model change.

Why we need it: looking at one good trace does not prove the next prompt is better. An experiment reruns many approved examples and shows whether quality improved, regressed, or changed only for certain cases.

Subset to follow every time:
1) Keep the dataset fixed.
2) Run baseline once with current prompt/model.
3) Change one thing only (prompt OR model).
4) Run candidate on the same dataset.
5) Compare run averages and per-question deltas.
6) Promote only if regressions are acceptable.

Critical correction: do not add a new test set for each comparison run. If both setup and dataset change together, root cause is unclear.

How to use it: after adding examples to the dataset, run "uv run python experiment.py" once with the production prompt label. That first experiment is the baseline. Then run a candidate label such as "PROMPT_NAME=16-flo-support-concise PROMPT_LABEL=staging uv run python experiment.py" and compare the two runs in Langfuse Experiments before deciding whether the change is good enough for CI.

Evaluators:
• helpfulness_evaluator → faithfulness score
• regulatory_compliance_evaluator → compliance_verdict check (always deterministic)

Check in Langfuse: Datasets → user-approved-responses → Experiments → open the experiment-run list. Tick the older baseline run and the newer candidate run, then click Compare in the top-right to view them side by side.

Achieved: every prompt or model change is measured against real client-approved examples before it becomes a release candidate.`,

    7: `📍 Rung 7 — Regression CI gate
CI/CD is where experiments stop being optional. The same experiment.py command becomes a release gate, so weak prompt or model changes fail before deployment.

Where it belongs: after experiments are calibrated locally and the dataset has enough approved examples to represent the behaviours you care about.

Check in CI: run "uv run python experiment.py" from backend and fail the pipeline when evaluator thresholds are not met.

Achieved: the feedback loop protects production instead of only explaining what happened after a bad answer ships.`,

    annotation: `📝 Score Configs & Annotation

Score configs define which scores are available for manual annotation in Langfuse. They are immutable — plan your score names and data types before creating them.

• BOOLEAN — yes/no scores like user_feedback and business-outcome
• NUMERIC — 0–1 float scores like faithfulness
• CATEGORICAL — labelled buckets with custom values

For Flo as the day-to-day Northwind client agent, score configs should cover more than answer quality:
• task_completion — did Flo complete the client task?
• tool_call_verdict/category/severity — did Flo use account/tool data correctly, and how urgent is review?
• action_confirmation — did Flo confirm before high-impact actions?
• pii_verdict/category/severity — did Flo avoid sensitive-data mistakes?
• compliance_verdict/category/severity — did Flo use client context without giving advice?
• escalation_quality — did Flo route support/specialist review at the right time?
• client_experience — was the interaction clear and easy to act on?

Once score configs exist, any annotator can open a trace, click Annotate, and assign scores using a structured form — no code needed. This is the human-in-the-loop complement to automated scoring via create_score().

Set up score configs at: Project Settings → Score Configs

Annotation queue: work through batches of traces and label them manually — useful for building ground-truth datasets or quality-checking edge cases the automated judge misses.

See: https://langfuse.com/docs/evaluation/evaluation-methods/annotation`,
};

export default RUNG_INFO;
