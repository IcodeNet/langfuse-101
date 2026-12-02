"""Human feedback lesson — post-hoc scoring with idempotency.

Concepts taught:
  1. Score idempotency — use score_id to update rather than duplicate
  2. Post-hoc human feedback — score traces after generation
  3. Agent orchestration — hierarchical trace with nested operations

Docs: https://langfuse.com/docs/evaluation/evaluation-methods/scores-via-sdk#preventing-duplicate-scores
"""

import os
from openai.types.chat import ChatCompletionMessageParam
from langfuse import Langfuse

from config import openai_client, MODEL, usage_dict
from ticket import TICKET
from prompts import CLASSIFY_SYSTEM, SUMMARIZE_SYSTEM
from quality import quality_check


def _call_llm(system: str, user: str) -> tuple[str, dict]:
    """LLM call with usage tracking."""
    messages: list[ChatCompletionMessageParam] = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    response = openai_client.chat.completions.create(model=MODEL, messages=messages)
    text = (response.choices[0].message.content or "").strip()
    return text, usage_dict(response)


def run_agent(langfuse: Langfuse) -> dict:
    """Process ticket with agent orchestration."""
    agent = langfuse.start_observation(
        name="ticket-with-feedback",
        as_type="agent",
        input=TICKET,
        metadata={
            "environment": os.getenv("APP_ENV", "local"),
            "lesson": "04-human-feedback",
        },
        tags=["99-ticket-04"],
    )

    try:
        category, _ = _call_llm(CLASSIFY_SYSTEM, TICKET["body"])
        summary, _ = _call_llm(SUMMARIZE_SYSTEM, TICKET["body"])

        passed, reason = quality_check(summary)

        # Concept: Store trace_id for later human feedback scoring
        trace_id = agent.trace_id

        agent.update(
            output={"category": category, "summary": summary, "quality_passed": passed}
        )

        return {
            "trace_id": trace_id,
            "category": category,
            "summary": summary,
            "quality_passed": passed,
            "quality_reason": reason,
        }
    finally:
        agent.end()


def score_with_idempotency(
    langfuse: Langfuse, trace_id: str, feedback_text: str, rating: float
):
    """Post-hoc human feedback with score_id for idempotency.

    Concept: score_id prevents duplicate scoring if called multiple times.
    Update the score by re-calling with the same score_id.
    Docs: https://langfuse.com/docs/evaluation/evaluation-methods/scores-via-sdk#preventing-duplicate-scores
    """
    # Use a deterministic score_id based on trace and feedback type
    score_id = f"{trace_id}:human-clarity-feedback"

    langfuse.create_score(
        trace_id=trace_id,
        name="human_clarity_feedback",
        value=rating,
        data_type="NUMERIC",
        comment=feedback_text,
        score_id=score_id,  # Concept: score_id parameter enables idempotent updates
    )
    print(f"[score]     Attached score_id={score_id}, rating={rating}")
