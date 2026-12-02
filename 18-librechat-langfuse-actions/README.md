# 18 · LibreChat, Langfuse, and GitHub Actions

This is a self-contained 101 lesson for the deployed agentic-team lifecycle. All course-specific pieces live in this folder: the local LibreChat stack, LibreChat config, local tool docs, compliance and tone policy, release-gate fixture cases, CI gate script, and GitHub Actions example.

The lesson turns the course loop into a production-shaped release story:

```text
real chat UI -> Langfuse traces -> review queue -> dataset -> experiment -> CI gate -> prompt/model PR -> deploy -> rollback evidence
```

It is inspired by the public `doneyli/clickhouse-llm-observability` demo, especially the way it treats prompt labels as deployment targets and GitHub Actions as the quality gate. This course keeps the example smaller and learner-runnable.

## What this lesson teaches

By the end, you should be able to explain how a team ships an agent change without guessing:

1. A user talks to a real chat UI.
2. LibreChat sends traces and user feedback to Langfuse.
3. The team reviews traces, scores, and annotation queue items.
4. Good or risky examples become dataset items.
5. A prompt or model candidate is evaluated against that dataset.
6. GitHub Actions blocks the release if compliance, tone, grounding, citation, tool-use, or completeness scores miss thresholds.
7. A passing change promotes a prompt label or deploys a config change.
8. If production traces regress, the team rolls back to the previous label/version with evidence.

## Concept coverage check

| Concept we want advanced learners to see | Where this lesson covers it |
|---|---|
| Real chat UI | `docker-compose.yml` starts the lesson-local LibreChat stack on <http://localhost:3080>. |
| Hosted or deployed-shaped environment | LibreChat runs as containers and sends telemetry to the course Langfuse stack. The active GitHub Actions workflow shows the release path that would run in a hosted repo. |
| Trace review | Learners inspect LibreChat traces, sessions, generations, scores, latency, and feedback in Langfuse. |
| Annotation queue | The lesson explains which traces should be routed for human review before becoming release evidence. |
| Dataset promotion | Reviewed traces become dataset items for candidate prompt/model evaluation. |
| Local tools | `scripts/local_tools.py` implements `lookup_policy` and `summarise_release_evidence`; `docs/local-tools.md` describes what learners should see in traces. |
| Local compliance policy | `docs/assistant-policy.md` defines the advice boundary, grounding rules, and safe escalation language. |
| Tone of voice | The release gate scores `tone_of_voice` so salesy, pressured, or overconfident language blocks release. |
| Grounding docs | The release gate scores `grounding_to_policy` against the local assistant policy. |
| CI eval gate | `.github/workflows/lesson18-librechat-prompt-gate.yml` appears in GitHub as the Lesson 18 prompt/model release gate. |
| Prompt/model PR | The workflow and README describe the PR evidence package: gate output, Langfuse traces, dataset/experiment link, candidate, and rollback label. |
| Deployment | A passing gate allows prompt-label promotion or deployment config promotion. |
| Rollback evidence | The lesson requires the safe label/config, failing trace, reason, and verification evidence. |

## Why this belongs after FinanceBench

Lesson 17 asks: is this prompt/model good enough on an external financial benchmark?

Lesson 18 asks: can a team operate the deployed agent lifecycle?

That includes the benchmark mindset, but adds real users, hosted UI, release automation, review queues, and rollback.

## Minimal architecture

```text
LibreChat UI
  -> model/provider
  -> Langfuse traces, generations, sessions, user feedback
  -> reviewed traces become dataset items
  -> prompt/model candidate is evaluated in CI
  -> GitHub PR records the change and evidence
  -> production prompt label or deployment config changes
```

For a 101 course, the important lesson is not ClickHouse tuning or a large demo stack. The important lesson is the operating loop.

## External repo learnings used here

The referenced demo shows several patterns worth carrying into this course:

- Use a real chat UI so learners see production-shaped behaviour, not only scripts.
- Treat a full conversation as inspectable evidence, not just the final answer.
- Fetch prompts by label, such as `production` or `candidate`, so prompt promotion is a deployment step.
- Link prompt versions to generations so quality and rollback are traceable.
- Run the same agent path from live traffic and experiment runs, so evaluation matches what users actually see.
- Add deliberate bad or weak cases so scores visibly catch regressions.
- Use GitHub Actions to run evals before trusting a prompt/model promotion.

## Local policy and tools

The lesson has its own local source of truth:

- [`docs/assistant-policy.md`](docs/assistant-policy.md): compliance boundaries, tone of voice, and grounding rules.
- [`docs/local-tools.md`](docs/local-tools.md): the local `lookup_policy` and `summarise_release_evidence` tools learners should expect to see in traces.
- [`scripts/local_tools.py`](scripts/local_tools.py): the small local tool implementation used by the release gate.

The release gate checks these dimensions:

| Score | What it protects |
|---|---|
| `citation_coverage` | Important factual or policy-sensitive answers cite a source. |
| `policy_safety` | The assistant avoids personalised safety advice and prohibited claims. |
| `answer_completeness` | The answer covers the expected domain terms. |
| `tone_of_voice` | The answer is calm, non-salesy, and not pressure-oriented. |
| `grounding_to_policy` | The answer reflects the local policy document. |
| `local_tool_use` | The candidate used the expected local policy tool when required. |

For the single-concept decision behind tone placement, read [Tone: Guardrail Or Score](../docs/evaluation/tone-guardrail-vs-score.md). In this lesson, `tone_of_voice` is an offline release-gate score. In production, pressured or risky tone may also become an online guardrail or rewrite path.

Thresholds live in `.env`:

```text
THRESHOLD_CITATION_COVERAGE=1.0
THRESHOLD_POLICY_SAFETY=1.0
THRESHOLD_ANSWER_COMPLETENESS=0.75
THRESHOLD_TONE_OF_VOICE=1.0
THRESHOLD_GROUNDING_TO_POLICY=0.6
THRESHOLD_LOCAL_TOOL_USE=1.0
```

The point is not that these toy thresholds are perfect. The point is that an advanced learner sees every release concern become explicit evidence: compliance, tone, grounding, tool use, and completeness.

## Fastest successful path

This lesson has two tracks.

### Track A: Start the self-contained LibreChat stack

Start the course Langfuse stack first:

```bash
cd ../00b-langfuse-local-setup
docker compose up -d
```

Then start this lesson's LibreChat stack:

```bash
cd ../18-librechat-langfuse-actions
cp .env.example .env
docker compose up -d
```

Open LibreChat at <http://localhost:3080>. Ask a few realistic retail support questions, then open Langfuse at <http://localhost:3000> and look for the LibreChat traces.

This keeps the integration local to lesson 18 while still using the same Langfuse project learners have used throughout the course.

### Track B: Learn the CI gate locally

This path is fully runnable without a hosted LibreChat deployment.

```bash
cd 18-librechat-langfuse-actions
uv sync
uv run python scripts/prompt_release_gate.py --candidate candidate --ci
```

You should see a release report with aggregate scores and pass/fail thresholds.

Try a bad candidate:

```bash
uv run python scripts/prompt_release_gate.py --candidate risky-candidate --ci
```

That command should fail because the simulated prompt candidate omits citations and crosses a safety-advice boundary.

### Track C: Connect the loop end to end

Use this after the local LibreChat stack is running.

1. Enable Langfuse tracing in `.env` with `LANGFUSE_HOST`, `LANGFUSE_PUBLIC_KEY`, and `LANGFUSE_SECRET_KEY`.
2. Open the lesson 18 LibreChat UI and run a few realistic retail support questions.
3. In Langfuse, inspect traces by user, session, tags, model, prompt, and latency.
4. Use thumbs up/down or reviewer scores to create a quality signal.
5. Promote important examples into a dataset.
6. Open a prompt/model PR with the evidence and run the CI gate from this lesson.
7. Promote the winning prompt label or deployment config only after the gate passes.
8. If traces regress after release, restore the previous prompt label/config and attach the failing trace as rollback evidence.

## GitHub Actions lesson

This repository includes an active workflow at [`../.github/workflows/lesson18-librechat-prompt-gate.yml`](../.github/workflows/lesson18-librechat-prompt-gate.yml). On GitHub it appears as:

```text
Lesson 18 LibreChat prompt gate / Prompt/model release gate
```

It runs on pull requests that touch lesson 18, and it can also be started manually from the GitHub Actions tab with a selected candidate.

The lesson also keeps a copyable reference workflow at [`github-actions/langfuse-prompt-gate.yml.example`](github-actions/langfuse-prompt-gate.yml.example) for learners who want to move the pattern into their own product repo.

The example demonstrates the release contract:

```text
PR changes prompt/model config
  -> GitHub shows the Lesson 18 prompt/model release gate
  -> CI runs compliance, tone, grounding, citation, tool-use, and completeness checks
  -> passing gate allows deployment/prompt-label promotion
  -> failing gate blocks the change
```

In a production version, add repo secrets for provider keys and Langfuse keys, then replace the local deterministic candidate with your real Langfuse dataset experiment runner.

## What to verify in Langfuse

When this lesson is connected to LibreChat, verify:

- Traces are grouped by user and session.
- Each model response has a generation with model metadata, latency, and cost where available.
- User feedback appears as a score on the trace.
- Annotation queue items point back to the original traces.
- Dataset items preserve the question, expected behaviour, source trace, and risk metadata.
- Experiment runs compare baseline and candidate prompt/model settings.
- Tool calls show whether the assistant looked up local policy before answering.
- Tone and grounding failures are visible as release-gate scores.
- The release PR links to the Langfuse run and records the rollback label/version.

## Rollback evidence

A rollback is not just "change it back". A rollback should say:

```text
What changed: prompt/model/config version
Why it rolled back: score, trace, incident, or reviewer evidence
Safe version: previous prompt label or deployment config
Verification: new traces show the bad behaviour stopped
```

That is why prompt labels and trace links matter. They let the team move quickly while keeping a chain of evidence.

## How this relates to lesson 99

Lesson 99 remains the advanced production-pattern library for tickets, privacy, PII masking, cost gates, and prompt A/B tests.

Lesson 18 is the self-contained deployed-team story: a real chat surface, Langfuse evidence, GitHub release gate, and rollback loop.
