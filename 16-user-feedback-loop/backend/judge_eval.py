"""judge_eval.py — Rung 5: LLM-as-a-Judge calibration against client feedback.

This script closes the full feedback loop started in Rungs 1-4 for Flo,
the Northwind Outfitters support assistant:

  Rung 4 produced a "user-approved-responses" dataset where each item contains:
    - input.question      — the original user question
    - expected_output     — the agent reply the user rated 👍
    - metadata.trace_id   — the Langfuse trace that originally produced the reply

    This script:
        1. Reads every item in that dataset.
        2. Asks a judge LLM to score each response on a flat faithfulness axis and
             a decomposed compliance family:
                 • faithfulness (0-1): Is the reply grounded in Northwind product facts?
                 • compliance_verdict: pass / warn / fail
                 • compliance_category: which compliance area owns the issue
                 • compliance_severity: low / medium / high / critical
    3. Attaches judge scores back to the ORIGINAL trace so they appear
       alongside the user_feedback score already on that trace.
    4. Prints a calibration table comparing user score vs judge score.
    5. Detects rubric blind spots and prints them as ready-to-paste few-shot examples.

  JUDGE_SYSTEM is imported from prompts.py (single source of truth).
  Edit prompts.py — not this file — to tune the rubric or add few-shot examples.

  If the judge consistently disagrees with users who clicked 👍, the rubric
  needs tuning — see the RUBRIC BLIND SPOTS output at the end.

Run
---
    uv run python judge_eval.py

Requirements
------------
    LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_HOST in .env
    AZURE_OPENAI_API_KEY, AZURE_OPENAI_BASE_URL, AZURE_OPENAI_MODEL in .env
    At least one item in the "user-approved-responses" dataset (do Rung 4 first).
"""

import json
import os
from urllib.parse import urlparse

from dotenv import load_dotenv
from langfuse import Langfuse, propagate_attributes
from prompts import JUDGE_SYSTEM

load_dotenv()

DATASET_NAME = "user-approved-responses"

# ---------------------------------------------------------------------------
# Langfuse setup
# ---------------------------------------------------------------------------


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def resolve_azure_openai_base_url() -> str:
    raw_url = os.getenv("AZURE_OPENAI_BASE_URL") or os.getenv("AZURE_OPENAI_ENDPOINT")
    if not raw_url:
        raise RuntimeError(
            "Missing required environment variable: AZURE_OPENAI_BASE_URL or AZURE_OPENAI_ENDPOINT"
        )
    normalized = raw_url.rstrip("/")
    host = urlparse(normalized).netloc.lower()
    if (
        host.endswith("openai.azure.com")
        or host.endswith("cognitiveservices.azure.com")
    ) and not normalized.endswith("/openai/v1"):
        normalized = f"{normalized}/openai/v1"
    return f"{normalized}/"


langfuse = Langfuse(
    public_key=require_env("LANGFUSE_PUBLIC_KEY"),
    secret_key=require_env("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
)

# ---------------------------------------------------------------------------
# Azure OpenAI — graceful fallback so importing this module doesn't crash
# if AZURE_OPENAI_API_KEY is absent (e.g. in unit tests).
# ---------------------------------------------------------------------------


def _get_openai_client():
    api_key = os.getenv("AZURE_OPENAI_API_KEY")
    if not api_key or api_key.startswith("<"):
        return None, None
    try:
        from openai import OpenAI

        return OpenAI(
            api_key=api_key, base_url=resolve_azure_openai_base_url()
        ), os.getenv("AZURE_OPENAI_MODEL", "gpt-4o")
    except Exception:
        return None, None


openai_client, MODEL = _get_openai_client()

if openai_client is None:
    print(
        "[WARN] AZURE_OPENAI_API_KEY not set — judge will use deterministic fallback."
    )


def run_judge(question: str, reply: str, judge_trace_id: str) -> dict:
    """
    Call the judge LLM (or deterministic fallback if no Azure key is set).
    The judge's own generation is recorded as a separate trace in Langfuse
    so you can inspect its reasoning if a score looks wrong.
    """
    if openai_client is None:
        words = reply.split()
        score = 0.8 if len(words) >= 10 else 0.4
        return {
            "faithfulness": score,
            "compliance_verdict": "pass",
            "compliance_category": "none",
            "compliance_severity": "low",
            "faithfulness_reason": "deterministic fallback (no LLM key)",
            "compliance_reason": "deterministic fallback (no LLM key)",
        }

    messages = [
        {"role": "system", "content": JUDGE_SYSTEM},
        {"role": "user", "content": f"Question: {question}\n\nAgent reply: {reply}"},
    ]
    judge_span = langfuse.start_observation(
        name="judge-calibration-run",
        as_type="agent",
        input={"question": question, "reply": reply},
        metadata={"evaluated_trace_id": judge_trace_id},
    )
    gen = judge_span.start_observation(
        name="judge-generation",
        as_type="generation",
        model=MODEL,
        input=messages,
    )
    resp = openai_client.chat.completions.create(
        model=MODEL,
        messages=messages,
        response_format={"type": "json_object"},
        max_tokens=200,
    )
    raw = resp.choices[0].message.content or "{}"
    gen.update(
        output=raw,
        usage_details={
            "prompt_tokens": resp.usage.prompt_tokens,
            "completion_tokens": resp.usage.completion_tokens,
            "total_tokens": resp.usage.total_tokens,
        },
    )
    gen.end()
    judge_span.update(output=raw)
    judge_span.end()

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {
            "faithfulness": 0.0,
            "compliance_verdict": "fail",
            "compliance_category": "unsupported_claim",
            "compliance_severity": "high",
            "faithfulness_reason": "parse error",
            "compliance_reason": "parse error",
        }


def attach_judge_scores(trace_id: str, scores: dict) -> None:
    """
    Write judge scores back to the ORIGINAL Northwind support trace.
    """
    langfuse.create_score(
        trace_id=trace_id,
        name="faithfulness",
        value=float(scores.get("faithfulness", 0.0)),
        data_type="NUMERIC",
        comment=scores.get("faithfulness_reason", ""),
    )
    langfuse.create_score(
        trace_id=trace_id,
        name="compliance_verdict",
        value=str(scores.get("compliance_verdict", "warn")).lower(),
        data_type="CATEGORICAL",
        comment=scores.get("compliance_reason", ""),
    )
    langfuse.create_score(
        trace_id=trace_id,
        name="compliance_category",
        value=str(scores.get("compliance_category", "none")).lower(),
        data_type="CATEGORICAL",
        comment="Which compliance area owns this issue.",
    )
    langfuse.create_score(
        trace_id=trace_id,
        name="compliance_severity",
        value=str(scores.get("compliance_severity", "medium")).lower(),
        data_type="CATEGORICAL",
        comment="How urgently this trace should be reviewed.",
    )


def main() -> None:
    print(f"Loading dataset: {DATASET_NAME!r}\n")

    try:
        dataset = langfuse.get_dataset(DATASET_NAME)
    except Exception as e:
        print(f"Could not load dataset: {e}")
        print(
            "Run Rung 4 first: ask a question, click 👍, then click 'Add to Dataset'."
        )
        return

    items = dataset.items
    if not items:
        print("Dataset is empty. Run Rung 4 first.")
        return

    print(f"Found {len(items)} item(s). Running judge...\n")
    print(f"{'#':<4} {'Question':<45} {'User':>6} {'Faith':>6} {'Comp':>8} {'Sev':>8}")
    print("-" * 72)

    blind_spots = []

    with propagate_attributes(tags=["16-user-feedback-loop", "rung-5-judge"]):
        for i, item in enumerate(items, start=1):
            question = (item.input or {}).get("question", "(no question)")
            expected = item.expected_output or ""
            trace_id = (item.metadata or {}).get("trace_id", "")
            user_score = 1.0

            scores = run_judge(question, expected, trace_id)
            if trace_id:
                attach_judge_scores(trace_id, scores)

            faithfulness = scores.get("faithfulness", 0.0)
            compliance = scores.get("compliance_verdict", "warn")
            severity = scores.get("compliance_severity", "medium")
            q_display = question[:43] + ".." if len(question) > 45 else question
            print(
                f"{i:<4} {q_display:<45} {user_score:>6.1f} {faithfulness:>6.2f} {compliance:>8} {severity:>8}"
            )

            if faithfulness < 0.6:
                blind_spots.append(
                    {
                        "question": question,
                        "reply": expected,
                        "faithfulness": faithfulness,
                        "faithfulness_reason": scores.get("faithfulness_reason", ""),
                    }
                )

    langfuse.flush()

    print("\n" + "=" * 72)
    print("CALIBRATION SUMMARY")
    print("=" * 72)
    print("User score is always 1.0 (only 👍 items reach the dataset).")
    print()
    print("Judge scores now appear on each original trace in Langfuse:")
    print("  Traces → open a trace → Scores tab")
    print("  → user_feedback (Rung 2) + business-outcome (Rung 3)")
    print("    + faithfulness + compliance_verdict/category/severity  (this script)")
    print()
    print("Score Analytics → compare faithfulness vs user_feedback")
    print("  Divergent traces = rubric blind spots.")

    if blind_spots:
        print()
        print("=" * 72)
        print(
            f"RUBRIC BLIND SPOTS DETECTED  ({len(blind_spots)} of {len(items)} items)"
        )
        print("=" * 72)
        print(
            "These are traces where the user clicked 👍 but the judge scored low.\n"
            "The judge's rubric has a blind spot for responses like these.\n"
        )
        print(
            "Fix: paste the examples below into JUDGE_FEW_SHOT in prompts.py\n"
            "     (single source of truth — all scripts import from there).\n"
            "Re-run this script — the gap should close.\n"
        )
        print("─" * 72)
        print("# ── Paste into JUDGE_FEW_SHOT in prompts.py ──────────────────")
        print()
        for bs in blind_spots:
            print(f'Q: "{bs["question"]}"')
            print(f'A: "{bs["reply"]}"')
            print(f'Score: {{"faithfulness": 0.9, "compliance_verdict": "pass",')
            print(
                f'        "compliance_category": "none", "compliance_severity": "low",'
            )
            print(
                f'        "faithfulness_reason": "User approved — acceptable first-contact Northwind reply.",'
            )
            print(
                f'        "compliance_reason": "No personalised safety advice given."}}'
            )
            print(f'# Judge originally said: "{bs["faithfulness_reason"]}"')
            print()
        print("─" * 72)
    else:
        print()
        print("✓ No blind spots detected — judge aligns with user feedback.")
        print("  Safe to enable autonomous monitoring on live traffic.")


if __name__ == "__main__":
    main()
