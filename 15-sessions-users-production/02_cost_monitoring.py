"""02_cost_monitoring.py — Per-query cost budgets for the support agent.

Scenario
--------
The Northwind Outfitters engineering team sets a cost budget for the support
agent:
  - Warn (level="WARNING")  if a single query costs more than $0.01
  - Abort (level="ERROR")   if a query would cost more than $0.05

We estimate the cost from token counts using known model pricing, and
record it in Langfuse so the team can:
  - Alert on budget breaches in the dashboard
  - Track spend per customer over time
  - Compare model costs when evaluating cheaper alternatives

Concept: cost_details
-----------------------
The `cost_details` parameter on a generation span accepts a dict of
arbitrary cost keys in USD (as floats).  Langfuse sums these in the
analytics view and can render them as cost timeseries.

Use it when you want custom cost breakdowns — e.g. splitting the cost
of a prompt cache hit from a cache miss, or tracking embedding costs
separately from completion costs.

Concept: level as a severity signal
-------------------------------------
Setting `level="WARNING"` or `level="ERROR"` on a span is the mechanism
for flagging problems in Langfuse.  The dashboard shows warning/error
spans with coloured highlights, and you can filter or alert on them.

Run
---
    uv sync
    cp .env.example .env  # needs LANGFUSE_* and AZURE_OPENAI_* keys
    uv run python 02_cost_monitoring.py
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

# ---------------------------------------------------------------------------
# Model pricing in USD per 1,000 tokens.
# Update these when Azure OpenAI publishes new pricing for your deployment.
# ---------------------------------------------------------------------------
MODEL_PRICING: dict[str, dict[str, float]] = {
    "gpt-4o-mini": {"input_per_1k": 0.000150, "output_per_1k": 0.000600},
    "gpt-4o": {"input_per_1k": 0.005000, "output_per_1k": 0.015000},
}

# Cost thresholds in USD.
WARN_THRESHOLD = 0.01  # Warn if a single query exceeds this
ABORT_THRESHOLD = 0.05  # Error level if it would exceed this

SYSTEM_PROMPT = "You are Flo, a Northwind Outfitters support assistant. Answer accurately and concisely. Do not give personalised safety advice."


def estimate_cost(model_key: str, prompt_tokens: int, completion_tokens: int) -> float:
    """Estimate the USD cost of one API call from token counts."""
    pricing = MODEL_PRICING.get(model_key, MODEL_PRICING["gpt-4o-mini"])
    return (
        prompt_tokens / 1000 * pricing["input_per_1k"]
        + completion_tokens / 1000 * pricing["output_per_1k"]
    )


def handle_query_with_budget(
    question: str,
    customer_id: str,
    model_key: str = "gpt-4o-mini",
) -> str:
    """Run one support query and enforce cost budgets.

    model_key is a key into MODEL_PRICING; the actual deployment name sent to
    Azure is read from AZURE_OPENAI_MODEL (or defaults to 'gpt-4o').

    If the estimated cost exceeds the abort threshold the query still
    completes, but the generation span is marked ERROR so it shows in
    the Langfuse alerts view.
    """
    deployment = os.getenv("AZURE_OPENAI_MODEL", "gpt-4o")

    agent_span = langfuse.start_observation(
        name="budgeted-support-query",
        as_type="agent",
        input={
            "customer_id": customer_id,
            "question": question,
            "model_key": model_key,
        },
    )

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]

    gen = agent_span.start_observation(
        name="answer-generation",
        as_type="generation",
        model=deployment,
        input=messages,
    )

    resp = openai_client.chat.completions.create(
        model=deployment, messages=messages, max_tokens=300
    )
    answer = resp.choices[0].message.content or ""
    p_tok = resp.usage.prompt_tokens
    c_tok = resp.usage.completion_tokens

    cost_usd = estimate_cost(model_key, p_tok, c_tok)
    pricing = MODEL_PRICING.get(model_key, MODEL_PRICING["gpt-4o-mini"])

    # ------------------------------------------------------------------
    # Set level based on cost threshold.
    # ------------------------------------------------------------------
    if cost_usd > ABORT_THRESHOLD:
        level = "ERROR"
        status = f"Cost ${cost_usd:.5f} exceeds abort threshold ${ABORT_THRESHOLD}"
    elif cost_usd > WARN_THRESHOLD:
        level = "WARNING"
        status = f"Cost ${cost_usd:.5f} exceeds warn threshold ${WARN_THRESHOLD}"
    else:
        level = "DEFAULT"
        status = f"Cost ${cost_usd:.5f} within budget"

    gen.update(
        output=answer,
        usage_details={
            "prompt_tokens": p_tok,
            "completion_tokens": c_tok,
            "total_tokens": p_tok + c_tok,
        },
        # cost_details stores arbitrary cost breakdowns in USD.
        cost_details={
            "input_cost_usd": round(p_tok / 1000 * pricing["input_per_1k"], 6),
            "output_cost_usd": round(c_tok / 1000 * pricing["output_per_1k"], 6),
            "total_cost_usd": round(cost_usd, 6),
        },
        level=level,
        status_message=status,
    )
    gen.end()

    agent_span.update(
        output={"answer": answer, "cost_usd": cost_usd},
        level=level,
    )
    agent_span.end()

    print(f"Q: {question[:60]}...")
    print(
        f"   model_key={model_key}  tokens={p_tok + c_tok}  cost=${cost_usd:.5f}  [{level}]"
    )
    return answer


def main() -> None:
    with propagate_attributes(tags=["15-sessions-users-production"]):
        queries = [
            ("What is the returns window?", "cust-08888", "gpt-4o-mini"),
            (
                "Explain every Northwind product in exhaustive detail please.",
                "cust-08889",
                "gpt-4o-mini",
            ),
            (
                "How does Northwind compare to other outdoor-gear shops?",
                "cust-08890",
                "gpt-4o",
            ),
        ]

        print("--- Cost-monitored support queries ---\n")
        for question, customer_id, model_key in queries:
            handle_query_with_budget(question, customer_id, model_key)
            print()

        langfuse.flush()
        print("All traces sent.")
        print("In Langfuse → Traces, filter by level=WARNING or level=ERROR to see")
        print("queries that exceeded the cost budget.")


if __name__ == "__main__":
    main()
