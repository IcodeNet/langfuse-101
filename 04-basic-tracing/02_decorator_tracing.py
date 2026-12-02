"""02_decorator_tracing.py — Automatic tracing with the @observe decorator.

Scenario
--------
The Northwind Outfitters support agent handles a customer query through a
multi-step pipeline:
  1. Classify the query intent (delivery? returns? eligibility?)
  2. Retrieve the relevant product knowledge
  3. Generate a response

We use @observe() to instrument each function so that Langfuse
automatically records inputs, outputs, timing, and the parent-child
relationship between calls.

Concept: @observe decorator
-----------------------------
Decorating a function with @observe() makes Langfuse:
  - Create a span automatically when the function is called
  - Capture the function arguments as span input
  - Capture the return value as span output
  - Measure execution time
  - Nest the span under its caller if the caller is also observed

This keeps all tracing code out of your business logic — the functions
themselves look like ordinary Python.

Concept: as_type parameter
---------------------------
@observe(as_type="agent") marks the root span as an autonomous workflow.
@observe() (no as_type) defaults to "span" — a generic timed step.
Use "generation" for LLM calls (see module 09).

v4 SDK key points
-----------------
- Import observe directly from langfuse: `from langfuse import observe`
- Use get_client() to access the shared Langfuse instance inside
  decorated functions (e.g. to call flush() or score the current trace).
- propagate_attributes() threads session/user context into nested calls.

Run
---
    uv sync
    cp .env.example .env
    uv run python 02_decorator_tracing.py
"""

from dotenv import load_dotenv

load_dotenv()

from langfuse import get_client, observe, propagate_attributes

# ---------------------------------------------------------------------------
# Northwind Outfitters product data (in production this would be a knowledge base).
# ---------------------------------------------------------------------------
PRODUCT_KNOWLEDGE: dict[str, str] = {
    "standard_delivery": (
        "Standard Delivery takes 3–5 working days on in-stock items. "
        "It is free on orders over £50."
    ),
    "pre_order": (
        "Pre-orders reserve new-season gear before stock arrives (30, 90 or "
        "180-day lead times). You can cancel free of charge at any time "
        "before dispatch."
    ),
    "made_to_order": (
        "Made-to-Order items are built for you and take 2 to 8 weeks. "
        "The price is fixed when you order. "
        "The order cannot be cancelled once production starts."
    ),
    "loyalty": (
        "Trail Club is Northwind's free loyalty membership. Members earn "
        "points on every order, get member prices, and have a 60-day "
        "returns window instead of 30 days."
    ),
    "returns": (
        "The Returns Promise covers unused items for 30 days from delivery. "
        "Refunds go back to the original payment method within 5 working days."
    ),
}


# ---------------------------------------------------------------------------
# Step 1: Classify the customer's query intent.
#
# @observe() creates a child span automatically.  The function arguments
# (query) become the span's input; the return value becomes its output.
# ---------------------------------------------------------------------------
@observe()
def classify_intent(query: str) -> str:
    """Identify which product area the customer is asking about."""
    query_lower = query.lower()

    if any(kw in query_lower for kw in ("return", "refund", "send back", "guarantee")):
        return "returns"
    if any(kw in query_lower for kw in ("loyalty", "trail club", "points")):
        return "loyalty"
    if any(kw in query_lower for kw in ("custom", "made-to-order", "made to order")):
        return "made_to_order"
    if any(kw in query_lower for kw in ("pre-order", "preorder", "in stock")):
        return "pre_order"
    # Default to standard delivery for general price / delivery questions.
    return "standard_delivery"


# ---------------------------------------------------------------------------
# Step 2: Retrieve the product knowledge for a given intent.
# ---------------------------------------------------------------------------
@observe()
def retrieve_knowledge(intent: str) -> str:
    """Look up the knowledge snippet for the classified intent."""
    return PRODUCT_KNOWLEDGE.get(
        intent,
        "I don't have specific information on that topic. Please contact Northwind support at support@northwind.example.",
    )


# ---------------------------------------------------------------------------
# Step 3: Format the final customer-facing response.
# ---------------------------------------------------------------------------
@observe()
def format_response(query: str, knowledge: str) -> str:
    """Compose the agent's answer from the retrieved knowledge."""
    return f"Thank you for your question. {knowledge} Is there anything else I can help you with today?"


# ---------------------------------------------------------------------------
# Root agent function.
#
# @observe(as_type="agent") makes this the top of the trace tree.
# All nested @observe() calls automatically become children of this span.
#
# Concept: propagate_attributes
# --------------------------------
# propagate_attributes() injects session_id and user_id into the current
# OpenTelemetry context so that all child spans in this call stack share
# the same trace-level metadata without you passing them explicitly.
# ---------------------------------------------------------------------------
@observe(as_type="agent")
def support_agent(query: str, customer_id: str, session_id: str) -> str:
    """End-to-end support query handler — the root of the trace."""

    with propagate_attributes(
        session_id=session_id,
        user_id=customer_id,
        tags=["04-basic-tracing"],
    ):
        intent = classify_intent(query)
        knowledge = retrieve_knowledge(intent)
        answer = format_response(query, knowledge)

    print(f"Customer : {query}")
    print(f"Intent   : {intent}")
    print(f"Answer   : {answer}")
    return answer


def main() -> None:
    # -----------------------------------------------------------------------
    # Example 1: returns query — should route to the "returns" knowledge snippet.
    # -----------------------------------------------------------------------
    print("--- Example 1: returns question ---")
    support_agent(
        query="Can I return a tent I have not used?",
        customer_id="cust-00456",
        session_id="session-2026-001",
    )

    # -----------------------------------------------------------------------
    # Example 2: Trail Club query — should route to "loyalty".
    # -----------------------------------------------------------------------
    print("\n--- Example 2: Trail Club question ---")
    support_agent(
        query="How do Trail Club points work?",
        customer_id="cust-00789",
        session_id="session-2026-002",
    )

    # -----------------------------------------------------------------------
    # Example 3: Intent classification fallback — general price question.
    # -----------------------------------------------------------------------
    print("\n--- Example 3: General price question ---")
    support_agent(
        query="What price can I get right now?",
        customer_id="cust-00101",
        session_id="session-2026-003",
    )

    # get_client() returns the shared Langfuse singleton used by @observe.
    langfuse = get_client()
    langfuse.flush()
    print("\nAll traces sent. Check your Langfuse dashboard.")
    print("Notice how each function appears as a nested child span.")


if __name__ == "__main__":
    main()
