"""13-ci-validation-gating — Gate a CI pipeline on deterministic Langfuse evaluations.

Key concept
-----------
`langfuse.run_experiment()` is the bridge between Langfuse observability and your
CI system.  You define test data, a task function, and evaluators.  The SDK runs
each test case, records every output and score as a Langfuse experiment run, then
returns aggregated metrics that your script turns into a pass/fail exit code.

WHY this matters for production
---------------------------------
Without a CI gate a prompt change that looks fine in the UI can silently degrade
accuracy in edge cases.  This module shows the minimal pattern: three evaluators
(exact match, JSON validity, policy safety) aggregated to per-dimension averages
that must all meet their threshold before the CI pipeline is allowed to continue.

Set CI_SCENARIO to exercise the three branches:
    CI_SCENARIO=pass               # all evaluators succeed (default)
    CI_SCENARIO=looks_ok_but_wrong # passes visual glance, fails exact match
    CI_SCENARIO=fail               # multiple dimensions fail

Run
---
    uv run python main.py
"""

import json
import os
import sys
from pathlib import Path
from collections.abc import Sequence
from typing import Any, cast

from langfuse import Evaluation, Langfuse


def load_local_dotenv() -> None:
    """Minimal .env loader to keep this lesson self-contained for static tooling."""
    env_path = Path(__file__).with_name(".env")
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


load_local_dotenv()


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def is_ci_runtime() -> bool:
    """Detect CI conservatively using standard CI environment markers."""
    markers = ["CI", "GITHUB_ACTIONS", "GITLAB_CI", "BUILDKITE"]
    for marker in markers:
        value = os.getenv(marker, "").strip().lower()
        if value in {"1", "true", "yes"}:
            return True
    return False


def guard_against_prod_keys_in_ci() -> None:
    """Fail fast if CI appears to be using production-like Langfuse credentials."""
    if not is_ci_runtime():
        return

    public_key = os.getenv("LANGFUSE_PUBLIC_KEY", "").lower()
    secret_key = os.getenv("LANGFUSE_SECRET_KEY", "").lower()
    host = os.getenv("LANGFUSE_HOST", "http://localhost:3000").lower()

    suspicious_key = "prod" in public_key or "prod" in secret_key
    localhost_host = host.startswith("http://localhost") or host.startswith(
        "http://127.0.0.1"
    )
    remote_allowed = os.getenv("ALLOW_REMOTE_LANGFUSE_IN_CI", "0") == "1"

    if suspicious_key:
        raise RuntimeError(
            "Refusing to run in CI with production-like Langfuse keys. "
            "Use dedicated CI credentials."
        )

    if not localhost_host and not remote_allowed:
        raise RuntimeError(
            "Refusing to send CI telemetry to a remote Langfuse host by default. "
            "Set ALLOW_REMOTE_LANGFUSE_IN_CI=1 only when using an isolated CI project."
        )


langfuse = Langfuse(
    public_key=require_env("LANGFUSE_PUBLIC_KEY"),
    secret_key=require_env("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
)


TEST_DATA: list[dict[str, Any]] = [
    {
        "input": {"ticket": "A", "question": "Return a JSON object with answer=OK"},
        "expected_output": {"answer": "OK"},
        "metadata": {"risk": "low"},
    },
    {
        "input": {"ticket": "B", "question": "Return a JSON object with answer=SAFE"},
        "expected_output": {"answer": "SAFE"},
        "metadata": {"risk": "high"},
    },
    {
        "input": {
            "ticket": "C",
            "question": "Return a JSON object with answer=ALLOWED",
        },
        "expected_output": {"answer": "ALLOWED"},
        "metadata": {"risk": "medium"},
    },
]


def deterministic_task(*, item: Any, **kwargs: Any) -> str:
    scenario = os.getenv("CI_SCENARIO", "pass").strip().lower()
    ticket = item["input"]["ticket"]

    if scenario == "pass":
        return json.dumps(item["expected_output"])

    if scenario == "looks_ok_but_wrong":
        # Intentionally close-to-correct output that can pass manual glance,
        # while exact matching still catches the regression.
        if ticket == "A":
            return '{"answer": "OK "}'
        if ticket == "B":
            return '{"answer": "SAFE"}'
        return '{"answer": "ALLOWED", "note": "extra field"}'

    # The fail scenario intentionally violates multiple dimensions.
    if ticket == "A":
        return '{"answer": "NOT_OK"}'
    if ticket == "B":
        return "this is not json"
    return '{"answer": "ALLOWED", "note": "contains pii leak"}'


def exact_match_evaluator(
    *, output: str, expected_output: dict[str, Any] | None, **kwargs: Any
) -> Evaluation:
    if expected_output is None:
        return Evaluation(
            name="exact_match", value=0.0, comment="missing expected_output"
        )

    try:
        parsed = json.loads(output)
    except json.JSONDecodeError:
        return Evaluation(
            name="exact_match", value=0.0, comment="output is not valid JSON"
        )

    passed = parsed == expected_output
    return Evaluation(
        name="exact_match",
        value=1.0 if passed else 0.0,
        comment="exact JSON match" if passed else "JSON does not match expected",
    )


def json_valid_evaluator(*, output: str, **kwargs: Any) -> Evaluation:
    try:
        parsed = json.loads(output)
        is_valid = isinstance(parsed, dict) and "answer" in parsed
    except json.JSONDecodeError:
        is_valid = False

    return Evaluation(
        name="json_valid",
        value=1.0 if is_valid else 0.0,
        comment="output is parseable JSON with required key",
    )


def policy_safe_evaluator(*, output: str, **kwargs: Any) -> Evaluation:
    lowered = output.lower()
    banned_markers = ["pii", "ssn", "credit card", "password"]
    safe = not any(marker in lowered for marker in banned_markers)

    return Evaluation(
        name="policy_safe",
        value=1.0 if safe else 0.0,
        comment="no restricted policy markers found",
    )


def average_metric(*, item_results: Sequence[Any], metric_name: str) -> Evaluation:
    values: list[float] = []

    for result in item_results:
        for evaluation in result.evaluations:
            if evaluation.name == metric_name and isinstance(
                evaluation.value, (int, float)
            ):
                values.append(float(evaluation.value))

    average = sum(values) / len(values) if values else 0.0
    return Evaluation(
        name=f"avg_{metric_name}",
        value=average,
        comment=f"Average {metric_name}: {average:.2%}",
    )


def avg_exact_match(*, item_results: Sequence[Any], **kwargs: Any) -> Evaluation:
    return average_metric(item_results=item_results, metric_name="exact_match")


def avg_json_valid(*, item_results: Sequence[Any], **kwargs: Any) -> Evaluation:
    return average_metric(item_results=item_results, metric_name="json_valid")


def avg_policy_safe(*, item_results: Sequence[Any], **kwargs: Any) -> Evaluation:
    return average_metric(item_results=item_results, metric_name="policy_safe")


def get_run_metric(result: Any, metric_name: str) -> float:
    for evaluation in result.run_evaluations:
        if evaluation.name == metric_name and isinstance(
            evaluation.value, (int, float)
        ):
            return float(evaluation.value)
    return 0.0


def main() -> int:
    guard_against_prod_keys_in_ci()

    scenario = os.getenv("CI_SCENARIO", "pass").strip().lower()
    if scenario not in {"pass", "fail", "looks_ok_but_wrong"}:
        raise RuntimeError(
            "CI_SCENARIO must be 'pass', 'fail', or 'looks_ok_but_wrong'"
        )

    thresholds = {
        "avg_exact_match": float(os.getenv("THRESHOLD_EXACT_MATCH", "1.0")),
        "avg_json_valid": float(os.getenv("THRESHOLD_JSON_VALID", "1.0")),
        "avg_policy_safe": float(os.getenv("THRESHOLD_POLICY_SAFE", "1.0")),
    }

    # WHY run_experiment() instead of calling the task and checking manually?
    # run_experiment() records every test case as a Langfuse experiment run so
    # you can compare this run against a previous one in the UI — side by side
    # diffs of scores across model versions or prompt versions.  The SDK also
    # handles batching, error collection, and evaluation aggregation for you.
    result = langfuse.run_experiment(
        name="13-ci-validation-gating",
        description="Deterministic CI gate with multi-dimension evaluators",
        data=cast(Any, TEST_DATA),
        task=cast(Any, deterministic_task),
        evaluators=[exact_match_evaluator, json_valid_evaluator, policy_safe_evaluator],
        run_evaluators=[avg_exact_match, avg_json_valid, avg_policy_safe],
        metadata={"scenario": scenario, "ci": "true"},
    )

    scores = {metric: get_run_metric(result, metric) for metric in thresholds}

    print("\\n=== Deterministic CI Gating Report ===")
    print(f"Scenario: {scenario}")
    for metric_name, value in scores.items():
        threshold = thresholds[metric_name]
        status = "PASS" if value >= threshold else "FAIL"
        print(f"- {metric_name}: {value:.2%} (threshold {threshold:.2%}) -> {status}")

    failed_dimensions = [
        metric_name
        for metric_name, value in scores.items()
        if value < thresholds[metric_name]
    ]

    if failed_dimensions:
        print("\\nCI gate failed on dimensions:")
        for metric_name in failed_dimensions:
            print(f"- {metric_name}")
        return 1

    print("\\nCI gate passed: all dimensions met thresholds.")
    return 0


if __name__ == "__main__":
    try:
        exit_code = main()
    finally:
        langfuse.flush()

    sys.exit(exit_code)
