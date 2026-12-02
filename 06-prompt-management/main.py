import os
from urllib.parse import urlparse
from typing import Any, Sequence, cast

from langfuse import Langfuse, propagate_attributes
from langfuse.api import NotFoundError
from openai import AuthenticationError, OpenAI
from openai.types.chat import ChatCompletionMessageParam
from dotenv import load_dotenv


load_dotenv()

GENERATION_NAME = "06-prompt-management-generation-flo-support"
PROMPT_NAME = "06-prompt-management-flo-account-types"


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


def get_or_create_prompt():
    """Fetch the managed prompt from Langfuse, creating it on first run.

    WHY store prompts in Langfuse (not hardcoded in code)?
    -------------------------------------------------------
    Hardcoding a prompt means every wording change requires a code edit,
    a review, and a deployment.  A managed prompt lives in Langfuse so
    a product manager or domain expert can iterate on the wording in the
    UI — with full version history — while the code fetches whichever
    version is tagged 'production'.  Zero redeployment for prompt changes.
    """
    try:
        return langfuse.get_prompt(PROMPT_NAME, type="chat")
    except NotFoundError:
        langfuse.create_prompt(
            name=PROMPT_NAME,
            type="chat",
            prompt=[
                {
                    "role": "system",
                    "content": (
                        "You are Flo, a Northwind Outfitters support assistant. "
                        "Answer questions about Northwind's outdoor-gear shop clearly and concisely. "
                        "Never give personalised safety advice."
                    ),
                },
                {
                    "role": "user",
                    "content": "What delivery options does Northwind offer?",
                },
            ],
            labels=["production"],
        )
        return langfuse.get_prompt(PROMPT_NAME, type="chat")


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


def summarize_messages(messages: Sequence[dict[str, Any]]) -> str:
    return "\n".join(f"{message['role']}: {message['content']}" for message in messages)


def run_traced_chat(messages: list[ChatCompletionMessageParam], lf_prompt=None) -> None:
    input_summary = summarize_messages(cast(list[dict[str, Any]], messages))

    span = langfuse.start_observation(
        name="06-prompt-management-llm-call",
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
    token_usage = (
        response.usage.model_dump(
            include={
                "prompt_tokens",
                "completion_tokens",
                "total_tokens",
            }
        )
        if response.usage is not None
        else {}
    )

    print(f"Messages:\n{input_summary}")
    print(f"Output: {model_output}")
    print(f"Finish reason: {finish_reason}")
    print(f"Token usage: {token_usage}")

    generation = span.start_observation(
        name=GENERATION_NAME,
        as_type="generation",
        model=model_name,
        # WHY pass prompt=lf_prompt?
        # This links the generation to the specific prompt version that
        # produced it.  In Langfuse you can then filter "all traces that
        # used v3 of this prompt" — essential for A/B testing prompt
        # versions and measuring the quality impact of each change.
        prompt=lf_prompt,
        input=messages,
    )

    generation.update(
        output=model_output,
        usage_details=token_usage,
        level="DEFAULT" if finish_reason == "stop" else "WARNING",
        status_message=finish_reason,
        metadata={
            "finish_reason": finish_reason,
        },
    )
    generation.end()
    span.end()


# Fetch (or create) the managed prompt from Langfuse
lf_prompt = get_or_create_prompt()
messages = cast(list[ChatCompletionMessageParam], lf_prompt.compile())

with propagate_attributes(tags=["06-prompt-management"]):
    run_traced_chat(messages, lf_prompt=lf_prompt)
langfuse.flush()
