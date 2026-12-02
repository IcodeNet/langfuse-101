"""03_error_handling.py — Graceful degradation when tools fail.

Scenario
--------
The Northwind Outfitters support agent calls a live delivery-rates API to answer:
"What does Next-Day Delivery cost right now?"

Sometimes the rates API is unavailable.  We implement:
  1. A retry loop with exponential back-off (traces each attempt)
  2. A fallback to cached rates if all retries fail
  3. level="ERROR" / level="WARNING" on spans to flag problems visibly
     in the Langfuse dashboard

Concept: level on observations
---------------------------------
Every span/generation/tool observation has a `level` field:
  - "DEFAULT"  — normal execution
  - "WARNING"  — degraded (fallback used, partial data, slow)
  - "ERROR"    — failure that impacted the customer response

Setting the right level lets you filter for problems in Langfuse's
trace list without reading every trace manually.

Concept: status_message
-------------------------
`status_message` is a free-text field that appears next to the level
in the Langfuse UI.  Use it to store the error message or the reason
for a warning so you can diagnose issues without opening the full trace.

Run
---
    uv sync
    cp .env.example .env  # only needs LANGFUSE_* keys
    uv run python 03_error_handling.py
"""

import os
import time
from typing import Any

from dotenv import load_dotenv
from langfuse import Langfuse

load_dotenv()

langfuse = Langfuse(
    public_key=os.environ["LANGFUSE_PUBLIC_KEY"],
    secret_key=os.environ["LANGFUSE_SECRET_KEY"],
    host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
)

# ---------------------------------------------------------------------------
# Simulated rate data — used as the fallback when the live API is down.
# ---------------------------------------------------------------------------
CACHED_RATES: dict[str, float] = {
    "Standard Delivery": 3.95,
    "Next-Day Delivery": 5.95,
    "Click & Collect":   0.00,
    "Pre-order 30":      3.95,
}


def _live_rates_api(delivery_option: str, attempt: int) -> float:
    """Simulated external rates API that fails on the first two attempts."""
    if attempt < 2:
        raise ConnectionError(f"Rates API unreachable (attempt {attempt + 1})")
    return CACHED_RATES.get(delivery_option, 0.0)


def fetch_rate_with_retry(
    parent_span: Any,
    delivery_option: str,
    max_retries: int = 3,
) -> dict[str, Any]:
    """Fetch the live rate, retrying up to max_retries times.

    Each attempt is traced as its own child span of parent_span so you
    can see the full retry history in Langfuse.

    Concept: per-attempt child spans
    ----------------------------------
    Tracing each retry individually (not just the overall outcome) lets
    you measure retry latency, see exactly where failures occurred, and
    detect patterns like "always fails on attempt 1 but succeeds on 2".
    """
    last_error: Exception | None = None

    for attempt in range(max_retries):
        attempt_span = parent_span.start_observation(
            name=f"rates-api-attempt-{attempt + 1}",
            as_type="tool",
            input={"delivery_option": delivery_option, "attempt": attempt + 1},
        )

        try:
            time.sleep(0.05)  # Simulate network round-trip
            rate = _live_rates_api(delivery_option, attempt)

            attempt_span.update(
                output={"price_gbp": rate, "source": "live"},
                level="DEFAULT",
            )
            attempt_span.end()

            print(f"  Attempt {attempt + 1}: OK — £{rate:.2f}")
            return {"price_gbp": rate, "source": "live", "attempts": attempt + 1}

        except ConnectionError as exc:
            last_error = exc
            attempt_span.update(
                output={"error": str(exc)},
                level="WARNING",
                status_message=str(exc),
            )
            attempt_span.end()

            print(f"  Attempt {attempt + 1}: FAILED — {exc}")
            if attempt < max_retries - 1:
                backoff = 0.1 * (2**attempt)
                time.sleep(backoff)

    # All retries exhausted — propagate as a hard error.
    raise last_error  # type: ignore[misc]


def get_rate_with_fallback(delivery_option: str, customer_id: str) -> dict[str, Any]:
    """Return the delivery rate for delivery_option, falling back to cache on API failure.

    Trace tree:
        [agent] get-rate-with-fallback
          └── [tool] rates-api-attempt-1  (WARNING — failed)
          └── [tool] rates-api-attempt-2  (WARNING — failed)
          └── [tool] rates-api-attempt-3  (DEFAULT — succeeded or ERROR)
          └── [tool] read-cached-rates    (only if all live attempts fail)
    """
    agent_span = langfuse.start_observation(
        name="get-rate-with-fallback",
        as_type="agent",
        input={"delivery_option": delivery_option, "customer_id": customer_id},
    )

    try:
        result = fetch_rate_with_retry(agent_span, delivery_option, max_retries=3)
        agent_span.update(
            output=result,
            level="DEFAULT",
        )
        return result

    except ConnectionError as exc:
        # ------------------------------------------------------------------
        # Fallback: serve cached rate with a WARNING so the dashboard shows
        # this response was degraded.
        # ------------------------------------------------------------------
        print("  All retries exhausted. Falling back to cached rate.")

        fallback_span = agent_span.start_observation(
            name="read-cached-rates",
            as_type="tool",
            input={"delivery_option": delivery_option},
        )
        cached_rate = CACHED_RATES.get(delivery_option)
        fallback_result: dict[str, Any]

        if cached_rate is not None:
            fallback_result = {"price_gbp": cached_rate, "source": "cache", "attempts": 3}
            fallback_span.update(output=fallback_result, level="DEFAULT")
        else:
            fallback_result = {"error": "rate unavailable", "source": "none", "attempts": 3}
            fallback_span.update(output=fallback_result, level="ERROR")

        fallback_span.end()

        # Mark the root span as WARNING (degraded, not fully failed).
        agent_span.update(
            output=fallback_result,
            level="WARNING",
            status_message=f"Live API failed; using cached data. Error: {exc}",
        )
        return fallback_result

    finally:
        agent_span.end()


def main() -> None:
    print("--- Example 1: Rates API recovers on attempt 3 ---\n")
    result = get_rate_with_fallback("Next-Day Delivery", "cust-00888")
    print(f"  Result: {result}\n")

    print("--- Example 2: Same call, cache path visible in Langfuse ---\n")
    result2 = get_rate_with_fallback("Pre-order 30", "cust-00999")
    print(f"  Result: {result2}\n")

    langfuse.flush()
    print("Traces sent. In Langfuse, look for:")
    print("  • WARNING spans (orange) — retries that failed")
    print("  • DEFAULT spans (green) — successful attempt or fallback")
    print("  • Root span level reflects the worst outcome in the chain")


if __name__ == "__main__":
    main()
