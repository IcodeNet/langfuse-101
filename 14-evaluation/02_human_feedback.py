"""02_human_feedback.py — Collecting and attaching human feedback to traces.

Scenario
--------
After the Northwind Outfitters support agent answers a question, the customer
is shown the response and asked: "Was this helpful? (thumbs up / down)"

The feedback is captured as a Langfuse score on the trace so the support
team can:
  - Identify poorly-rated answers for review
  - Compare the correlation between LLM judge scores and human scores
  - Track customer satisfaction trends over time

Concept: human feedback scores
---------------------------------
Human feedback is attached to traces using `langfuse.create_score()`.
Unlike automatic LLM-as-judge scores (which happen at generation time),
human feedback arrives *after* the trace is already closed — potentially
minutes or hours later.

`create_score()` accepts a `trace_id` parameter so you can attach
scores to any existing trace by its ID, even after the fact.

Concept: capturing the trace_id — two patterns
------------------------------------------------
The trace_id is the anchor: every score is linked to a trace by this ID.
There are two ways to get it depending on which SDK style you use.

  Pattern A — manual SDK (used in this file):

      agent_span = langfuse.start_observation(
          name="support-query", as_type="agent", input={...}
      )
      # trace_id is set the moment the span is created; safe to read
      # at any point, including after agent_span.end().
      trace_id = agent_span.trace_id
      agent_span.end()

  Pattern B — @observe decorator:

      from langfuse.decorators import observe, langfuse_context

      @observe(as_type="agent")
      def handle_query(question: str, customer_id: str):
          answer = call_openai(question)
          # langfuse_context is a thread-local populated by the decorator.
          # It MUST be read *inside* the decorated function while it runs.
          trace_id = langfuse_context.get_current_trace_id()
          return trace_id, answer

Concept: score data types
--------------------------
Langfuse supports four score types:
  - NUMERIC   — float (e.g. 0.0-1.0 or 1-5 stars)
  - BOOLEAN   — 1.0 (true) or 0.0 (false), e.g. thumbs up/down
  - CATEGORICAL — a string label (e.g. "helpful" / "unhelpful")
  - CORRECTION  — a human-edited version of the output

Run
---
    uv sync
    cp .env.example .env  # needs LANGFUSE_* and AZURE_OPENAI_* keys
    uv run python 02_human_feedback.py
"""

import os
import time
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


def handle_query(question: str, customer_id: str) -> tuple[str, str]:
    """Handle a support query and return (trace_id, answer).

    We return the trace_id so the caller can attach human feedback
    after the customer has seen the response.
    """
    agent_span = langfuse.start_observation(
        name="support-query-awaiting-feedback",
        as_type="agent",
        input={"customer_id": customer_id, "question": question},
    )

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    gen = agent_span.start_observation(
        name="answer-generation",
        as_type="generation",
        model=MODEL,
        input=messages,
    )
    resp = openai_client.chat.completions.create(
        model=MODEL, messages=messages, max_tokens=200
    )
    answer = resp.choices[0].message.content or ""
    gen.update(
        output=answer,
        usage_details={
            "prompt_tokens": resp.usage.prompt_tokens,
            "completion_tokens": resp.usage.completion_tokens,
            "total_tokens": resp.usage.total_tokens,
        },
    )
    gen.end()

    agent_span.update(output={"answer": answer})
    # Capture trace_id from the span object *before* calling end().
    # agent_span.trace_id is set when start_observation() returns and never
    # changes.  It remains readable after end() too, but reading it here
    # makes the intent explicit: we need this ID to attach feedback later.
    trace_id = agent_span.trace_id
    agent_span.end()
    return trace_id, answer


def record_human_feedback(
    trace_id: str,
    thumbs_up: bool,
    star_rating: int,
    comment: str = "",
) -> None:
    """Attach human feedback to an existing trace by its ID.

    Concept: post-hoc scoring
    --------------------------
    The trace is already closed when this function runs — the customer
    saw the answer, thought about it, then submitted a rating.  We pass
    the trace_id explicitly so Langfuse can find the right trace and
    append the score.
    """
    # ------------------------------------------------------------------
    # Score 1: BOOLEAN thumbs-up / thumbs-down.
    # ------------------------------------------------------------------
    langfuse.create_score(
        trace_id=trace_id,
        name="customer_thumbs_up",
        value=1.0 if thumbs_up else 0.0,
        data_type="BOOLEAN",
        comment=comment or ("Helpful" if thumbs_up else "Not helpful"),
    )

    # ------------------------------------------------------------------
    # Score 2: NUMERIC 1-5 star rating.
    # ------------------------------------------------------------------
    langfuse.create_score(
        trace_id=trace_id,
        name="customer_star_rating",
        value=float(star_rating),
        data_type="NUMERIC",
        comment=f"{star_rating}/5 stars",
    )

    print(f"  Feedback recorded — thumbs_up={thumbs_up}  stars={star_rating}")


def main() -> None:
    with propagate_attributes(tags=["14-evaluation"]):
        # -----------------------------------------------------------------------
        # Simulate the full cycle: handle query → show answer → receive feedback.
        # -----------------------------------------------------------------------
        queries = [
            ("How do I track my Standard Delivery order?", "cust-06666", True, 5),
            ("Can I order a made-to-order item for £500?", "cust-06667", True, 4),
            ("What happens if my parcel goes missing?", "cust-06668", False, 2),
        ]

        for question, customer_id, thumbs_up, stars in queries:
            print(f"\nQ: {question}")
            trace_id, answer = handle_query(question, customer_id)
            print(f"A: {answer[:100]}...")

            # Simulate customer thinking for a moment before rating.
            time.sleep(0.1)

            # Attach the customer's feedback to the now-closed trace.
            record_human_feedback(trace_id, thumbs_up, stars)

        langfuse.flush()
        print("\nAll traces and scores sent.")
        print("In Langfuse → Traces, filter by 'customer_thumbs_up = 0' to find")
        print("traces the customer rated negatively — your review queue.")


if __name__ == "__main__":
    main()
