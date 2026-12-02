"""01_simple_trace.py — The anatomy of a single Langfuse trace.

Scenario
--------
A customer contacts the Northwind Outfitters support agent and asks:
"What is the Returns Promise and how does it apply to my order?"

We trace the full handling of that query so we can see exactly what
the agent did, how long each step took, and what it returned.

Concept: manual observation management
---------------------------------------
`langfuse.start_observation()` opens a span you control explicitly.
You call `.update()` to attach data and `.end()` to close it.

This is the most transparent pattern — every step is visible in the
Langfuse UI as a named node in the trace tree.

v4 SDK key points
-----------------
- `Langfuse(...)` takes explicit credentials or reads from env vars.
- `start_observation(as_type="span")` starts a timed span.
- `start_observation(as_type="agent")` marks the root workflow span.
- `.update(output=...)` attaches data; `.end()` closes the span.
- `.end()` does NOT accept output — always call `.update()` first.
- `langfuse.flush()` ensures all queued events are sent before exit.

Run
---
    uv sync
    cp .env.example .env  # fill in your Langfuse keys
    uv run python 01_simple_trace.py
"""

import os
import time

from dotenv import load_dotenv
from langfuse import Langfuse

load_dotenv()

# ---------------------------------------------------------------------------
# Initialise the Langfuse client.
#
# Credentials are read from environment variables:
#   LANGFUSE_PUBLIC_KEY  — your project's public key
#   LANGFUSE_SECRET_KEY  — your project's secret key
#   LANGFUSE_HOST        — defaults to http://localhost:3000
#
# Passing them explicitly here makes it clear where they come from.
# ---------------------------------------------------------------------------
langfuse = Langfuse(
    public_key=os.environ["LANGFUSE_PUBLIC_KEY"],
    secret_key=os.environ["LANGFUSE_SECRET_KEY"],
    host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
)

# ---------------------------------------------------------------------------
# Northwind Outfitters product knowledge used by the support agent.
#
# In a real deployment this would come from a knowledge base or RAG system.
# Here it is hardcoded so the example runs without network access.
# ---------------------------------------------------------------------------
RETURNS_KNOWLEDGE = (
    "The Northwind Returns Promise covers unused items for 30 days "
    "from delivery, or 60 days for Trail Club members. "
    "Refunds go back to the original payment method within 5 working days, "
    "or straight away as store credit if you prefer."
)


def handle_support_query(customer_id: str, query: str) -> str:
    """Handle one customer support query and return the agent's answer.

    The entire handling — retrieve, reason, respond — is wrapped in a single
    top-level agent span so you can see everything in one Langfuse trace.

    Concept: as_type="agent"
    -------------------------
    Use "agent" for the root span when the trace represents an autonomous
    multi-step workflow.  Child spans (retrieve, respond) sit inside it.
    In the Langfuse UI the trace tree will look like:

        [agent] handle-support-query
          └── [span]  retrieve-returns-knowledge
          └── [span]  format-response
    """

    # Open the root agent span.  input= records what the agent received.
    agent_span = langfuse.start_observation(
        name="handle-support-query",
        as_type="agent",
        input={"customer_id": customer_id, "query": query},
        metadata={"channel": "chat", "product_area": "returns"},
    )

    try:
        # ------------------------------------------------------------------
        # Step 1: Retrieve relevant knowledge.
        #
        # Concept: nested span
        # A child span is created by calling .start_observation() on the
        # *parent* span, not on langfuse directly.  This automatically
        # makes it a child in the trace tree.
        # ------------------------------------------------------------------
        retrieve_span = agent_span.start_observation(
            name="retrieve-returns-knowledge",
            as_type="span",
            input={"query": query},
        )
        time.sleep(0.1)  # Simulate knowledge-base lookup latency
        knowledge = RETURNS_KNOWLEDGE
        retrieve_span.update(output={"knowledge_snippet": knowledge})
        retrieve_span.end()

        # ------------------------------------------------------------------
        # Step 2: Format the final response for the customer.
        # ------------------------------------------------------------------
        respond_span = agent_span.start_observation(
            name="format-response",
            as_type="span",
            input={"knowledge": knowledge, "query": query},
        )
        time.sleep(0.05)
        answer = (
            f"Great question! {knowledge} "
            "If you'd like to see exactly how many days are left on each "
            "of your orders, log in to your Northwind dashboard."
        )
        respond_span.update(output={"answer": answer})
        respond_span.end()

        # Attach the final answer to the root span before closing it.
        agent_span.update(output={"answer": answer, "resolved": True})

        print(f"Query : {query}")
        print(f"Answer: {answer}")
        return answer

    finally:
        # Always close the root span — use finally so it closes even on error.
        agent_span.end()


def main() -> None:
    handle_support_query(
        customer_id="cust-00123",
        query="What is the Returns Promise and how does it apply to my order?",
    )

    # -----------------------------------------------------------------
    # IMPORTANT: call flush() before your script exits.
    #
    # Langfuse batches events and sends them asynchronously.  flush()
    # blocks until all queued events have been delivered.  In a long-
    # running web server this happens automatically; in a script you
    # must call it explicitly or traces will be lost on exit.
    # -----------------------------------------------------------------
    langfuse.flush()
    print("\nTrace sent. View it at http://localhost:3000")


if __name__ == "__main__":
    main()
