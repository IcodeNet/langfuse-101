"""02_parallel_agents.py — Parallel fact-checking agents with aggregation.

Scenario
--------
Before surfacing a delivery-price claim to a customer, the Northwind Outfitters support
system runs three parallel fact-checking agents:
  - RatesChecker   — verifies the quoted delivery price against the price list
  - ReturnsChecker — confirms the Returns Promise is accurately described
  - ToneChecker    — ensures the language is suitable for a customer

All three run concurrently.  Their results are aggregated and a final
verdict is produced: allow the response through or flag it for review.

Concept: parallel agent execution
------------------------------------
Running agents in parallel (Python `concurrent.futures.ThreadPoolExecutor`)
cuts end-to-end latency: three sequential 300ms LLM calls become one
~300ms fan-out.

Langfuse traces parallel execution correctly — each concurrent span
captures its own start/end time, so the timeline view shows overlapping
bars for the three checkers, making the parallelism visible.

Concept: trace fan-out from a parent span
-------------------------------------------
All three checker spans are started on the *same parent span* before any
of them finishes.  Langfuse groups them as siblings under that parent.
The parent span ends only after all threads complete.

Run
---
    uv sync
    cp .env.example .env  # needs LANGFUSE_* and AZURE_OPENAI_* keys
    uv run python 02_parallel_agents.py
"""

import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any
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


# ---------------------------------------------------------------------------
# Checker functions — each runs as a child span of the parent.
# ---------------------------------------------------------------------------


def _run_checker(
    parent_span: Any,
    checker_name: str,
    system_prompt: str,
    text_to_check: str,
) -> dict[str, Any]:
    """Generic checker: run an LLM evaluation and record it as a child span.

    Returns {"checker": name, "verdict": "pass"|"fail", "reason": str}.
    """
    span = parent_span.start_observation(
        name=checker_name,
        as_type="agent",
        input={"text": text_to_check},
    )
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Check this text:\n\n{text_to_check}"},
    ]
    try:
        resp = openai_client.chat.completions.create(
            model=MODEL, messages=messages, max_tokens=100
        )
        raw = resp.choices[0].message.content or ""
        verdict = "pass" if "pass" in raw.lower() else "fail"
        result: dict[str, Any] = {
            "checker": checker_name,
            "verdict": verdict,
            "reason": raw,
        }
        span.update(
            output=result,
            usage_details={
                "prompt_tokens": resp.usage.prompt_tokens,
                "completion_tokens": resp.usage.completion_tokens,
                "total_tokens": resp.usage.total_tokens,
            },
            level="DEFAULT" if verdict == "pass" else "WARNING",
        )
    except Exception as exc:
        result = {"checker": checker_name, "verdict": "error", "reason": str(exc)}
        span.update(output=result, level="ERROR", status_message=str(exc))
    finally:
        span.end()

    print(f"  [{checker_name}] {result['verdict'].upper()}")
    return result


CHECKERS = [
    (
        "rates-checker",
        "You are a Northwind Outfitters delivery-price fact-checker. Check whether the "
        "delivery prices mentioned are plausible for a UK outdoor-gear shop "
        "(typically free to £10). Reply with 'PASS' or 'FAIL' and a brief reason.",
    ),
    (
        "returns-checker",
        "You are a returns accuracy checker. Verify that any returns claims are "
        "correct: unused items within 30 days of delivery, or 60 days for Trail Club members. "
        "Reply with 'PASS' or 'FAIL' and a brief reason.",
    ),
    (
        "tone-checker",
        "You are a compliance tone checker. Verify the text does not give "
        "direct safety advice (e.g. 'you should', 'I recommend'). "
        "Reply with 'PASS' or 'FAIL' and a brief reason.",
    ),
]


def parallel_fact_check(draft_response: str, customer_id: str) -> dict[str, Any]:
    """Run all checkers in parallel; aggregate the verdict.

    Returns the final verdict and the individual checker results.
    """
    parent_span = langfuse.start_observation(
        name="parallel-fact-check",
        as_type="agent",
        input={"draft": draft_response, "customer_id": customer_id},
    )

    results: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # Fan out: submit all checkers concurrently.
    # ------------------------------------------------------------------
    with ThreadPoolExecutor(max_workers=len(CHECKERS)) as pool:
        futures = {
            pool.submit(_run_checker, parent_span, name, prompt, draft_response): name
            for name, prompt in CHECKERS
        }
        for future in as_completed(futures):
            results.append(future.result())

    # ------------------------------------------------------------------
    # Aggregate: pass only if ALL checkers pass.
    # ------------------------------------------------------------------
    overall = "pass" if all(r["verdict"] == "pass" for r in results) else "fail"
    parent_span.update(
        output={"overall": overall, "checks": results},
        level="DEFAULT" if overall == "pass" else "WARNING",
        status_message=None if overall == "pass" else "One or more checks failed",
    )
    parent_span.end()

    print(f"\nOverall verdict: {overall.upper()}")
    return {"overall": overall, "checks": results}


def main() -> None:
    with propagate_attributes(tags=["10-multi-agent-systems"]):
        # A draft response that should pass all checks.
        passing_draft = (
            "Northwind Standard Delivery currently costs £3.95 and is free on orders over £50. "
            "Unused items can be returned within 30 days of delivery, or 60 days for Trail Club members, "
            "and refunds go back to the original payment method."
        )

        print("--- Example 1: Well-formed draft (should pass all checks) ---\n")
        parallel_fact_check(passing_draft, "qa-internal")

        # A draft that contains a problematic advice phrase.
        failing_draft = (
            "You should buy the expedition tent today; delivery is £49 but it is totally "
            "safe for any climb, and you can return anything at any time."
        )

        print("\n--- Example 2: Draft with issues (should flag) ---\n")
        parallel_fact_check(failing_draft, "qa-internal")

        langfuse.flush()
        print("\nTraces sent. In Langfuse the timeline view shows the three")
        print("checker spans overlapping — confirming parallel execution.")


if __name__ == "__main__":
    main()
