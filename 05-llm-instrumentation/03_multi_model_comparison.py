"""03_multi_model_comparison.py — Compare models under one parent trace.

Scenario
--------
The Northwind Outfitters team wants to know which LLM gives the best answer to:
"Explain the Returns Promise in exactly two sentences."

We send the same prompt to Azure OpenAI and Anthropic in a single trace so we
can compare latency, token usage, cost, and answer quality side-by-side
in the Langfuse dashboard.

Concept: shared parent span for model comparison
-------------------------------------------------
Creating all generation spans as children of one parent span groups the
comparison in Langfuse.  In the dashboard you can:
  - Expand the parent and see both model responses in one view
  - Compare latency bars for each model
  - See cost estimates side by side

This pattern is useful whenever you are A/B testing prompts or models
before deciding which to deploy in production.

Concept: error isolation
-------------------------
If one model call fails, we catch the exception, record it in the
generation span with level="ERROR", and continue with the next model.
The parent span is only marked as ERROR if all models fail.

Run
---
    uv sync
    cp .env.example .env  # needs LANGFUSE_*, AZURE_OPENAI_*, ANTHROPIC_API_KEY
    uv run python 03_multi_model_comparison.py
"""

import os
import time
from typing import Any
from urllib.parse import urlparse

import anthropic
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
claude_client = anthropic.Anthropic(api_key=require_env("ANTHROPIC_API_KEY"))

AZURE_MODEL = os.getenv("AZURE_OPENAI_MODEL", "gpt-4o")

SYSTEM_PROMPT = (
    "You are Flo, a Northwind Outfitters support assistant. "
    "Answer accurately and concisely. Do not give personalised safety advice."
)


def _call_openai(model: str, messages: list[dict[str, Any]]) -> dict[str, Any]:
    """Make an Azure OpenAI chat completion and return a normalised result dict."""
    response = openai_client.chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=200,
    )
    return {
        "answer": response.choices[0].message.content or "",
        "prompt_tokens": response.usage.prompt_tokens,
        "completion_tokens": response.usage.completion_tokens,
        "total_tokens": response.usage.total_tokens,
        "finish_reason": response.choices[0].finish_reason,
    }


def _call_anthropic(model: str, messages: list[dict[str, Any]]) -> dict[str, Any]:
    """Make an Anthropic messages call and return a normalised result dict."""
    response = claude_client.messages.create(
        model=model,
        system=SYSTEM_PROMPT,
        messages=messages,
        max_tokens=200,
    )
    input_tokens = response.usage.input_tokens
    output_tokens = response.usage.output_tokens
    return {
        "answer": response.content[0].text,
        "prompt_tokens": input_tokens,
        "completion_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "finish_reason": response.stop_reason,
    }


# ---------------------------------------------------------------------------
# Model registry — add entries here to extend the comparison.
# ---------------------------------------------------------------------------
MODELS: list[dict[str, Any]] = [
    {
        "name": "azure-openai",
        "provider": "openai",
        "model_id": AZURE_MODEL,
    },
    {
        "name": "claude-3-5-haiku",
        "provider": "anthropic",
        "model_id": "claude-3-5-haiku-20241022",
    },
]


def compare_models(prompt: str, customer_id: str) -> dict[str, Any]:
    """Run prompt across all models; return results keyed by model name.

    All generation spans are children of one parent agent span so the
    comparison is grouped in the Langfuse UI.
    """

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]

    # The parent span represents the comparison experiment.
    parent_span = langfuse.start_observation(
        name="model-comparison",
        as_type="agent",
        input={"prompt": prompt, "customer_id": customer_id, "num_models": len(MODELS)},
        metadata={"experiment": "returns-explanation-benchmark"},
    )

    results: dict[str, Any] = {}

    for model_config in MODELS:
        name = model_config["name"]
        provider = model_config["provider"]
        model_id = model_config["model_id"]

        print(f"  Testing {name}...")
        start = time.perf_counter()

        # Each model gets its own generation span under the parent.
        generation = parent_span.start_observation(
            name=f"generation-{name}",
            as_type="generation",
            model=model_id,
            input=messages,
        )

        try:
            if provider == "openai":
                data = _call_openai(model_id, messages)
            else:
                # Anthropic doesn't use the system message in the messages list.
                user_only = [m for m in messages if m["role"] == "user"]
                data = _call_anthropic(model_id, user_only)

            latency = time.perf_counter() - start

            generation.update(
                output=data["answer"],
                usage_details={
                    "prompt_tokens": data["prompt_tokens"],
                    "completion_tokens": data["completion_tokens"],
                    "total_tokens": data["total_tokens"],
                },
                metadata={"latency_s": round(latency, 3)},
                status_message=data["finish_reason"],
            )
            results[name] = {**data, "latency_s": latency}

        except Exception as exc:
            # Use only the exception type name — full str(exc) from SDK errors
            # can contain request headers or key prefixes.
            err_type = type(exc).__name__
            generation.update(level="ERROR", status_message=err_type)
            results[name] = {"error": err_type}

        finally:
            generation.end()

    parent_span.update(output={"models_tested": list(results.keys())})
    parent_span.end()
    return results


def print_results(results: dict[str, Any]) -> None:
    print("\n--- Comparison results ---")
    for model, data in results.items():
        print(f"\n{model}:")
        if "error" in data:
            print(f"  ERROR: {data['error']}")
        else:
            print(f"  Latency : {data['latency_s']:.2f}s")
            print(f"  Tokens  : {data['total_tokens']}")
            print(f"  Answer  : {data['answer'][:120]}...")


def main() -> None:
    with propagate_attributes(tags=["05-llm-instrumentation"]):
        print("--- Northwind Outfitters: multi-model comparison ---\n")

        results = compare_models(
            prompt="Explain the Returns Promise in exactly two sentences.",
            customer_id="internal-qa",
        )

        print_results(results)

        langfuse.flush()
        print("\nTrace sent. In Langfuse, expand the 'model-comparison' agent span")
        print("to see both generations side-by-side with latency and token counts.")


if __name__ == "__main__":
    main()
