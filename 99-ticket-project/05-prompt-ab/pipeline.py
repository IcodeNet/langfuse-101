"""Prompt A/B testing with agent orchestration.

Concepts taught:
  1. A/B testing — run same task with two prompt versions
  2. Experiment grouping — compare runs side-by-side in UI
  3. Version tracking — metadata on which variant was used

Docs: https://langfuse.com/docs/prompts/get-started
"""

import os
from openai.types.chat import ChatCompletionMessageParam
from langfuse import Langfuse
from langfuse import Evaluation

from config import openai_client, MODEL, usage_dict
from ticket import TICKET
from prompts import (
    CLASSIFY_SYSTEM_A,
    CLASSIFY_SYSTEM_B,
    SUMMARIZE_SYSTEM_A,
    SUMMARIZE_SYSTEM_B,
)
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


def run_agent_with_variant(langfuse: Langfuse, variant: str) -> dict:
    """Process ticket with specified prompt variant (A or B)."""
    if variant == "A":
        classify_sys = CLASSIFY_SYSTEM_A
        summarize_sys = SUMMARIZE_SYSTEM_A
    else:
        classify_sys = CLASSIFY_SYSTEM_B
        summarize_sys = SUMMARIZE_SYSTEM_B

    agent = langfuse.start_observation(
        name=f"ticket-prompt-{variant}",
        as_type="agent",
        input=TICKET,
        metadata={
            "environment": os.getenv("APP_ENV", "local"),
            "lesson": "05-prompt-ab",
            "prompt_variant": variant,
        },
        tags=["99-ticket-05"],
    )

    try:
        category, _ = _call_llm(classify_sys, TICKET["body"])
        summary, _ = _call_llm(summarize_sys, TICKET["body"])

        passed, reason = quality_check(summary)

        agent.update(
            output={"category": category, "summary": summary, "quality_passed": passed}
        )

        return {
            "category": category,
            "summary": summary,
            "quality_passed": passed,
            "quality_reason": reason,
        }
    finally:
        agent.end()
