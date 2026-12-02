"""Ticket processing pipeline with agent-style orchestration.

Concepts taught:
  1. Agent root — as_type="agent" creates the beautiful hierarchical UI
  2. Nested steps — child spans created by calling start_observation() on parent
  3. Multiple generations — each LLM call is a generation child
  4. Metadata + scores — context on root, evaluation signals post-execution

Docs: https://langfuse.com/docs/sdk/python/low-level-sdk
"""

import os
from openai.types.chat import ChatCompletionMessageParam

from config import langfuse, openai_client, MODEL, usage_dict
from ticket import TICKET
from prompts import (
    CLASSIFY_PROMPT_NAME,
    SUMMARIZE_PROMPT_NAME,
    CLASSIFY_SYSTEM,
    SUMMARIZE_SYSTEM,
    get_prompt,
)
from quality import quality_check


def _classify(agent) -> str:
    """Classify the ticket — nested span under the agent root."""
    span = agent.start_observation(
        name="classify-ticket", as_type="span", input=TICKET["body"]
    )

    prompt = get_prompt(CLASSIFY_PROMPT_NAME)
    messages: list[ChatCompletionMessageParam] = [
        {"role": "system", "content": CLASSIFY_SYSTEM},
        {"role": "user", "content": TICKET["body"]},
    ]

    gen = span.start_observation(
        name="ticket-classification",
        as_type="generation",
        model=MODEL,
        prompt=prompt,
        input=messages,
    )
    response = openai_client.chat.completions.create(model=MODEL, messages=messages)
    category = (response.choices[0].message.content or "other").strip().lower()
    gen.update(
        output=category,
        usage_details=usage_dict(response),
        metadata={"finish_reason": response.choices[0].finish_reason},
    )
    gen.end()

    span.update(output=category)
    span.end()
    return category


def _summarize(agent) -> str:
    """Summarize the ticket — nested span under the agent root."""
    span = agent.start_observation(
        name="summarize-ticket", as_type="span", input=TICKET["body"]
    )

    prompt = get_prompt(SUMMARIZE_PROMPT_NAME)
    messages: list[ChatCompletionMessageParam] = [
        {"role": "system", "content": SUMMARIZE_SYSTEM},
        {"role": "user", "content": TICKET["body"]},
    ]

    gen = span.start_observation(
        name="ticket-summary",
        as_type="generation",
        model=MODEL,
        prompt=prompt,
        input=messages,
    )
    response = openai_client.chat.completions.create(model=MODEL, messages=messages)
    summary = (response.choices[0].message.content or "").strip()
    gen.update(
        output=summary,
        usage_details=usage_dict(response),
        metadata={"finish_reason": response.choices[0].finish_reason},
    )
    gen.end()

    span.update(output=summary)
    span.end()
    return summary


def _check_quality(agent, summary: str) -> tuple[bool, str]:
    """Deterministic quality check — nested span under the agent root."""
    span = agent.start_observation(
        name="rule-based-quality-check", as_type="span", input=summary
    )
    passed, reason = quality_check(summary)
    span.update(output={"passed": passed, "reason": reason})
    span.end()
    return passed, reason


def run_pipeline() -> dict:
    """Orchestrate ticket processing as an agent.

    Concept: as_type="agent" creates the hierarchical UI like 11-hierarchical-guardrails.
    All child operations become nested spans in the beautiful trace tree.
    Docs: https://langfuse.com/docs/sdk/python/low-level-sdk
    """
    # Root observation: type="agent" for beautiful hierarchical UI
    agent = langfuse.start_observation(
        name="ticket-processing",
        as_type="agent",
        input=TICKET,
        metadata={
            "environment": os.getenv("APP_ENV", "local"),
            "workflow": "ticket-processing",
            "priority": TICKET["priority"],
        },
        tags=["99-ticket-01"],
    )

    try:
        category = _classify(agent)
        print(f"[classify]  category = {category!r}")

        summary = _summarize(agent)
        print(f"[summarize] summary  = {summary!r}")

        passed, reason = _check_quality(agent, summary)
        print(f"[quality]   passed={passed}  reason={reason!r}")

        # Score the root agent
        agent.score(
            name="summary_quality",
            value=1.0 if passed else 0.0,
            data_type="BOOLEAN",
            comment=reason,
        )

        agent.update(
            output={"category": category, "summary": summary, "quality_passed": passed}
        )
    finally:
        agent.end()

    return {
        "category": category,
        "summary": summary,
        "quality_passed": passed,
        "quality_reason": reason,
    }
