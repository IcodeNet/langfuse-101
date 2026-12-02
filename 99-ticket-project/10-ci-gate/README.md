# Lesson 10: CI Gate (Regression Detection)

**Concept:** Automatically block merges if quality metrics regress.

This lesson uses an evaluator (offline guardrail): it runs over baseline/current evidence before merge or release. It protects future users by blocking bad changes, but it is not an evaluator (online guardrail) in the serving path.

Docs: https://langfuse.com/docs/evaluation/overview

## Key Pattern

1. **Baseline** — Historical average scores
2. **Current** — Scores from this PR
3. **Gate** — Block if regression > threshold with an evaluator (offline guardrail)
4. **CI Integration** — Return exit code for CI/CD systems

The example is intentionally minimal. For a fuller Langfuse experiment pattern, compare it with lesson 13 and the lesson 16 experiment flow.

## Running

```bash
cp ../01-single-ticket/.env .env && uv sync && uv run python main.py
echo $?  # Print exit code (0 = pass, 1 = fail)
```

## Integration Example

Add to `.github/workflows/test.yml`:

```yaml
- name: Quality Gate
  run: cd 10-ci-gate && uv run python main.py
```

If score drops > 5%, the workflow fails and blocks the merge.
