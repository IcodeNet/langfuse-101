"""03-context-propagation — Link multiple traces with shared context.

WHY this matters
----------------
Lessons 01 and 02 prove that individual traces work. Real support apps need
more than isolated traces: they need user IDs, session IDs, tags, and trace IDs
so later feedback and debugging can point to the exact execution.

Key concepts
------------
- `tags` make lesson traffic easy to filter.
- `user_id` links traces to the same customer or account.
- `session_id` groups multiple traces into one conversation or workflow.
- `trace_id` identifies one exact execution and is what a UI stores before
  attaching feedback to the response.

Run
---
    uv run python main.py
"""

import os
import time
import uuid

from dotenv import load_dotenv
from langfuse import Langfuse, propagate_attributes

load_dotenv()

langfuse = Langfuse(
    public_key=os.environ["LANGFUSE_PUBLIC_KEY"],
    secret_key=os.environ["LANGFUSE_SECRET_KEY"],
    host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
)

USER_ID = "cust-demo-03"
QUESTIONS = [
    "What is the returns window for unused items?",
    "Which Northwind delivery options can I compare?",
]


def answer_without_llm(question: str) -> str:
    """Return a deterministic demo answer so this lesson needs no model key."""
    if "returns" in question:
        return "Unused items can generally be returned within 30 days of delivery, or 60 days for Trail Club members."
    return "Northwind can help compare standard delivery, next-day delivery, click and collect, pre-order, and made-to-order options."


def record_turn(session_id: str, turn_number: int, question: str) -> str:
    with propagate_attributes(
        session_id=session_id,
        user_id=USER_ID,
        tags=["03-context-propagation"],
    ):
        span = langfuse.start_observation(
            name=f"03-context-turn-{turn_number}",
            as_type="span",
            input={"turn": turn_number, "question": question},
        )

        time.sleep(0.1)
        answer = answer_without_llm(question)
        span.update(output={"answer": answer})
        span.end()

    return span.trace_id


def main() -> None:
    session_id = f"session-{uuid.uuid4().hex[:8]}"

    print(f"user_id: {USER_ID}")
    print(f"session_id: {session_id}\n")

    for turn_number, question in enumerate(QUESTIONS, start=1):
        trace_id = record_turn(session_id, turn_number, question)
        print(f"turn {turn_number} trace_id: {trace_id}")

    langfuse.flush()
    print(
        "\nOpen http://localhost:3000 and filter traces by tag 03-context-propagation."
    )


if __name__ == "__main__":
    main()
