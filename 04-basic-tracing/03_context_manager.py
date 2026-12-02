"""03_context_manager.py — Context manager tracing for a support session.

Scenario
--------
A Northwind Outfitters customer contacts support with three questions in one
session:
  1. "What does standard delivery cost?"
  2. "Can I split my order across delivery addresses?"
  3. "How do I cancel a pre-order?"

All three questions belong to the same customer session. We use the
context-manager form of start_observation to trace each question as a
span nested inside a single session-level agent span.

Concept: start_as_current_observation (context manager)
---------------------------------------------------------
`langfuse.start_as_current_observation(...)` is a context manager that:
  - Opens a span on `__enter__`
  - Automatically closes it on `__exit__` (even if an exception is raised)
  - Sets it as the *current* span so nested calls can find their parent

This is the safest pattern when you need scoped tracing in a block of
code — you cannot forget to call `.end()`.

Concept: session and user tracking
------------------------------------
Attaching session_id and user_id to traces lets you filter in the
Langfuse UI by customer or by conversation.  Use propagate_attributes()
to thread these through nested spans without passing them everywhere.

v4 SDK key points
-----------------
- `start_as_current_observation()` accepts the same kwargs as
  `start_observation()` and returns a context manager.
- Inside the `with` block, `langfuse.get_current_trace_id()` returns
  the active trace ID.
- `set_current_trace_io()` updates the root trace's input/output from
  anywhere inside the active context.

Run
---
    uv sync
    cp .env.example .env
    uv run python 03_context_manager.py
"""

import os
import time

from dotenv import load_dotenv
from langfuse import Langfuse, propagate_attributes

load_dotenv()

langfuse = Langfuse(
    public_key=os.environ["LANGFUSE_PUBLIC_KEY"],
    secret_key=os.environ["LANGFUSE_SECRET_KEY"],
    host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
)

# ---------------------------------------------------------------------------
# Northwind Outfitters support knowledge base (simulated).
# ---------------------------------------------------------------------------
KNOWLEDGE_BASE: dict[str, str] = {
    "standard_delivery_rates": (
        "Northwind Standard Delivery costs £3.95 and is free on orders over £50.  "
        "Prices can change, so check the latest figure at checkout."
    ),
    "split_order": (
        "Yes — at checkout you can send each item to a different address.  "
        "Items may ship from different warehouses, so they can arrive in "
        "separate parcels."
    ),
    "preorder_cancellation": (
        "To cancel a pre-order, open the order in your dashboard and choose "
        "Cancel.  Pre-orders can be cancelled free of charge at any time "
        "before dispatch."
    ),
}


def answer_question(question: str, topic: str) -> str:
    """Look up a knowledge-base answer for a customer question."""
    time.sleep(0.08)  # Simulate retrieval latency
    return KNOWLEDGE_BASE.get(
        topic,
        "I don't have a ready answer for that. I'll escalate to a specialist.",
    )


def handle_session(customer_id: str, session_id: str) -> None:
    """Handle a full multi-question customer support session.

    Concept: session-level agent span
    -----------------------------------
    The outer `with` block creates one agent span for the whole session.
    Each question is handled inside its own child span.  The Langfuse UI
    will show:

        [agent] support-session
          └── [span]  question-1 · standard delivery cost
          └── [span]  question-2 · split orders
          └── [span]  question-3 · pre-order cancellation

    All three questions are linked by session_id so you can reconstruct
    the complete customer journey in the Sessions view.
    """

    questions = [
        ("What does standard delivery cost?", "standard_delivery_rates"),
        ("Can I split my order across delivery addresses?", "split_order"),
        ("How do I cancel a pre-order?", "preorder_cancellation"),
    ]

    # ------------------------------------------------------------------
    # Outer context manager: one agent span for the whole session.
    # ------------------------------------------------------------------
    with langfuse.start_as_current_observation(
        name="support-session",
        as_type="agent",
        input={"customer_id": customer_id, "num_questions": len(questions)},
        metadata={"channel": "chat"},
    ) as session_span:
        # Thread customer identity through all nested spans.
        with propagate_attributes(
            session_id=session_id,
            user_id=customer_id,
            tags=["04-basic-tracing"],
        ):
            answers: list[str] = []

            for i, (question, topic) in enumerate(questions, start=1):
                # ----------------------------------------------------------
                # Inner context manager: one span per question.
                # Nesting `with` blocks inside an active observation
                # automatically creates parent-child relationships.
                # ----------------------------------------------------------
                with langfuse.start_as_current_observation(
                    name=f"question-{i}",
                    as_type="span",
                    input={"question": question, "topic": topic},
                ) as q_span:
                    answer = answer_question(question, topic)
                    q_span.update(output={"answer": answer})
                    answers.append(answer)

                print(f"Q{i}: {question}")
                print(f"A{i}: {answer}\n")

            # Update the root span with a summary of the session.
            session_span.update(
                output={
                    "questions_answered": len(answers),
                    "session_complete": True,
                }
            )


def main() -> None:
    print("--- Northwind Outfitters: customer support session ---\n")

    handle_session(
        customer_id="cust-00234",
        session_id="session-2026-july-001",
    )

    langfuse.flush()
    print("Session trace sent. Check Sessions in your Langfuse dashboard.")
    print("Filter by session_id to see all questions in this conversation.")


if __name__ == "__main__":
    main()
