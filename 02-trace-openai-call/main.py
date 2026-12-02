import os
from urllib.parse import urlparse
from typing import Any

from langfuse import Langfuse, propagate_attributes
from openai import AuthenticationError, OpenAI
from dotenv import load_dotenv


load_dotenv()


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


# Initialize the LangFuse client
langfuse = Langfuse(
    public_key=require_env("LANGFUSE_PUBLIC_KEY"),
    secret_key=require_env("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
)

# Initialize our OpenAI client with Foundry settings
client = OpenAI(
    api_key=require_env("AZURE_OPENAI_API_KEY"),
    base_url=resolve_azure_openai_base_url(),
)

model_name = os.getenv("AZURE_OPENAI_MODEL", "gpt-4o")


def summarize_messages(messages: list[dict[str, Any]]) -> str:
    return "\n".join(f"{message['role']}: {message['content']}" for message in messages)


def run_traced_chat(messages: list[dict[str, Any]]) -> None:
    input_summary = summarize_messages(messages)

    # WHY a parent span?
    # A span represents one "unit of work" — in this case the whole chat
    # request/response cycle.  Wrapping the LLM call in a parent span lets
    # you attach metadata (timings, user context, retry info) at the
    # request level, separate from the raw LLM call data below.
    span = langfuse.start_observation(
        name="02-trace-openai-call-llm-call",
        as_type="span",
    )

    try:
        response = client.chat.completions.create(
            model=model_name,
            messages=messages,
        )
    except AuthenticationError as exc:
        raise RuntimeError(
            "Azure OpenAI authentication failed. Check AZURE_OPENAI_API_KEY, "
            "the Azure OpenAI resource endpoint in AZURE_OPENAI_BASE_URL, and that "
            "AZURE_OPENAI_MODEL is the deployment name for that resource, not just "
            "the base model family name."
        ) from exc

    model_output = response.choices[0].message.content
    finish_reason = response.choices[0].finish_reason
    token_usage = response.usage.model_dump(
        include={
            "prompt_tokens",
            "completion_tokens",
            "total_tokens",
        }
    )

    print(f"Messages:\n{input_summary}")
    print(f"Output: {model_output}")
    print(f"Finish reason: {finish_reason}")
    print(f"Token usage: {token_usage}")

    # WHY as_type="generation" (not "span")?
    # A generation is a specialised span for LLM calls.  It understands
    # model names and token counts, so Langfuse can:
    #   - Render prompts in a human-readable chat format
    #   - Calculate cost estimates from known model pricing
    #   - Aggregate token usage across all generations in a project
    # Call it on `span` (not `langfuse`) so it becomes a child — the
    # hierarchy makes it easy to drill into the LLM call from the trace.
    generation = span.start_observation(
        name="02-trace-openai-call-generation",
        as_type="generation",
        model=model_name,
        input=messages,
    )

    # WHY update() before end()?
    # In the v4 SDK, end() records only the finish timestamp.
    # All data (output, token counts, level) must be attached via update()
    # first — calling end() with kwargs is not supported.
    generation.update(
        output=model_output,
        usage_details=token_usage,
        # level="WARNING" if the model hit its token budget (truncated
        # output).  This makes budget breaches visible in the trace list
        # without opening every individual trace.
        level="DEFAULT" if finish_reason == "stop" else "WARNING",
        status_message=finish_reason,
        metadata={
            "finish_reason": finish_reason,
        },
    )
    generation.end()
    span.end()


# Define the messages sent to the model
messages = [
    {
        "role": "system",
        "content": (
            "You are Flo, a Northwind Outfitters support assistant. "
            "Answer questions about Northwind's outdoor-gear shop clearly and concisely. "
            "Never give personalised safety advice."
        ),
    },
    {"role": "user", "content": "What delivery options does Northwind offer?"},
]

with propagate_attributes(tags=["02-trace-openai-call"]):
    run_traced_chat(messages)
langfuse.flush()
