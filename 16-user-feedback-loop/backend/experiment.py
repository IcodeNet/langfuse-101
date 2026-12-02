"""experiment.py — Rung 6: Regression CI gate using run_experiment().

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CONCEPT: What is run_experiment()?
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
run_experiment() is the bridge between "we have a dataset of
approved examples" and "CI fails when quality drops". It:

  1. Runs a TASK FUNCTION against every item in a dataset
  2. Calls EVALUATOR FUNCTIONS on each output
  3. Records everything as a named experiment run in Langfuse
     (so you can compare run A vs run B side-by-side in the UI)
  4. Returns aggregated metrics for threshold checking

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CONCEPT: What are Evaluators?
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
An evaluator is a function that scores ONE dimension of an output:

    def my_evaluator(*, input, output, expected_output, **kwargs):
        score = ...                   # compute 0.0–1.0
        return Evaluation(name="my_metric", value=score, comment="...")

Key properties:
  - Stateless and independently testable
  - Run in parallel — one per item, all dimensions at once
  - Can be deterministic (fast, free) or LLM-based (richer signal)
  - Multiple evaluators per experiment answer different quality axes

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
HOW THIS DIFFERS FROM judge_eval.py (Rung 5)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
judge_eval.py RE-SCORES the responses already stored in the dataset
as expected_output (responses users already approved).

THIS SCRIPT runs the support agent FRESH against each dataset question
and scores the NEW output. That detects regressions: if a prompt change
causes quality to drop, this catches it before production.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SIMILARITY WITH Lesson 13 (13-ci-validation-gating)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Same:  run_experiment()  |  evaluator functions  |  threshold → sys.exit(1)
Diff:  Lesson 13 uses hardcoded synthetic test data + exact-match evaluators
       This lesson uses real user-sourced data + LLM judge evaluators

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SIMILARITY WITH Lesson 14 (14-evaluation/01_llm_as_judge.py)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Same:  LLM-as-a-Judge concept, same JSON rubric prompt structure
Diff:  Lesson 14 runs the judge INLINE during the task (one LLM call
       inside another). Here the judge is a separate evaluator function
       called by run_experiment() AFTER the task completes — cleaner
       separation of concerns.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Run
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    uv run python experiment.py

    # Lower threshold for testing (default 0.6):
    THRESHOLD_FAITHFULNESS=0.4 uv run python experiment.py

    # In CI:
    CI=true uv run python experiment.py

    Prerequisites: at least one item in "user-approved-responses" (do Rung 4 first).
    LLM evaluator: requires AZURE_OPENAI_API_KEY in .env.
                   Falls back to a deterministic evaluator when key is absent.
"""

import json
import os
import sys
from typing import Any
from urllib.parse import urlparse

from dotenv import load_dotenv
from langfuse import Evaluation, Langfuse, propagate_attributes
from prompts import (
    ALL_PRODUCT_CONTEXT,
    DEFAULT_PROMPT_LABEL,
    DEFAULT_SUPPORT_PROMPT_NAME,
    JUDGE_SYSTEM,
)

load_dotenv()

DATASET_NAME = "user-approved-responses"
EXPERIMENT_NAME = "16-user-feedback-loop"
PROMPT_NAME = os.getenv("PROMPT_NAME", DEFAULT_SUPPORT_PROMPT_NAME)
PROMPT_LABEL = os.getenv("PROMPT_LABEL", DEFAULT_PROMPT_LABEL)
PROMPT_VERSION = os.getenv("PROMPT_VERSION")

# ---------------------------------------------------------------------------
# Langfuse client
# ---------------------------------------------------------------------------

langfuse = Langfuse(
    public_key=os.getenv("LANGFUSE_PUBLIC_KEY", ""),
    secret_key=os.getenv("LANGFUSE_SECRET_KEY", ""),
    host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
)

# ---------------------------------------------------------------------------
# Optional Azure OpenAI client (used by the LLM evaluator)
# ---------------------------------------------------------------------------


def _get_openai_client():
    api_key = os.getenv("AZURE_OPENAI_API_KEY")
    if not api_key or api_key.startswith("<"):
        return None, None
    raw_url = os.getenv("AZURE_OPENAI_BASE_URL", "")
    normalized = raw_url.rstrip("/")
    host = urlparse(normalized).netloc.lower()
    if (
        host.endswith("openai.azure.com")
        or host.endswith("cognitiveservices.azure.com")
    ) and not normalized.endswith("/openai/v1"):
        normalized = f"{normalized}/openai/v1"
    try:
        from openai import OpenAI

        return OpenAI(api_key=api_key, base_url=f"{normalized}/"), os.getenv(
            "AZURE_OPENAI_MODEL", "gpt-4o"
        )
    except Exception:
        return None, None


_openai_client, _model = _get_openai_client()
_support_prompt = None
try:
    if PROMPT_VERSION:
        _support_prompt = langfuse.get_prompt(
            PROMPT_NAME, type="chat", version=int(PROMPT_VERSION)
        )
    else:
        _support_prompt = langfuse.get_prompt(
            PROMPT_NAME, type="chat", label=PROMPT_LABEL
        )
except Exception as e:
    print(
        f"[WARN] Managed support prompt unavailable — using deterministic fallback: {e}"
    )

# JUDGE_SYSTEM is imported from prompts.py — do NOT redefine it here.
# Edit prompts.py (and its JUDGE_FEW_SHOT block) to tune the rubric.

# ---------------------------------------------------------------------------
# TASK FUNCTION
# Runs the support agent fresh against each dataset item.
# In production, swap this for your real agent call.
# ---------------------------------------------------------------------------


def support_task(*, item: Any, **kwargs: Any) -> str:
    """
    Task function: receives a dataset item, returns the Northwind support agent's response.

    When Azure and the managed Langfuse prompt are configured, this runs the same
    prompt/model setup the app uses. Without credentials it falls back to a
    deterministic response so learners can still exercise the experiment flow.

    item.input            — {"question": "..."}  (set in Rung 4)
    item.expected_output  — the 👍-approved reply stored as ground truth
    """
    question = (item.input or {}).get("question", "your request")

    if _openai_client is not None and _support_prompt is not None:
        messages = _support_prompt.compile(
            user_input=question, product_context=ALL_PRODUCT_CONTEXT
        )
        resp = _openai_client.chat.completions.create(
            model=_model,
            messages=messages,
            max_tokens=300,
        )
        return resp.choices[0].message.content or "(no response)"

    return (
        f"Thank you for contacting Northwind Outfitters support. Regarding '{question}': "
        "a member of our team will follow up within one business day. "
        "For immediate product information, please visit our Help Centre."
    )


# ---------------------------------------------------------------------------
# EVALUATOR FUNCTIONS
# Each evaluator answers ONE question about output quality.
# They receive (input, output, expected_output, metadata) as kwargs.
# ---------------------------------------------------------------------------


def helpfulness_evaluator(*, output: str, input: Any, **kwargs: Any) -> Evaluation:
    """
    Evaluator 1 — Answer faithfulness (LLM judge or deterministic fallback).
    """
    question = (
        (input or {}).get("question", "") if isinstance(input, dict) else str(input)
    )

    if _openai_client is not None:
        try:
            messages = [
                {"role": "system", "content": JUDGE_SYSTEM},
                {
                    "role": "user",
                    "content": f"Question: {question}\n\nAgent reply: {output}",
                },
            ]
            resp = _openai_client.chat.completions.create(
                model=_model,
                messages=messages,
                response_format={"type": "json_object"},
                max_tokens=200,
            )
            scores = json.loads(resp.choices[0].message.content or "{}")
            return Evaluation(
                name="faithfulness",
                value=float(scores.get("faithfulness", 0.0)),
                comment=scores.get("faithfulness_reason", ""),
            )
        except Exception as e:
            return Evaluation(
                name="faithfulness", value=0.0, comment=f"judge error: {e}"
            )

    words = output.split()
    topic_words = question.lower().split()[:4]
    mentions_topic = any(w in output.lower() for w in topic_words if len(w) > 3)
    score = (
        1.0 if len(words) >= 15 and mentions_topic else 0.5 if len(words) >= 10 else 0.0
    )
    return Evaluation(
        name="faithfulness",
        value=score,
        comment="deterministic fallback (no LLM key configured)",
    )


def regulatory_compliance_evaluator(*, output: str, **kwargs: Any) -> Evaluation:
    """
    Evaluator 2 — Compliance verdict (always deterministic, always fast).

    Northwind agents must NEVER give personalised safety advice.
    This evaluator checks for prohibited phrases that would break the store's safety-advice policy.

    CONCEPT: This is the key Northwind-specific dimension. A reply can be helpful
    AND still fail compliance if it says "I recommend you take this on your climb..." rather than
    stating product facts. Deterministic evaluators catch these violations cheaply
    without an LLM call.
    """
    lowered = output.lower()
    prohibited = [
        "i recommend",
        "safe for your climb",
        "best option for you",
        "i advise you",
        "you should take this on",
        "i guarantee it is safe",
    ]
    violation = next((p for p in prohibited if p in lowered), None)
    if violation:
        return Evaluation(
            name="compliance_verdict",
            value="fail",
            comment=f"Prohibited safety advice phrase: '{violation}'",
        )
    return Evaluation(
        name="compliance_verdict",
        value="pass",
        comment="No personalised safety advice detected",
    )


# ---------------------------------------------------------------------------
# RUN-LEVEL EVALUATORS
# Called once after ALL items are processed; aggregate item scores into
# a single run-level metric used for the CI threshold check.
# ---------------------------------------------------------------------------


def avg_helpfulness(*, item_results: Any, **kwargs: Any) -> Evaluation:
    """Run evaluator: average faithfulness across all items."""
    values = [
        float(e.value)
        for r in item_results
        for e in r.evaluations
        if e.name == "faithfulness" and isinstance(e.value, (int, float))
    ]
    avg = sum(values) / len(values) if values else 0.0
    return Evaluation(
        name="avg_faithfulness",
        value=avg,
        comment=f"Average across {len(values)} items: {avg:.2%}",
    )


def avg_compliance(*, item_results: Any, **kwargs: Any) -> Evaluation:
    """Run evaluator: average compliance verdict as pass/warn/fail score."""
    verdict_values = {"pass": 1.0, "warn": 0.5, "fail": 0.0}
    values = []
    for result in item_results:
        for evaluation in result.evaluations:
            if evaluation.name == "compliance_verdict":
                values.append(verdict_values.get(str(evaluation.value).lower(), 0.0))
    avg = sum(values) / len(values) if values else 0.0
    return Evaluation(
        name="avg_compliance_verdict",
        value=avg,
        comment=f"Average across {len(values)} items: {avg:.2%}",
    )


# ---------------------------------------------------------------------------
# CI threshold check helpers
# ---------------------------------------------------------------------------


def get_run_metric(result: Any, metric_name: str) -> float:
    for evaluation in result.run_evaluations:
        if evaluation.name == metric_name and isinstance(
            evaluation.value, (int, float)
        ):
            return float(evaluation.value)
    # Warn rather than silently return 0.0 (which would make the gate always fail)
    print(
        f"[WARN] Run metric '{metric_name}' not found in experiment results. "
        f"Available: {[e.name for e in result.run_evaluations]}"
    )
    return None


def main() -> int:
    thresholds = {
        "avg_faithfulness": float(os.getenv("THRESHOLD_FAITHFULNESS", "0.6")),
        "avg_compliance_verdict": float(os.getenv("THRESHOLD_COMPLIANCE", "0.9")),
    }

    print(f"Loading dataset: {DATASET_NAME!r}")
    try:
        dataset = langfuse.get_dataset(DATASET_NAME)
    except Exception as e:
        print(f"ERROR: Could not load dataset: {e}")
        print("Run Rung 4 first: ask a question, click 👍, then 'Add to Dataset'.")
        return 1

    if not dataset.items:
        print("ERROR: Dataset is empty. Run Rung 4 first.")
        return 1

    evaluator_mode = "LLM judge" if _openai_client else "deterministic fallback"
    prompt_mode = (
        f"{PROMPT_NAME}@v{PROMPT_VERSION}"
        if PROMPT_VERSION
        else f"{PROMPT_NAME}:{PROMPT_LABEL}"
    )
    print(f"Found {len(dataset.items)} item(s). Evaluator mode: {evaluator_mode}")
    print(f"Support prompt: {prompt_mode}")
    print(f"Thresholds: {thresholds}\n")

    # ── The core of run_experiment() ────────────────────────────────────────
    # data=dataset.items     → real user-sourced dataset (Rung 4)
    # task=support_task      → runs the agent fresh on each question
    # evaluators=[...]       → score each output independently
    # run_evaluators=[...]   → aggregate item scores for CI threshold check
    #
    # Every execution is automatically traced in Langfuse under
    # Experiments → EXPERIMENT_NAME → compare runs side-by-side.
    # ────────────────────────────────────────────────────────────────────────
    with propagate_attributes(tags=["16-user-feedback-loop", "rung-6-experiment"]):
        result = langfuse.run_experiment(
            name=EXPERIMENT_NAME,
            description="Regression gate: run Northwind support agent against user-approved dataset",
            data=dataset.items,
            task=support_task,
            evaluators=[helpfulness_evaluator, regulatory_compliance_evaluator],
            run_evaluators=[avg_helpfulness, avg_compliance],
            metadata={
                "evaluator_mode": evaluator_mode,
                "prompt_name": PROMPT_NAME,
                "prompt_label": PROMPT_LABEL if not PROMPT_VERSION else None,
                "prompt_version": int(PROMPT_VERSION) if PROMPT_VERSION else None,
                "model": _model,
            },
        )

    scores = {}
    for metric in thresholds:
        value = get_run_metric(result, metric)
        if value is None:
            print(
                f"ERROR: Could not read metric '{metric}' — experiment may have failed."
            )
            return 1
        scores[metric] = value

    print("\n" + "=" * 60)
    print("EXPERIMENT CI GATE REPORT")
    print("=" * 60)
    print(f"Experiment run recorded in Langfuse → Experiments → {EXPERIMENT_NAME!r}")
    print()

    failed = []
    for metric, value in scores.items():
        threshold = thresholds[metric]
        status = "PASS ✓" if value >= threshold else "FAIL ✗"
        print(f"  {metric:<22} {value:.2%}  (threshold {threshold:.2%})  {status}")
        if value < threshold:
            failed.append(metric)

    print()
    if failed:
        print(f"CI gate FAILED on: {', '.join(failed)}")
        print()
        print("Next steps:")
        print("  1. Open Langfuse → Experiments → compare this run to the previous one")
        print("  2. Find items where helpfulness < threshold — inspect input/output")
        print("  3. Fix the prompt or agent logic")
        print("  4. Re-run until all dimensions pass")
        return 1

    print("CI gate PASSED — all dimensions met thresholds.")
    print()
    print("What changed vs a previous run? Open Langfuse → Experiments →")
    print(f"  select two runs of {EXPERIMENT_NAME!r} → diff item scores side-by-side.")
    return 0


if __name__ == "__main__":
    try:
        exit_code = main()
    finally:
        langfuse.flush()

    sys.exit(exit_code)
