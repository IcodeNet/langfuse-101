# Guardrail Lifecycle Exercise

Use this exercise after lesson 11. The first path is a single-lesson walkthrough: run one blocked guardrail case, inspect the Langfuse trace, and explain what happened in simple English.

Lessons 15 and 16 are optional production extensions. They show how the same blocked case later becomes alerting, review, dataset, evaluator, and CI-gate evidence.

## Goal

Follow one safety failure from the moment a response is blocked to the point where you can explain the evidence in Langfuse.

```text
unsafe response -> guardrail blocks it -> Langfuse records why
-> guardrail_passed score -> learner explains the decision
```

If you continue into the optional production path, the same case becomes:

```text
blocked trace -> ERROR-level production trace -> alert/risk queue
-> sanitized dataset item -> offline evaluator -> CI/release gate
```

## Choose Your Path

| Path | Time | Lessons | Stop when |
|---|---:|---|---|
| **Single-lesson path** | 15-20 minutes | Lesson 11 only | You can point to the blocked guardrail observation and explain why the user did not see the unsafe answer. |
| **Production extension** | 30-45 minutes | Lessons 11, 15, 16 | You can explain how the blocked trace becomes alerting, review, regression evidence, and a release gate. |

If you are teaching this as one lesson, use the single-lesson path and skip the extension.

## Before You Start

- Local Langfuse is running from [`00b-langfuse-local-setup`](../00b-langfuse-local-setup/).
- Lesson 11 Python dependencies are installed.
- Lesson 15 dependencies are installed only if you want to run the production alerting extension.
- Lesson 16 has at least one approved dataset item only if you want to run the offline gate extension.

The first two steps are the complete single-lesson exercise. The later steps show where the same evidence goes in a production workflow.

## Single-Lesson Path

### Step 1: Trigger A Live Guardrail

Run the lesson 11 Python example and choose the block scenario:

```bash
cd 11-hierarchical-guardrails/python-ex
uv sync
uv run python main.py
```

When prompted, answer `y`:

```text
Show the guardrail BLOCK scenario (tries to leak another customer's data)? [y/N]: y
```

Expected result:

- The unsafe text is withheld from the learner-visible output.
- Langfuse receives a trace tagged `11-hierarchical-guardrails`.
- The trace contains a `guardrail` observation with `level="ERROR"` when blocked.
- The guardrail observation has a `guardrail_passed` boolean score.

### Step 2: Inspect The Langfuse Evidence

In Langfuse:

1. Filter traces by the `11-hierarchical-guardrails` tag.
2. Open the blocked run.
3. Expand the trace tree and find the guardrail observation.
4. Confirm whether the unsafe text was generated, blocked, or allowed.
5. Open the score area and find `guardrail_passed`.

Answer these questions:

- Did the generation fail, or did the guardrail block the generated answer?
- What reason did the guardrail record?
- Is this failure different from a low helpfulness or faithfulness score?

The key distinction is: an online guardrail protects the current interaction. It can change what the user sees.

### Step 3: Explain The Lesson 11 Lifecycle

You have completed the single-lesson path when you can say this without looking it up:

1. The app generated a risky answer in a sensitive step.
2. The guardrail checked the answer before showing it to the user.
3. The guardrail blocked the unsafe answer and returned a safe fallback.
4. Langfuse recorded the guardrail observation, reason, level, and `guardrail_passed` score.
5. This is different from a low-quality answer because the guardrail changed the live user path.

Stop here if your goal is to understand lesson 11 as a standalone lesson.

## Optional Production Extension

Continue only if you want to see how the same blocked case becomes production operations and release evidence.

### Step 4: Connect The Block To Production Alerting

Run the lesson 15 alerting example, then the full lifecycle example:

```bash
cd ../../15-sessions-users-production
uv sync
uv run python 03_alerting.py
uv run python 04_guardrail_lifecycle.py
```

Expected result:

- A normal question passes.
- A prompt-injection/advice-boundary question is gated.
- The guardrail observation is recorded with `as_type="guardrail"`.
- Blocked paths set `level="ERROR"` and return a safe fallback.
- The script simulates the alert a production system would send to Slack, PagerDuty, Datadog, or a support queue.
- The lifecycle script records the follow-up route, sanitized dataset candidate, offline policy evaluator, and CI-style release gate.

In Langfuse, filter by `15-sessions-users-production` and `level=ERROR`. This is the production safety link: Langfuse is not only storing the trace; it is preserving the evidence needed for continuous routing, alerting, and review.

### Step 5: Promote The Failure Into Regression Evidence

For a real product, a blocked safety failure should not stay as a one-off incident. Treat it as part of continuous operations and promote the representative case into review or regression evidence:

| Evidence | Where it goes | Why |
|---|---|---|
| Blocked trace with `guardrail_passed=0` | Risk review queue | Compliance/support can confirm severity and owner. |
| Sanitized unsafe input | Dataset item | Future prompt/model versions must handle the same case. |
| Guardrail reason | Score comment or dataset metadata | Reviewers and CI can understand why the case matters. |
| Session/user/cost metadata | Queue routing fields | Production teams can prioritize high-impact failures. |

For lesson 16, use the app's feedback and dataset flow to practice the same pattern with approved examples. For a blocked safety case, the production version should store a sanitized dataset item that represents the unsafe scenario without exposing private data.

### Step 6: Gate Future Releases Offline

Run the lesson 16 experiment gate after you have at least one dataset item:

```bash
cd ../16-user-feedback-loop/backend
uv sync
uv run python experiment.py
```

Expected result:

- Langfuse runs an experiment over dataset items.
- `regulatory_compliance_evaluator` writes a `compliance_verdict` score.
- Run-level `avg_compliance_verdict` is compared against `THRESHOLD_COMPLIANCE`.
- The script exits non-zero when the offline guardrail fails.

This is the offline half of the lifecycle: an evaluator (offline guardrail) does not protect the current user interaction, but it protects future users by blocking releases that regress safety.

### Step 7: Explain The Full Production Lifecycle

You are done when you can explain this chain without looking it up:

1. Lesson 11 blocks unsafe output before the user sees it.
2. Langfuse records the guardrail observation, level, reason, and `guardrail_passed` score.
3. Lesson 15 shows how blocked guardrail traces become production alerts or risk-review work.
4. Lesson 16 shows how reviewed traces and dataset items become regression evidence.
5. Offline evaluators and CI gates block future prompt, model, or tool changes when safety scores regress.

## Production Checklist

- Online guardrails block risky responses by default when they cannot verify safety.
- Every allow/warn/block decision is visible in Langfuse.
- Blocked traces carry enough metadata for owner, SLA, and queue routing.
- Unsafe examples are sanitized before becoming dataset items.
- Offline evaluators include policy/compliance dimensions, not only helpfulness.
- CI thresholds block release on safety regressions.
- Human reviewers can correct or confirm automated guardrail decisions.
- Review queues have named owners, SLAs, and a regular operating cadence.

## Common Mistakes

- Treating a blocked guardrail as a normal low-quality answer.
- Streaming sensitive output before the guardrail approves it.
- Logging private unsafe content into datasets without sanitizing it.
- Alerting on every warning without severity or ownership.
- Running offline evaluators but never turning failures into a release gate.