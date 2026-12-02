"""01_supervisor_pattern.py — Supervisor routing to specialist support agents.

Scenario
--------
A customer contacts Northwind Outfitters support with a complex query that spans
multiple domains:
  "I need a tent for a trip in three weeks, I want Trail Club points, and I'm worried
  about returning it if it does not suit me."

A supervisor agent classifies the intent and delegates each concern to the
appropriate specialist:
  - OrdersSpecialist   → products, delivery options, and prices
  - LoyaltySpecialist  → Trail Club membership and points
  - ReturnsSpecialist  → the Returns Promise

The supervisor then synthesises the specialists' answers into one response.

Concept: supervisor pattern
-----------------------------
In a multi-agent system, a supervisor receives a request and routes it
to specialist sub-agents.  Each specialist handles only what it knows
best; the supervisor assembles the final answer.

Tracing this in Langfuse shows:
    [agent] supervisor
      └── [generation] classify-intent
      └── [agent]      orders-specialist
            └── [generation] orders-answer
      └── [agent]      loyalty-specialist
            └── [generation] loyalty-answer
      └── [agent]      returns-specialist
            └── [generation] returns-answer
      └── [generation] synthesise

This tree lets you measure each specialist's latency and cost
independently and identify which agent adds the most value.

Run
---
    uv sync
    cp .env.example .env  # needs LANGFUSE_* and AZURE_OPENAI_* keys
    uv run python 01_supervisor_pattern.py
"""

import os
from urllib.parse import urlparse

from dotenv import load_dotenv
from langfuse import Langfuse, propagate_attributes
from openai import OpenAI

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
# Specialist agents — each receives a parent span so their generation spans
# are nested correctly under the supervisor trace.
# ---------------------------------------------------------------------------


def orders_specialist(parent_span, query: str) -> str:
    """Answer questions about Northwind delivery options and prices."""
    gen = parent_span.start_observation(
        name="orders-specialist",
        as_type="agent",
        input={"query": query},
    )
    messages = [
        {
            "role": "system",
            "content": "You are a Northwind Outfitters orders specialist. Answer questions about "
            "Standard Delivery, pre-orders, and Made-to-Order items. Be concise.",
        },
        {"role": "user", "content": query},
    ]
    resp = openai_client.chat.completions.create(
        model=MODEL, messages=messages, max_tokens=150
    )
    answer = resp.choices[0].message.content or ""
    gen.update(
        output=answer,
        usage_details={
            "prompt_tokens": resp.usage.prompt_tokens,
            "completion_tokens": resp.usage.completion_tokens,
            "total_tokens": resp.usage.total_tokens,
        },
    )
    gen.end()
    return answer


def loyalty_specialist(parent_span, query: str) -> str:
    """Answer questions about Northwind Trail Club membership products."""
    gen = parent_span.start_observation(
        name="loyalty-specialist",
        as_type="agent",
        input={"query": query},
    )
    messages = [
        {
            "role": "system",
            "content": "You are a Northwind Outfitters Trail Club specialist. Answer questions about "
            "Trail Club membership, points, and member prices. Be concise.",
        },
        {"role": "user", "content": query},
    ]
    resp = openai_client.chat.completions.create(
        model=MODEL, messages=messages, max_tokens=150
    )
    answer = resp.choices[0].message.content or ""
    gen.update(
        output=answer,
        usage_details={
            "prompt_tokens": resp.usage.prompt_tokens,
            "completion_tokens": resp.usage.completion_tokens,
            "total_tokens": resp.usage.total_tokens,
        },
    )
    gen.end()
    return answer


def returns_specialist(parent_span, query: str) -> str:
    """Answer questions about the Returns Promise."""
    gen = parent_span.start_observation(
        name="returns-specialist",
        as_type="agent",
        input={"query": query},
    )
    messages = [
        {
            "role": "system",
            "content": "You are a Northwind Outfitters returns specialist. Explain the Returns "
            "Promise: 30 days for unused items, 60 days for Trail Club members, and how "
            "refunds are paid. Be concise.",
        },
        {"role": "user", "content": query},
    ]
    resp = openai_client.chat.completions.create(
        model=MODEL, messages=messages, max_tokens=150
    )
    answer = resp.choices[0].message.content or ""
    gen.update(
        output=answer,
        usage_details={
            "prompt_tokens": resp.usage.prompt_tokens,
            "completion_tokens": resp.usage.completion_tokens,
            "total_tokens": resp.usage.total_tokens,
        },
    )
    gen.end()
    return answer


# ---------------------------------------------------------------------------
# Supervisor.
# ---------------------------------------------------------------------------


def supervisor_agent(customer_query: str, customer_id: str) -> str:
    """Classify the query, delegate to specialists, synthesise the answer."""

    agent_span = langfuse.start_observation(
        name="supervisor-support-agent",
        as_type="agent",
        input={"customer_id": customer_id, "query": customer_query},
    )

    try:
        # ------------------------------------------------------------------
        # Step 1: Classify intent — which specialists are needed?
        # ------------------------------------------------------------------
        classify_gen = agent_span.start_observation(
            name="classify-intent",
            as_type="generation",
            model=MODEL,
            input=[{"role": "user", "content": customer_query}],
        )
        classify_resp = openai_client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "Classify which support domains are needed to answer this "
                    "customer query. Reply with a comma-separated list of one "
                    "or more: orders, loyalty, returns",
                },
                {"role": "user", "content": customer_query},
            ],
            max_tokens=30,
        )
        domains_raw = classify_resp.choices[0].message.content or "orders"
        domains = [d.strip().lower() for d in domains_raw.split(",")]
        classify_gen.update(
            output=domains_raw,
            usage_details={
                "prompt_tokens": classify_resp.usage.prompt_tokens,
                "completion_tokens": classify_resp.usage.completion_tokens,
                "total_tokens": classify_resp.usage.total_tokens,
            },
        )
        classify_gen.end()
        print(f"Routing to specialists: {domains}")

        # ------------------------------------------------------------------
        # Step 2: Delegate to each required specialist.
        # ------------------------------------------------------------------
        specialist_answers: dict[str, str] = {}

        if "orders" in domains:
            specialist_answers["orders"] = orders_specialist(
                agent_span, customer_query
            )
        if "loyalty" in domains:
            specialist_answers["loyalty"] = loyalty_specialist(agent_span, customer_query)
        if "returns" in domains:
            specialist_answers["returns"] = returns_specialist(agent_span, customer_query)

        # ------------------------------------------------------------------
        # Step 3: Synthesise the specialist answers into one reply.
        # ------------------------------------------------------------------
        context = "\n\n".join(
            f"{domain.upper()} specialist: {ans}"
            for domain, ans in specialist_answers.items()
        )
        synth_messages = [
            {
                "role": "system",
                "content": "You are a senior Northwind Outfitters support agent. Synthesise the "
                "specialist answers below into one clear, concise response "
                "for the customer. Do not repeat yourself.",
            },
            {
                "role": "user",
                "content": f"Customer asked: {customer_query}\n\n{context}",
            },
        ]
        synth_gen = agent_span.start_observation(
            name="synthesise",
            as_type="generation",
            model=MODEL,
            input=synth_messages,
        )
        synth_resp = openai_client.chat.completions.create(
            model=MODEL, messages=synth_messages, max_tokens=300
        )
        final_answer = synth_resp.choices[0].message.content or ""
        synth_gen.update(
            output=final_answer,
            usage_details={
                "prompt_tokens": synth_resp.usage.prompt_tokens,
                "completion_tokens": synth_resp.usage.completion_tokens,
                "total_tokens": synth_resp.usage.total_tokens,
            },
        )
        synth_gen.end()

        agent_span.update(output={"answer": final_answer, "domains": domains})
        print(f"\nFinal answer: {final_answer}")
        return final_answer

    finally:
        agent_span.end()


def main() -> None:
    with propagate_attributes(tags=["10-multi-agent-systems"]):
        print("--- Northwind Outfitters: supervisor multi-agent ---\n")
        supervisor_agent(
            customer_query=(
                "I need a tent for a trip in three weeks. I want to earn Trail Club points and I'm "
                "worried about being stuck with it if it does not suit me. What should I do?"
            ),
            customer_id="cust-03333",
        )

        langfuse.flush()
        print("\nTrace sent. Expand 'supervisor-support-agent' in Langfuse to see:")
        print(
            "  classify-intent → orders-specialist + loyalty-specialist + returns-specialist → synthesise"
        )


if __name__ == "__main__":
    main()
