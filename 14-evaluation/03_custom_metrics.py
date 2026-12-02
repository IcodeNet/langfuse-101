"""03_custom_metrics.py — Domain-specific evaluation metrics for Northwind support.

Scenario
--------
The Northwind Outfitters QA team runs a nightly batch evaluation over the previous
day's support traces.  For each trace they compute three custom metrics:

  - `returns_accuracy`       — did the answer quote the correct 30-day window?
  - `product_completeness`   — did the answer name at least one product type?
  - `response_conciseness`   — was the response 2-5 sentences (house style)?

These are rule-based metrics (no LLM needed) that are cheap to run in
bulk and give quick signal on systematic failures.

Concept: batch evaluation
--------------------------
Rather than scoring traces one at a time, a batch evaluator runs offline
over a set of (question, answer) pairs.  Each score is attached to the
relevant trace by passing its `trace_id` to `create_score()`.

The trace_id is captured at generation time using `agent_span.trace_id`
(established in module 02) and stored in the `EvalCase` dataclass so the
batch metric pass can reference it without re-running any LLM calls.

Concept: custom metric design
-------------------------------
Good custom metrics are:
  1. Precise — a clear rule that always gives the same result
  2. Cheap — can run on thousands of traces per minute
  3. Actionable — a low score directly points to a specific failure

LLM-as-judge metrics (module 01) cover quality; custom rule-based metrics
cover correctness and compliance at scale.

Run
---
    uv sync
    cp .env.example .env  # needs LANGFUSE_* and AZURE_OPENAI_* keys
    uv run python 03_custom_metrics.py
"""

import os
import re
from dataclasses import dataclass, field
from urllib.parse import urlparse

from dotenv import load_dotenv
from langfuse import Langfuse, propagate_attributes
from openai import OpenAI

load_dotenv()


# ---------------------------------------------------------------------------
# Azure AI Foundry / Azure OpenAI helpers.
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
    normalized_url = raw_url.rstrip("/")
    host = urlparse(normalized_url).netloc.lower()
    if host.endswith("services.ai.azure.com"):
        raise RuntimeError(
            "AZURE_OPENAI_BASE_URL points to an Azure AI Foundry project endpoint. "
            "Use the Azure OpenAI resource endpoint instead, for example: "
            "https://<resource>.openai.azure.com/openai/v1/"
        )
    if (
        host.endswith("openai.azure.com")
        or host.endswith("cognitiveservices.azure.com")
    ) and not normalized_url.endswith("/openai/v1"):
        normalized_url = f"{normalized_url}/openai/v1"
    return f"{normalized_url}/"


langfuse = Langfuse(
    public_key=require_env("LANGFUSE_PUBLIC_KEY"),
    secret_key=require_env("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
)

openai_client = OpenAI(
    api_key=require_env("AZURE_OPENAI_API_KEY"),
    base_url=resolve_azure_openai_base_url(),
)
MODEL = os.getenv("AZURE_OPENAI_MODEL", "gpt-4o")

SYSTEM_PROMPT = "You are Flo, a Northwind Outfitters support assistant. Answer accurately and concisely. Do not give personalised safety advice."


# ---------------------------------------------------------------------------
# Custom metric functions — deterministic, no LLM required.
# ---------------------------------------------------------------------------


def metric_returns_accuracy(answer: str) -> tuple[float, str]:
    """Check that the returns window is stated correctly (30 days).

    Returns (score, comment).  Score is 1.0 if correct, 0.0 if wrong or absent.
    """
    if re.search(r"\b30[- ]days?\b|\bthirty days\b", answer, re.IGNORECASE):
        return 1.0, "Correct returns window (30 days) mentioned"
    if re.search(r"returns?|refund", answer, re.IGNORECASE):
        return 0.0, "returns mentioned but window not stated or incorrect"
    return 1.0, "returns not relevant to this answer"


NORTHWIND_PRODUCTS = [
    "standard delivery",
    "next-day delivery",
    "click & collect",
    "pre-order",
    "made-to-order",
    "trail club",
]


def metric_product_completeness(answer: str) -> tuple[float, str]:
    """Check that at least one Northwind product type is named."""
    answer_lower = answer.lower()
    named = [p for p in NORTHWIND_PRODUCTS if p in answer_lower]
    if named:
        return 1.0, f"Products named: {named}"
    return 0.0, "No specific product type mentioned"


def metric_response_conciseness(answer: str) -> tuple[float, str]:
    """Check that the response is 2-5 sentences (Northwind house style)."""
    sentences = [s.strip() for s in re.split(r"[.!?]+", answer) if s.strip()]
    count = len(sentences)
    if 2 <= count <= 5:
        return 1.0, f"{count} sentences — within target range (2-5)"
    return 0.0, f"{count} sentences — outside target range (2-5)"


ALL_METRICS = [
    ("returns_accuracy", metric_returns_accuracy),
    ("product_completeness", metric_product_completeness),
    ("response_conciseness", metric_response_conciseness),
]


# ---------------------------------------------------------------------------
# Trace generation + batch metric runner.
# ---------------------------------------------------------------------------


@dataclass
class EvalCase:
    question: str
    customer_id: str
    trace_id: str = ""
    answer: str = ""
    scores: dict[str, float] = field(default_factory=dict)


def generate_and_collect(cases: list[EvalCase]) -> None:
    """Run support agent for each case; record trace_id and answer."""
    for case in cases:
        agent_span = langfuse.start_observation(
            name="support-query-for-eval",
            as_type="agent",
            input={"customer_id": case.customer_id, "question": case.question},
            metadata={"batch": "nightly-eval"},
        )
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": case.question},
        ]
        gen = agent_span.start_observation(
            name="answer", as_type="generation", model=MODEL, input=messages
        )
        resp = openai_client.chat.completions.create(
            model=MODEL, messages=messages, max_tokens=200
        )
        case.answer = resp.choices[0].message.content or ""
        gen.update(
            output=case.answer,
            usage_details={
                "prompt_tokens": resp.usage.prompt_tokens,
                "completion_tokens": resp.usage.completion_tokens,
                "total_tokens": resp.usage.total_tokens,
            },
        )
        gen.end()
        agent_span.update(output={"answer": case.answer})
        case.trace_id = agent_span.trace_id
        agent_span.end()


def run_batch_metrics(cases: list[EvalCase]) -> None:
    """Apply all custom metrics to each case; attach scores to traces."""
    print("\n--- Batch metric results ---\n")
    for case in cases:
        print(f"Q: {case.question[:70]}...")
        for metric_name, metric_fn in ALL_METRICS:
            score_value, comment = metric_fn(case.answer)
            case.scores[metric_name] = score_value

            # Attach to the trace by its ID (post-hoc, trace already closed).
            langfuse.create_score(
                trace_id=case.trace_id,
                name=metric_name,
                value=score_value,
                data_type="BOOLEAN",
                comment=comment,
            )
        print(f"   Scores: {case.scores}\n")


def main() -> None:
    with propagate_attributes(tags=["14-evaluation"]):
        cases = [
            EvalCase(
                "How long do I have to return an unused jacket?",
                "eval-cust-001",
            ),
            EvalCase(
                "What delivery options does Northwind offer?",
                "eval-cust-002",
            ),
            EvalCase(
                "Tell me everything about Northwind in as much detail as possible.",
                "eval-cust-003",
            ),
        ]

        print("--- Generating support answers ---\n")
        generate_and_collect(cases)

        run_batch_metrics(cases)

        langfuse.flush()
        print("All traces and scores sent.")
        print("In Langfuse → Scores, filter by 'response_conciseness = 0' to find")
        print("answers that were too long or too short for house style.")


if __name__ == "__main__":
    main()
