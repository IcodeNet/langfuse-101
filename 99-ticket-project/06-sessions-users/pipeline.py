"""Sessions, users, tags with propagate_attributes.

Concepts taught:
  1. Session tracking — group related traces
  2. User tracking — attribute all traces to a user
  3. Tags — label traces for filtering
  4. Propagate context — tags propagate to child spans automatically

Docs: https://langfuse.com/docs/tracing-features/{sessions,users,tags}
"""

import os
from openai.types.chat import ChatCompletionMessageParam
from langfuse import Langfuse, propagate_attributes

from config import openai_client, MODEL

TICKET = {
    "id": "TKT-20240714-001",
    "priority": "high",
    "body": (
        "My 90-day pre-order was placed on 11 April but the jacket "
        "has not been dispatched and my Northwind account still shows it as awaiting stock. "
        "Today is 14 July — well past the 90-day pre-order lead time. Please investigate and confirm the dispatch date."
    ),
}
CLASSIFY_SYSTEM = "Classify into: account, billing, technical, other."
SUMMARIZE_SYSTEM = "Summarize in 1 sentence, 5-40 words."


def run_agent(
    langfuse: Langfuse, session_id: str, user_id: str, tags: list[str]
) -> dict:
    """Process ticket with session, user, and tag context.

    Concept: propagate_attributes() makes context values sticky across all child
    observations without passing them explicitly to every start_observation() call.
    Docs: https://langfuse.com/docs/tracing-features/sessions
    """
    with propagate_attributes(session_id=session_id, user_id=user_id, tags=tags):
        agent = langfuse.start_observation(
            name="ticket-with-context",
            as_type="agent",
            input=TICKET,
            metadata={"lesson": "06-sessions-users-tags"},
        )

        try:
            # Both child spans inherit session_id, user_id, tags via propagate_attributes
            messages: list[ChatCompletionMessageParam] = [
                {"role": "system", "content": CLASSIFY_SYSTEM},
                {"role": "user", "content": TICKET["body"]},
            ]
            response = openai_client.chat.completions.create(
                model=MODEL, messages=messages
            )
            category = (response.choices[0].message.content or "").strip().lower()

            messages = [
                {"role": "system", "content": SUMMARIZE_SYSTEM},
                {"role": "user", "content": TICKET["body"]},
            ]
            response = openai_client.chat.completions.create(
                model=MODEL, messages=messages
            )
            summary = (response.choices[0].message.content or "").strip()

            agent.update(output={"category": category, "summary": summary})

            return {"category": category, "summary": summary}
        finally:
            agent.end()
