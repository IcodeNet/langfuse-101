# Retail Observable Agent Runbook

Use this runbook when you want the full operating path, not only the lesson-by-lesson learning path. The target is Flo, a Northwind Outfitters support agent that is observable from the first trace through human review queues, datasets, evaluator gates, CI, and prompt rollback.

The core loop is:

```text
trace -> scores -> review queue -> dataset -> experiment -> CI gate -> promote or rollback
```

## Operating Objective

By the end, a learner should be able to show evidence for each production question a retail team would ask before shipping an agent:

- What did the agent do for one client request?
- Which user, session, tool, cost, and risk metadata explain that request?
- Which quality, compliance, and business outcome scores were attached?
- Which traces need support, compliance, privacy, or engineering review?
- Which approved or sanitized cases became regression evidence?
- Which experiment run and CI gate decided whether a prompt/model/tool change can ship?
- Which prompt version is live, canary, or rolled back?

## Prerequisites

Start with these existing guides rather than duplicating setup here:

- [00a-platform-setup](../00a-platform-setup/)
- [00b-langfuse-local-setup](../00b-langfuse-local-setup/)
- [env-setup.md](env-setup.md)
- [evaluation-decision-tree.md](evaluation-decision-tree.md)
- [evaluation/scorer-setup-workshop.md](evaluation/scorer-setup-workshop.md)
- [annotation-queue-playbook.md](annotation-queue-playbook.md)
- [annotation-queue-workshop.md](annotation-queue-workshop.md)
- [guardrail-lifecycle-exercise.md](guardrail-lifecycle-exercise.md)

Use Python 3.12, Node.js 20 or newer, `uv`, Docker, and the local Langfuse v3 stack from `00b-langfuse-local-setup`.

## Golden Path Commands

### 1. Start Local Langfuse

```bash
cd 00b-langfuse-local-setup
docker compose up -d
```

Verify in Langfuse:

- The UI opens locally.
- You have project public and secret keys available for lesson `.env` files.

### 2. Prove A Deterministic CI Gate

```bash
cd ../13-ci-validation-gating
cp .env.example .env
uv sync
uv run python main.py
CI_SCENARIO=fail uv run python main.py
```

Expected evidence:

- Default run exits successfully.
- `CI_SCENARIO=fail` exits non-zero.
- Langfuse shows an experiment tagged `13-ci-validation-gating` with `exact_match`, `json_valid`, and `policy_safe` scores.

### 3. Produce Production Metadata And Guardrail Evidence

```bash
cd ../15-sessions-users-production
cp .env.example .env
uv sync
uv run python 01_session_tracking.py
uv run python 02_cost_monitoring.py
uv run python 03_alerting.py
uv run python 04_guardrail_lifecycle.py
```

Expected evidence:

- Traces are tagged `15-sessions-users-production`.
- Session and user metadata group related traces.
- Cost metadata and warning/error levels are visible.
- The guardrail lifecycle trace shows online guardrail evidence, risk routing, sanitized dataset candidate metadata, offline evaluator output, and a CI-style release decision.

### 4. Run The Feedback Loop App

Backend:

```bash
cd ../16-user-feedback-loop/backend
cp .env.example .env
uv sync
uv run uvicorn main:app --reload --port 8000
```

Frontend, in another terminal:

```bash
cd 16-user-feedback-loop/frontend
npm install
npm run dev
```

Expected evidence:

- The backend reports whether Azure OpenAI and Langfuse are connected.
- The frontend opens on the Vite URL.
- The setup card links to traces, prompts, datasets, experiments, score configs, and annotation queues.

### 5. Create Trace, Scores, Queue Item, And Dataset Item

In the frontend:

1. Ask: `What is the returns window for unused items at Northwind?`
2. Open the returned trace link.
3. Click thumbs up.
4. Click **Add to Dataset**.
5. Mark a business outcome using the resolved/unresolved controls.

Expected evidence in Langfuse:

- Trace contains the `northwind-support-agent` observation.
- Scores include `user_feedback` and `business-outcome`.
- Annotation queue `northwind-feedback-review` exists and contains the trace.
- Dataset `user-approved-responses` contains the question and approved expected output.

For a fuller human-review practice run with 20 calibration traces, continue with [annotation-queue-workshop.md](annotation-queue-workshop.md).

### 6. Seed Dataset For Repeatable Runs

For CI, demos, or workshops where manual UI clicks should not be required:

```bash
cd 16-user-feedback-loop/backend
uv run python seed_dataset.py
```

Expected evidence:

- Dataset `user-approved-responses` contains stable Northwind examples for returns, pre-orders, made-to-order delivery, tool use, and advice-boundary refusal.

If you need human-review training data rather than dataset items, run:

```bash
cd 16-user-feedback-loop/backend
uv run python seed_calibration_traces.py
```

Expected evidence:

- Annotation queue `northwind-feedback-review` contains 20 calibration traces.
- The terminal prints the expected reviewer labels for the Day 5 quality huddle.

### 7. Calibrate Judges

```bash
cd 16-user-feedback-loop/backend
uv run python seed_judge_calibration_dataset.py
uv run python judge_eval.py
```

Expected evidence:

- Dataset `northwind-compliance-judge-calibration` contains expected compliance labels for judge testing.
- Original traces receive `faithfulness` and `compliance_verdict/category/severity` scores when dataset metadata includes a trace id.
- The script prints judge-human disagreement or blind-spot examples that should become rubric examples.

### 8. Run The Experiment Gate

```bash
cd 16-user-feedback-loop/backend
uv run python experiment.py
THRESHOLD_FAITHFULNESS=0.95 uv run python experiment.py
```

Expected evidence:

- Default thresholds pass when the dataset and fallback evaluator are healthy.
- A deliberately strict threshold can fail the gate.
- Langfuse Experiments shows `16-user-feedback-loop` runs with `avg_faithfulness` and `avg_compliance_verdict`.

### 9. Run Tool Evaluation Baseline

```bash
cd 16-user-feedback-loop/backend
uv run python tool_eval.py
TOOL_EVAL_SCENARIO=fail uv run python tool_eval.py
```

Expected evidence:

- Default run writes tool-selection and tool-output-utilization scores for deterministic Northwind scenarios.
- Failure mode exits non-zero and explains which tool-quality dimension regressed.

### 10. Run Repository CI Gates

The root workflow `.github/workflows/course-eval-gates.yml` mirrors the local gates. Use it as the reference pattern for a retail delivery pipeline:

```text
pull request -> deterministic gates -> seeded experiment gate -> frontend checks -> optional Azure judge gate -> merge or block
```

## Scenario Map: What Comes Next

Use this table when you have just finished one production scenario and need the next practical move. Each row says the job in simple English, what to check, and where to go next.

| Scenario | Plain English meaning | Check this evidence | What comes next |
|---|---|---|---|
| Produce a Northwind trace with session/user metadata. | Prove you can see one client journey, not only one isolated model call. | Open a trace tagged `15-sessions-users-production` or `16-user-feedback-loop` and confirm `session_id`, `user_id`, tags, and agent observation metadata. | Add quality and outcome signals in [Create Trace, Scores, Queue Item, And Dataset Item](#5-create-trace-scores-queue-item-and-dataset-item). |
| Attach explicit and implicit feedback scores. | Capture what the user said and what the business system later observed. | The same trace has `user_feedback` and `business-outcome` scores. | Send the trace to human review using [annotation-queue-playbook.md](annotation-queue-playbook.md), then confirm queue routing in [Create Trace, Scores, Queue Item, And Dataset Item](#5-create-trace-scores-queue-item-and-dataset-item). |
| See the trace routed into an annotation queue. | Make sure a person can review the right trace with the right score rubric. | Annotation queue `northwind-feedback-review` contains the trace. | Decide whether the reviewed case belongs in a regression dataset in [Seed Dataset For Repeatable Runs](#6-seed-dataset-for-repeatable-runs). |
| Promote an approved or sanitized case into a dataset. | Turn one useful or risky production example into reusable release evidence. | Dataset `user-approved-responses` contains the question, expected answer, and source metadata. | Run judge scoring in [Calibrate Judges](#7-calibrate-judges). For safety failures, use [guardrail-lifecycle-exercise.md](guardrail-lifecycle-exercise.md). |
| Run judge calibration and inspect disagreement. | Compare automated judgement with human or user evidence before trusting it. | `faithfulness` and `compliance_verdict/category/severity` appear on traces, and blind spots are printed or absent. | Replay the dataset against the current agent in [Run The Experiment Gate](#8-run-the-experiment-gate). |
| Run an experiment against the dataset. | Test the current prompt/model/tool behavior against saved examples before shipping. | Langfuse Experiments shows `16-user-feedback-loop` with run-level `avg_faithfulness` and `avg_compliance_verdict`. | Prove the release gate can block bad changes in [Run Repository CI Gates](#10-run-repository-ci-gates). |
| Fail and pass a CI gate from the command line and GitHub Actions. | Show the release process can stop regressions and allow healthy changes. | One local or workflow run passes, and one intentional failure exits non-zero. | Route any failing dimension to the right owner using the [Score And Queue Contract](#score-and-queue-contract). |
| Route a tool, compliance, PII, or support-quality failure to the correct owner and SLA. | Convert scores into real operational work, not just dashboards. | The failure has a score family, severity, destination queue, owner, and SLA. | Fix the source, add or update dataset evidence, then rerun [Run The Experiment Gate](#8-run-the-experiment-gate). |
| Promote or roll back a managed prompt version based on score evidence. | Move prompt labels only when the evidence says the change is safe. | Prompt version, experiment result, sampled production scores, and rollback version are known. | Continue the weekly [Production Operations Loop](#production-operations-loop). |

## Score And Queue Contract

| Signal | Producer | Destination | Owner | Release impact |
|---|---|---|---|---|
| `user_feedback` | Client UI | Annotation queue | Support/product | Dataset candidate when positive; review when negative. |
| `business-outcome` | CRM/platform event | Support review | Support operations | Monitors real task completion. |
| `faithfulness` | Judge or fallback evaluator | Quality dashboard | Product/ML | Blocks release when average drops. |
| `compliance_verdict/category/severity` | Online or offline evaluator | Compliance queue | Compliance | Blocks or routes high-risk failures. |
| `tool_selection` | Tool evaluator | Engineering queue | Engineering | Detects wrong workflow routing. |
| `tool_call_verdict/category/severity` | Tool evaluator | Engineering queue | Engineering | Blocks release or triages production defects. |
| `tool_output_utilization` | Tool evaluator | Quality dashboard | Product/engineering | Detects ignored or misused tool evidence. |
| `pii_verdict/category/severity` | Privacy guardrail | Privacy queue | Compliance/privacy | Blocks telemetry or release when high risk. |

## CI Gate Contract

Before a prompt, model, evaluator, or tool-routing change ships:

1. Traditional deterministic tests pass.
2. Lesson 13-style schema and policy gates pass.
3. Seeded lesson 16 experiment meets thresholds.
4. Tool evaluator baseline meets thresholds.
5. Compliance threshold is non-negotiable for high-risk examples.
6. Judge-human disagreement is reviewed before calibrated judges are trusted as release gates.
7. No unresolved critical annotation queue item blocks the release.

## Production Operations Loop

Run this loop weekly for normal quality operations and immediately after high-risk incidents:

```text
sample traces -> run async evaluators -> route queue items -> human review -> update datasets -> calibrate judges -> run experiment gate -> promote or rollback
```

## Retail Governance Pack

Minimum score families for a Northwind-style retail agent:

| Control | Required evidence |
|---|---|
| Safety-advice boundary | `compliance_verdict/category/severity`, refusal text, escalation rationale. |
| Returns, price, and fee disclosure | `faithfulness`, disclosure category, product facts used. |
| Vulnerable customer handling | human annotation score, escalation quality, reviewer rationale. |
| PII and payment data handling | PII verdict/category/severity, sanitized dataset metadata. |
| High-impact action confirmation | deterministic `action_confirmation` score before account-changing actions. |
| Tool safety | tool call verdict/category/severity attached near the tool observation where possible. |

## Incident And Rollback Path

For a high-risk retail failure:

1. Find the trace by trace id, session id, user id, tag, or score filter.
2. Confirm the agent, tool, guardrail, and score evidence.
3. Route the trace to the right owner queue with severity and SLA.
4. Sanitize the failure into a dataset item.
5. Add or adjust evaluator coverage.
6. Run the experiment gate.
7. Roll back the prompt label/version if the gate fails or live severity is critical.
8. Re-run the gate after rollback to prove the release state is safe again.

## Done Checklist

The course is production-runbook complete when a learner can do all of this without improvising:

- Start the local platform from scratch.
- Run the production-relevant lesson examples in order.
- Produce a Northwind trace with session/user metadata.
- Attach explicit and implicit feedback scores.
- See a trace routed into an annotation queue.
- Promote an approved or sanitized case into a dataset.
- Run judge calibration and inspect disagreement.
- Run an experiment against the dataset.
- Fail and pass CI gates from the command line and GitHub Actions.
- Route tool, compliance, PII, or support-quality failures to the correct owner and SLA.
- Promote or roll back a managed prompt version based on score evidence.
