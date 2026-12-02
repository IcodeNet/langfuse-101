"""02_anthropic_tracing.py — Tracing Anthropic Claude calls as generations.

Scenario
--------
Same Northwind Outfitters support question as module 01, but answered by
Anthropic's Claude model.  Side-by-side with 01_openai_tracing.py you
can compare how the two providers' APIs differ and how Langfuse handles
both uniformly.

Concept: provider-agnostic generation tracing
----------------------------------------------
Langfuse's generation span accepts a `model` string and `usage_details`
dict regardless of which provider you use.  The only difference is where
you extract the token counts from the provider's response object:

  OpenAI/Azure → response.usage.prompt_tokens / completion_tokens / total_tokens
  Anthropic    → response.usage.input_tokens / output_tokens

Because Langfuse knows Claude model pricing, it will calculate cost
estimates automatically when you provide the model name correctly.

Concept: multi-turn conversation tracing
-----------------------------------------
Each turn in a multi-turn conversation should be its own generation span
nested under a shared parent agent span.  This lets you see:
  - Cumulative token usage across the conversation
  - Which turn was slowest or most expensive
  - The full prompt context at each turn

Run
---
    uv sync
    cp .env.example .env  # needs LANGFUSE_* and ANTHROPIC_API_KEY
    uv run python 02_anthropic_tracing.py
"""

import os
from typing import Any

import anthropic
from dotenv import load_dotenv
from langfuse import Langfuse, propagate_attributes

load_dotenv()


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


langfuse = Langfuse(
    public_key=require_env("LANGFUSE_PUBLIC_KEY"),
    secret_key=require_env("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
)

anthropic_client = anthropic.Anthropic(api_key=require_env("ANTHROPIC_API_KEY"))

MODEL = "claude-3-5-sonnet-20241022"

SYSTEM_PROMPT = (
    "You are Flo, a Northwind Outfitters support assistant. "
    "Answer questions clearly and accurately. "
    "Do not give personalised safety advice. Keep responses concise."
)


def ask_claude(question: str, customer_id: str) -> str:
    """Single-turn support query answered by Claude.

    Trace tree:
        [agent] northwind-support-query-claude
          └── [generation] claude-message
    """

    messages: list[dict[str, Any]] = [{"role": "user", "content": question}]

    agent_span = langfuse.start_observation(
        name="northwind-support-query-claude",
        as_type="agent",
        input={"customer_id": customer_id, "question": question},
    )

    # ------------------------------------------------------------------
    # Anthropic uses a separate system parameter rather than a system
    # message in the messages array.  Record the full call in the span
    # so the prompt is visible in Langfuse.
    # ------------------------------------------------------------------
    generation = agent_span.start_observation(
        name="claude-message",
        as_type="generation",
        model=MODEL,
        input={"system": SYSTEM_PROMPT, "messages": messages},
        model_parameters={"max_tokens": 300, "temperature": 0.2},
    )

    try:
        response = anthropic_client.messages.create(
            model=MODEL,
            system=SYSTEM_PROMPT,
            messages=messages,
            max_tokens=300,
        )
    except Exception as exc:
        # Use only the exception type name — full str(exc) from SDK errors can
        # contain request headers or key prefixes that must not reach Langfuse.
        err_type = type(exc).__name__
        generation.update(level="ERROR", status_message=err_type)
        generation.end()
        agent_span.update(level="ERROR", status_message=err_type)
        agent_span.end()
        raise

    answer = response.content[0].text

    # ------------------------------------------------------------------
    # Anthropic's usage object uses input_tokens / output_tokens.
    # We map them to prompt_tokens / completion_tokens so the field
    # names are consistent with OpenAI and Langfuse understands them.
    # ------------------------------------------------------------------
    generation.update(
        output=answer,
        usage_details={
            "prompt_tokens": response.usage.input_tokens,
            "completion_tokens": response.usage.output_tokens,
            "total_tokens": response.usage.input_tokens + response.usage.output_tokens,
        },
        status_message=response.stop_reason,
    )
    generation.end()

    agent_span.update(output={"answer": answer})
    agent_span.end()

    print(f"Q: {question}")
    print(f"A: {answer}")
    print(
        f"   tokens in={response.usage.input_tokens} out={response.usage.output_tokens}"
    )
    return answer


def multi_turn_conversation(customer_id: str) -> None:
    """Three-turn product-advice conversation traced as nested generations.

    Concept: per-turn generation spans
    ------------------------------------
    Each turn opens a new generation span under the same parent agent span.
    The conversation history grows with each turn — the growing context is
    visible in successive generation spans in Langfuse.
    """

    conversation: list[dict[str, Any]] = []

    turns = [
        "What delivery options does Northwind offer?",
        "What is the difference between Standard Delivery and Made-to-Order?",
        "Which tent would you recommend for my first winter trip?",
    ]

    agent_span = langfuse.start_observation(
        name="multi-turn-support-session",
        as_type="agent",
        input={"customer_id": customer_id, "num_turns": len(turns)},
    )

    for i, question in enumerate(turns, start=1):
        conversation.append({"role": "user", "content": question})

        generation = agent_span.start_observation(
            name=f"turn-{i}",
            as_type="generation",
            model=MODEL,
            # Record the full conversation history at this turn.
            input={"system": SYSTEM_PROMPT, "messages": list(conversation)},
        )

        response = anthropic_client.messages.create(
            model=MODEL,
            system=SYSTEM_PROMPT,
            messages=conversation,
            max_tokens=200,
        )

        answer = response.content[0].text
        conversation.append({"role": "assistant", "content": answer})

        generation.update(
            output=answer,
            usage_details={
                "prompt_tokens": response.usage.input_tokens,
                "completion_tokens": response.usage.output_tokens,
                "total_tokens": response.usage.input_tokens
                + response.usage.output_tokens,
            },
        )
        generation.end()

        print(f"Turn {i}: {answer[:80]}...")

    agent_span.update(output={"turns_completed": len(turns)})
    agent_span.end()


def main() -> None:
    with propagate_attributes(tags=["05-llm-instrumentation"]):
        print("--- Example 1: Single-turn Claude query ---\n")
        ask_claude(
            question="What pre-order lead times does Northwind offer?",
            customer_id="cust-00333",
        )

        print("\n--- Example 2: Multi-turn conversation ---\n")
        multi_turn_conversation(customer_id="cust-00444")

        langfuse.flush()
        print("\nAll traces sent.")
        print("Compare this with 01_openai_tracing.py in your dashboard.")
        print("Both show token usage and cost despite different provider APIs.")


if __name__ == "__main__":
    main()
