"""02_agent_with_tools.py — A tool-using agent for Northwind Outfitters support.

Scenario
--------
A customer asks: "I need a tent delivered within 5 days and I bought boots
22 days ago — what are my delivery options and can I still return the boots?"

The agent must:
  1. Decide which tools to call (Azure OpenAI function-calling drives this)
  2. Call the Northwind product search tool
  3. Call the returns window checker tool
  4. Synthesise a final answer

We trace every step so we can see the agent's decision-making chain in
Langfuse: which tools it chose, what they returned, and the final
generation that composed the answer.

Concept: OpenAI function-calling with Langfuse
-----------------------------------------------
When the model returns a tool_calls message, we:
  1. Trace the decision generation (the model's "thought")
  2. Execute each tool and trace it as as_type="tool"
  3. Feed tool results back and trace the final synthesis generation

The trace tree becomes a readable story:
    [agent] order-query-agent
      └── [generation] decide-tools        ← model chooses which tools
      └── [tool]       search_products     ← tool execution
      └── [tool]       check_returns_window   ← tool execution
      └── [generation] synthesise-answer  ← final response

Run
---
    uv sync
    cp .env.example .env  # needs LANGFUSE_* and AZURE_OPENAI_* keys
    uv run python 02_agent_with_tools.py
"""

import json
import os
import time
from typing import Any
from urllib.parse import urlparse

from dotenv import load_dotenv
from langfuse import Langfuse
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam

load_dotenv()


# ---------------------------------------------------------------------------
# Azure AI Foundry / Azure OpenAI helpers.
# ---------------------------------------------------------------------------
def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def resolve_azure_openai_base_url() -> str:
    raw_url = os.getenv("AZURE_OPENAI_BASE_URL") or os.getenv("AZURE_OPENAI_ENDPOINT")
    if not raw_url:
        raise RuntimeError(
            "Missing required environment variable: AZURE_OPENAI_BASE_URL or AZURE_OPENAI_ENDPOINT"
        )
    normalized_url = raw_url.rstrip("/")
    host = urlparse(normalized_url).netloc.lower()
    if host.endswith("services.ai.azure.com"):
        raise RuntimeError(
            "AZURE_OPENAI_BASE_URL points to an Azure AI Foundry project endpoint. "
            "Use the Azure OpenAI resource endpoint instead, for example: "
            "https://<resource>.openai.azure.com/openai/v1/"
        )
    if (
        host.endswith("openai.azure.com")
        or host.endswith("cognitiveservices.azure.com")
    ) and not normalized_url.endswith("/openai/v1"):
        normalized_url = f"{normalized_url}/openai/v1"
    return f"{normalized_url}/"


langfuse = Langfuse(
    public_key=require_env("LANGFUSE_PUBLIC_KEY"),
    secret_key=require_env("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
)

openai_client = OpenAI(
    api_key=require_env("AZURE_OPENAI_API_KEY"),
    base_url=resolve_azure_openai_base_url(),
)

MODEL = os.getenv("AZURE_OPENAI_MODEL", "gpt-4o")

# ---------------------------------------------------------------------------
# System prompt for the Northwind support agent.
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = (
    "You are Flo, a Northwind Outfitters support assistant. "
    "Use the tools available to look up delivery and returns information. "
    "Always check the returns window when a customer mentions an earlier order. "
    "Do not give personalised safety advice."
)

# ---------------------------------------------------------------------------
# OpenAI function-calling tool definitions.
# ---------------------------------------------------------------------------
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_northwind_products",
            "description": (
                "Search Northwind Outfitters delivery options that arrive within a number of days."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "max_days": {
                        "type": "integer",
                        "description": "Latest acceptable delivery, in days from today.",
                    }
                },
                "required": ["max_days"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_returns_window",
            "description": "Check whether an item delivered N days ago can still be returned.",
            "parameters": {
                "type": "object",
                "properties": {
                    "days_since_delivery": {
                        "type": "integer",
                        "description": "Days since the item was delivered.",
                    }
                },
                "required": ["days_since_delivery"],
            },
        },
    },
]


# ---------------------------------------------------------------------------
# Tool implementations (simulated; in production these hit real APIs).
# ---------------------------------------------------------------------------
def search_northwind_products(max_days: int) -> list[dict[str, Any]]:
    """Return delivery options that arrive within the requested number of days."""
    time.sleep(0.05)
    all_options = [
        {"name": "Next-Day Delivery", "days": 1, "price_gbp": 5.95},
        {"name": "Click & Collect", "days": 3, "price_gbp": 0.00},
        {"name": "Standard Delivery", "days": 5, "price_gbp": 3.95},
        {"name": "Pre-order 30", "days": 30, "price_gbp": 3.95},
        {"name": "Made-to-Order", "days": 56, "price_gbp": 0.00},
        {"name": "Pre-order 90", "days": 90, "price_gbp": 3.95},
    ]
    return [o for o in all_options if o["days"] <= max_days]


def check_returns_window(days_since_delivery: int) -> dict[str, Any]:
    """Return Returns Promise details."""
    time.sleep(0.02)
    window = 30
    return {
        "days_since_delivery": days_since_delivery,
        "window_days": window,
        "days_left": max(window - days_since_delivery, 0),
        "can_return_unused": days_since_delivery <= window,
    }


TOOL_FUNCTIONS: dict[str, Any] = {
    "search_northwind_products": search_northwind_products,
    "check_returns_window": check_returns_window,
}


def run_agent(question: str, customer_id: str) -> str:
    """Run the Northwind support agent for one customer question.

    Uses Azure OpenAI function-calling to drive tool selection.  Every step
    — the tool-decision generation, each tool call, and the synthesis
    generation — is recorded as a child span of the root agent span.
    """

    messages: list[ChatCompletionMessageParam] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]

    # Root agent span for the whole interaction.
    agent_span = langfuse.start_observation(
        name="order-query-agent",
        as_type="agent",
        input={"customer_id": customer_id, "question": question},
    )

    try:
        # ------------------------------------------------------------------
        # Step 1: Let the model decide which tools to call.
        # ------------------------------------------------------------------
        decision_gen = agent_span.start_observation(
            name="decide-tools",
            as_type="generation",
            model=MODEL,
            input=messages,
        )

        decision_response = openai_client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
        decision_msg = decision_response.choices[0].message

        decision_gen.update(
            output=decision_msg.model_dump(),
            usage_details={
                "prompt_tokens": decision_response.usage.prompt_tokens,
                "completion_tokens": decision_response.usage.completion_tokens,
                "total_tokens": decision_response.usage.total_tokens,
            },
        )
        decision_gen.end()

        # Append the model's tool-call message to the conversation.
        messages.append(decision_msg.model_dump())  # type: ignore[arg-type]

        # ------------------------------------------------------------------
        # Step 2: Execute each requested tool call, traced individually.
        # ------------------------------------------------------------------
        for tool_call in decision_msg.tool_calls or []:
            fn_name = tool_call.function.name
            fn_args = json.loads(tool_call.function.arguments or "{}")

            print(f"  Tool: {fn_name}({fn_args})")

            # Trace the tool execution as a child of the agent span.
            tool_obs = agent_span.start_observation(
                name=fn_name,
                as_type="tool",
                input=fn_args,
            )
            result = TOOL_FUNCTIONS[fn_name](**fn_args)
            tool_obs.update(output=result)
            tool_obs.end()

            # Feed the tool result back into the conversation.
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(result),
                }
            )

        # ------------------------------------------------------------------
        # Step 3: Synthesise the final answer from tool results.
        # ------------------------------------------------------------------
        synthesis_gen = agent_span.start_observation(
            name="synthesise-answer",
            as_type="generation",
            model=MODEL,
            input=messages,
        )

        synthesis_response = openai_client.chat.completions.create(
            model=MODEL,
            messages=messages,
        )
        answer = synthesis_response.choices[0].message.content or ""

        synthesis_gen.update(
            output=answer,
            usage_details={
                "prompt_tokens": synthesis_response.usage.prompt_tokens,
                "completion_tokens": synthesis_response.usage.completion_tokens,
                "total_tokens": synthesis_response.usage.total_tokens,
            },
        )
        synthesis_gen.end()

        agent_span.update(output={"answer": answer})
        print(f"\nAnswer: {answer}")
        return answer

    finally:
        agent_span.end()


def main() -> None:
    print("--- Northwind Outfitters: tool-using support agent ---\n")
    run_agent(
        question=(
            "I need a tent delivered within 5 days, and I bought boots 22 days ago. "
            "What are my delivery options, and can I still return the boots?"
        ),
        customer_id="cust-00777",
    )

    langfuse.flush()
    print("\nTrace sent. Expand the agent span in Langfuse to see:")
    print("  • decide-tools generation (model's function-call decision)")
    print("  • search_northwind_products tool span")
    print("  • check_returns_window tool span")
    print("  • synthesise-answer generation (final response)")


if __name__ == "__main__":
    main()
