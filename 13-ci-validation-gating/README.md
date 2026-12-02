# 13 · Deterministic CI Validation & Gating Dimensions

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../00a-platform-setup/).

## Concept introduced

Gate releases with deterministic experiment metrics that fail CI when quality drops below thresholds.
Docs: [Experiments in CI/CD](https://langfuse.com/docs/evaluation/experiments/experiments-ci-cd), [Code evaluators](https://langfuse.com/docs/evaluation/evaluation-methods/code-evaluators).

Decision aid: [Evaluation Decision Tree](../docs/evaluation-decision-tree.md).
Troubleshooting aid: [Common Mistakes and Recovery Guide](../docs/common-mistakes.md).

This lesson shows how to use **Langfuse experiments** as a CI gate with deterministic checks.

- No live LLM call is required for the gate logic.
- The task is intentionally deterministic so CI is stable.
- Multiple **gating dimensions** are evaluated:
  - `exact_match` (did output exactly match expected JSON?)
  - `json_valid` (is output valid JSON with required fields?)
  - `policy_safe` (does output avoid restricted markers?)

Run-level aggregate scores (`avg_*`) are compared against thresholds, and the script exits non-zero on regression to fail CI.

## Where this sits relative to normal tests

Think of this lesson as the bridge between unit tests and model evals.

- A unit test protects a specific deterministic contract: given this input, this
  function returns that output.
- A CI eval gate protects a quality bar across a dataset: given these examples,
  this prompt/model/agent setup still meets the release threshold.
- Deterministic evaluators, like the ones here, are the safest first step because
  they behave like tests while producing Langfuse scores and experiment history.

Later, lesson 16 uses the same release-gate shape with user-approved examples
and LLM judge scores. That version is more realistic for language quality, but
this deterministic lesson teaches the testing mechanics first.

The mental model is:

```text
dataset item -> deterministic output -> evaluator scores -> run averages -> threshold -> exit code
```

This is the deterministic version of the release gate. Lesson 16 repeats the
same release decision pattern with user-approved datasets and LLM judge scores.

## Slow-learning path (checkpoint ladder)

Use this lesson as nine tiny checkpoints. Each checkpoint introduces one idea,
reuses the same command shape, and keeps changes local to this folder.

1. **Why manual inspection fails in CI**
  - A response can look "close enough" to a person but still be wrong for downstream systems.
  - `exact_match` catches this reliably.
  - Use `CI_SCENARIO=looks_ok_but_wrong` to simulate this failure mode.

2. **Why regression detection requires telemetry**
  - CI needs recorded scores over runs, not one-off human judgment.
  - Langfuse stores evaluator outputs so drift can be tracked and compared.

3. **Why deterministic behavior is mandatory**
  - The task in this lesson is deterministic by design so CI results are stable.
  - The same inputs produce the same outputs; flaky gates are avoided.

4. **Why Python version constraints prevent silent CI failures**
  - Keep runtime constraints explicit in [pyproject.toml](pyproject.toml).
  - Pinning the CI Python minor version avoids "works locally, fails in CI" surprises.

5. **Why scores act as CI gates**
  - Run-level averages (`avg_*`) are compared to thresholds.
  - Any failed dimension returns non-zero exit code.

6. **Why cost drift matters in CI**
  - Quality can stay flat while cost rises.
  - Add a deterministic cost metric later as a separate gate when introducing spend controls.

7. **Why prompt versioning integrates with CI**
  - Gates should evaluate a known prompt version, not an implicit latest.
  - Start by storing prompt version in experiment metadata, then enforce allowlists later.

8. **Why CI telemetry must be isolated**
  - Keep CI runs separate from production telemetry (separate project/environment/tags).
  - This prevents CI noise from polluting production dashboards.

9. **Why production keys must never be used in CI**
  - CI should use dedicated non-production credentials.
  - This lesson now includes a fail-fast check for production-like keys in CI.

The point is progression: first pass/fail quality gates, then governance and cost controls.

## Why this pattern works in CI

Langfuse docs recommend:

- Use experiments + evaluators for repeatable quality checks.
- Raise a failure condition when a metric drops below threshold.
- Keep deterministic checks in code evaluators/evaluator functions.

This example follows that pattern in plain Python so you can run it locally or in any CI system.

## Checkpoint commands

Run these in order; each one teaches one concept without increasing code complexity too quickly.

1. Baseline deterministic pass:

```bash
cp .env.example .env
uv sync
uv run python main.py
```

2. Deterministic regression fail (gate should fail):

```bash
CI_SCENARIO=fail uv run python main.py
```

3. Looks-fine-at-a-glance regression (manual review would likely miss it):

```bash
CI_SCENARIO=looks_ok_but_wrong uv run python main.py
```

4. Threshold tuning (observe how policy changes gate behavior):

```bash
THRESHOLD_EXACT_MATCH=0.9 \
THRESHOLD_JSON_VALID=1.0 \
THRESHOLD_POLICY_SAFE=1.0 \
uv run python main.py
```

## Run locally

```bash
cp .env.example .env
uv sync
uv run python main.py
```

Default mode is `CI_SCENARIO=pass` and should pass all dimensions.

## What to look for in Langfuse

- Filter by the `13-ci-validation-gating` tag.
- Open the experiment run and compare each dataset item, output, and score.
- Notice the deterministic pass/fail threshold; this is the bridge from observability to a CI gate that can stop regressions.
- **Production debugging question:** "A bad prompt somehow made it to production. Which exact CI run evaluated it, and why did the evaluations incorrectly pass?"

## Simulate regression (should fail)

```bash
CI_SCENARIO=fail uv run python main.py
```

This intentionally fails across dimensions so you can verify CI behavior.

For the "manual inspection fails" case:

```bash
CI_SCENARIO=looks_ok_but_wrong uv run python main.py
```

This returns outputs that look almost correct to humans but still fail deterministic exact matching.

## Optional threshold tuning

```bash
THRESHOLD_EXACT_MATCH=0.9 \
THRESHOLD_JSON_VALID=1.0 \
THRESHOLD_POLICY_SAFE=1.0 \
uv run python main.py
```

## Example GitHub Actions step

```yaml
- name: Langfuse deterministic gate
  working-directory: 13-ci-validation-gating
  env:
    LANGFUSE_PUBLIC_KEY: ${{ secrets.LANGFUSE_PUBLIC_KEY }}
    LANGFUSE_SECRET_KEY: ${{ secrets.LANGFUSE_SECRET_KEY }}
    LANGFUSE_HOST: ${{ secrets.LANGFUSE_HOST }}
    CI_SCENARIO: pass
  run: |
    uv sync
    uv run python main.py
```

## Environment setup

- Copy `.env.example` -> `.env` and fill in your keys.
- Full guide: [../docs/env-setup.md](../docs/env-setup.md)

### CI safety guard (new)

- In CI, this script fails fast if Langfuse keys look production-like (`prod` marker).
- In CI, remote Langfuse hosts are blocked by default unless explicitly allowed.
- To allow a remote CI telemetry host intentionally:

```bash
ALLOW_REMOTE_LANGFUSE_IN_CI=1 uv run python main.py
```

## Done checklist

- You can run the pass scenario and explain why it passes.
- You can run at least one fail scenario and explain why CI should fail.
- You can identify which gating dimension (`exact_match`, `json_valid`, `policy_safe`) caused failure.
- You can explain how this deterministic gate differs from LLM-judge gates in later lessons.
