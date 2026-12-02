"""01_openai_tracing.py — Tracing OpenAI LLM calls as generation observations.

Scenario
--------
The Northwind Outfitters support agent receives the question:
"What made-to-order options does Northwind offer?"

Instead of using a static knowledge base, we call Azure OpenAI to generate
the answer.  We trace the LLM call as a "generation" span so Langfuse captures:
- The exact prompt sent to the model
- The model's response
- Token usage (input / output / total)
- Latency and cost estimates

Concept: as_type="generation"
-------------------------------
A generation span is a special kind of span for LLM calls.  It understands
model names, prompt/completion structure, and token counts.  Langfuse uses
this information to:
  - Display the prompt in a human-readable chat format
  - Calculate cost estimates (based on known model pricing)
  - Power the token-usage analytics in the dashboard

Concept: update-then-end pattern
----------------------------------
In the v4 SDK, `.end()` closes the span with a timestamp only.
All data (output, usage_details, level) must be attached via `.update()`
*before* `.end()` is called.

v4 SDK key points
-----------------
- `start_observation(as_type="generation", model=...)` creates a generation.
- `usage_details` keys mirror OpenAI's response.usage field names:
    {"prompt_tokens": N, "completion_tokens": M, "total_tokens": X}
- Nested generations: call `parent_span.start_observation(...)` not
  `langfuse.start_observation(...)` to make a child.

Run
---
    uv sync
    cp .env.example .env  # needs LANGFUSE_* and AZURE_OPENAI_* keys
    uv run python 01_openai_tracing.py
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
    _allowed_azure_suffixes = ("openai.azure.com", "cognitiveservices.azure.com")
    if not any(host.endswith(s) for s in _allowed_azure_suffixes):
        raise RuntimeError(
            f"AZURE_OPENAI_BASE_URL host '{host}' is not an allowed Azure endpoint. "
            "Expected a host ending in .openai.azure.com or .cognitiveservices.azure.com."
        )
    if not normalized_url.endswith("/openai/v1"):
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
# System prompt that grounds the model as a Northwind Outfitters support agent.
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = (
    "You are Flo, a Northwind Outfitters support assistant.  "
    "Answer questions clearly and accurately about Northwind's "
    "products, delivery, and returns.  Do not give personalised safety advice.  "
    "Keep responses concise (2-4 sentences)."
)


def ask_support_agent(question: str, customer_id: str) -> str:
    """Ask the Northwind support agent a question; return the answer.

    The entire exchange — the outer agent span and the inner generation
    span — is recorded in Langfuse.

    Trace tree:
        [agent] northwind-support-query
          └── [generation] openai-chat  ← token counts, cost, prompt
    """

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]

    # Open the root agent span.
    agent_span = langfuse.start_observation(
        name="northwind-support-query",
        as_type="agent",
        input={"customer_id": customer_id, "question": question},
    )

    # ------------------------------------------------------------------
    # Open a generation span *on the agent span* so it becomes a child.
    #
    # Concept: specifying the model at span creation time lets Langfuse
    # look up the model's pricing and show cost estimates automatically.
    # ------------------------------------------------------------------
    generation = agent_span.start_observation(
        name="openai-chat",
        as_type="generation",
        model=MODEL,
        input=messages,
        model_parameters={"temperature": 0.2, "max_tokens": 300},
    )

    try:
        response = openai_client.chat.completions.create(
            model=MODEL,
            messages=messages,
            temperature=0.2,
            max_tokens=300,
        )
    except Exception as exc:
        # Record the failure in the generation before re-raising.
        # Use only the exception type name — full str(exc) from SDK errors can
        # contain request headers or key prefixes that must not reach Langfuse.
        err_type = type(exc).__name__
        generation.update(
            level="ERROR",
            status_message=err_type,
        )
        generation.end()
        agent_span.update(level="ERROR", status_message=err_type)
        agent_span.end()
        raise

    answer = response.choices[0].message.content or ""
    finish_reason = response.choices[0].finish_reason

    # ------------------------------------------------------------------
    # Attach output and token usage, then close the generation span.
    #
    # usage_details keys come from OpenAI's response.usage object.
    # Langfuse uses these counts to calculate cost estimates.
    # ------------------------------------------------------------------
    generation.update(
        output=answer,
        usage_details={
            "prompt_tokens": response.usage.prompt_tokens,
            "completion_tokens": response.usage.completion_tokens,
            "total_tokens": response.usage.total_tokens,
        },
        # Mark as WARNING if the model hit the token limit (truncated output).
        level="WARNING" if finish_reason == "length" else "DEFAULT",
        status_message=finish_reason,
    )
    generation.end()

    agent_span.update(output={"answer": answer})
    agent_span.end()

    print(f"Q: {question}")
    print(f"A: {answer}")
    print(f"   tokens: {response.usage.total_tokens}  finish: {finish_reason}")
    return answer


def main() -> None:
    with propagate_attributes(tags=["05-llm-instrumentation"]):
        print("--- Example 1: Made-to-order question ---\n")
        ask_support_agent(
            question="What made-to-order options does Northwind offer?",
            customer_id="cust-00111",
        )

        print("\n--- Example 2: Returns window ---\n")
        ask_support_agent(
            question="Can I return a made-to-order tent if it does not fit?",
            customer_id="cust-00222",
        )

        langfuse.flush()
        print("\nAll traces sent.")
        print("Open your Langfuse dashboard → click a trace → expand the")
        print("generation span to see the prompt, response, and token usage.")


if __name__ == "__main__":
    main()
