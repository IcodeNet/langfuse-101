"""Cost gates — budget enforcement per run.

Concepts taught:
  1. Extract cost from usage_details
  2. Enforce budget — fail if cost exceeds threshold
  3. Cost-aware evaluation — score based on efficiency

Docs: https://langfuse.com/docs/model-usage-and-cost
"""

import os
from openai.types.chat import ChatCompletionMessageParam
from langfuse import Langfuse
from langfuse import Evaluation

from config import openai_client, MODEL, usage_dict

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

# Pricing for Azure OpenAI (example)
PRICING = {
    "input": 0.00015,  # $0.15 per 1M tokens
    "output": 0.0006,  # $0.60 per 1M tokens
}


def estimate_cost(usage: dict) -> float:
    """Estimate cost from token usage.
    Docs: https://langfuse.com/docs/model-usage-and-cost
    """
    input_tokens = usage.get("prompt_tokens", 0)
    output_tokens = usage.get("completion_tokens", 0)
    return input_tokens * PRICING["input"] + output_tokens * PRICING["output"]


def run_agent_with_budget(langfuse: Langfuse, budget_cents: float) -> dict:
    """Run agent and enforce budget."""
    agent = langfuse.start_observation(
        name="ticket-with-budget",
        as_type="agent",
        input=TICKET,
        metadata={"lesson": "07-cost-gates", "budget_cents": budget_cents},
        tags=["99-ticket-07"],
    )

    try:
        total_cost_cents = 0.0

        # Classification
        messages: list[ChatCompletionMessageParam] = [
            {"role": "system", "content": CLASSIFY_SYSTEM},
            {"role": "user", "content": TICKET["body"]},
        ]
        response = openai_client.chat.completions.create(model=MODEL, messages=messages)
        category = (response.choices[0].message.content or "").strip().lower()

        usage = usage_dict(response)
        cost_cents = estimate_cost(usage) * 100  # Convert to cents
        total_cost_cents += cost_cents

        print(f"[cost]      Classification: ${cost_cents:.4f}")

        # Summarization
        messages: list[ChatCompletionMessageParam] = [
            {"role": "system", "content": SUMMARIZE_SYSTEM},
            {"role": "user", "content": TICKET["body"]},
        ]
        response = openai_client.chat.completions.create(model=MODEL, messages=messages)
        summary = (response.choices[0].message.content or "").strip()

        usage = usage_dict(response)
        cost_cents = estimate_cost(usage) * 100
        total_cost_cents += cost_cents

        print(f"[cost]      Summarization: ${cost_cents:.4f}")
        print(
            f"[cost]      Total: ${total_cost_cents:.4f} (budget: ${budget_cents:.4f})"
        )

        # Evaluate budget
        passed = total_cost_cents <= budget_cents

        # Score the cost efficiency
        agent.score(
            name="cost_efficiency",
            value=1.0 if passed else 0.0,
            data_type="BOOLEAN",
            comment=f"Total cost: ${total_cost_cents:.4f}",
        )

        agent.update(
            output={
                "category": category,
                "summary": summary,
                "total_cost_cents": total_cost_cents,
            }
        )

        return {
            "category": category,
            "summary": summary,
            "total_cost_cents": total_cost_cents,
        }
    finally:
        agent.end()
