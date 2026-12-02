import os
from urllib.parse import urlparse
from typing import Any, Sequence, cast

from langfuse import Langfuse, propagate_attributes
from langfuse.api import NotFoundError, ScoreDataType
from openai import AuthenticationError, OpenAI
from openai.types.chat import ChatCompletionMessageParam
from dotenv import load_dotenv


load_dotenv()

GENERATION_NAME = "12-evaluations-scores-generation-flo-support"
PROMPT_NAME = "12-evaluations-scores-flo-support"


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
    """Fetch the managed prompt from Langfuse, creating it on first run."""
    try:
        # Fetch the prompt by label — labels are deployment targets.
        # A label is a named pointer (like 'production', 'staging', 'canary')
        # that you assign to a specific version in the Langfuse UI.
        # Fetching by label means you can promote a new version simply by
        # re-labeling it in Langfuse — no code change or redeployment needed.
        return langfuse.get_prompt(PROMPT_NAME, type="chat", label="production")

        # Other deployment target examples:
        # langfuse.get_prompt(PROMPT_NAME, type="chat", label="staging")
        # langfuse.get_prompt(PROMPT_NAME, type="chat", label="canary")

        # Fetching by version number is usually NOT recommended:
        # it hard-codes a specific version in your code, so rolling out
        # a new prompt version requires a code change + redeployment.
        # langfuse.get_prompt(PROMPT_NAME, type="chat", version=1)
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
                # {{order_type}} is a template variable — it is a placeholder
                # compiled at runtime so the prompt text stays generic in
                # Langfuse and the actual value is injected by the application.
                {
                    "role": "user",
                    "content": "Can I cancel a {{order_type}} order after I place it?",
                },
            ],
            labels=["production"],
        )
        return langfuse.get_prompt(PROMPT_NAME, type="chat", label="production")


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


def llm_judge(question: str, answer: str) -> float:
    """Use the model itself to evaluate whether the answer is correct.

    Sends a lightweight prompt to the same model asking it to reply with
    only 'correct' or 'incorrect', then maps that to 1.0 / 0.0.
    """
    verdict = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": "Reply with only 'correct' or 'incorrect'."},
            {"role": "user", "content": f"Q: {question}\nA: {answer}"},
        ],
    )
    text = verdict.choices[0].message.content or ""
    return 1.0 if "correct" in text.lower() else 0.0


def run_traced_chat(messages: list[ChatCompletionMessageParam], lf_prompt=None) -> None:
    input_summary = summarize_messages(cast(list[dict[str, Any]], messages))

    span = langfuse.start_observation(
        name="12-evaluations-scores-llm-call",
        as_type="span",
    )

    span.update(
        metadata={"env": "local Development", "user": os.getenv("USER", "unknown")}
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

    model_output = response.choices[0].message.content or ""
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
            "response_length": len(model_output),
        },
    )

    # --- score() parameter reference ---
    #
    # Minimal numeric score — just a name and a float value:
    #   generation.score(name="completion_quality", value=0.95)
    #
    # Explicit data_type (NUMERIC or BOOLEAN):
    #   generation.score(name="is_correct", value=1.0, data_type=ScoreDataType.BOOLEAN)
    #   generation.score(name="relevance",  value=0.8, data_type=ScoreDataType.NUMERIC)
    #
    # Human-readable comment explaining the score:
    #   generation.score(name="completion_quality", value=0.9,
    #                    comment="Response was accurate and well-structured")
    #
    # score_id — supply a stable UUID so re-runs overwrite rather than duplicate:
    #   import uuid
    #   generation.score(name="completion_quality", value=1.0,
    #                    score_id=str(uuid.uuid4()))
    #
    # config_id — link to a score config defined in the Langfuse UI for
    # consistent scoring criteria across evaluations:
    #   generation.score(name="completion_quality", value=1.0,
    #                    config_id="sc_abc123")
    #
    # timestamp — backfill scores or align with the event that triggered them:
    #   from datetime import datetime, timezone
    #   generation.score(name="completion_quality", value=1.0,
    #                    timestamp=datetime.now(timezone.utc))
    #
    # All parameters together:
    #   generation.score(
    #       name="completion_quality",
    #       value=1.0,
    #       data_type=ScoreDataType.NUMERIC,
    #       comment="Finished normally with full output",
    #       score_id="fixed-uuid-or-generated",
    #       config_id="sc_abc123",
    #       timestamp=datetime.now(timezone.utc),
    #       metadata={"finish_reason": finish_reason, "response_length": len(model_output)},
    #   )
    # WHY call generation.score() (not langfuse.create_score())?
    # generation.score() pins the score to this exact generation span, not
    # just the trace.  That precision matters when a single trace contains
    # multiple LLM calls — you can compare scores across calls side-by-side
    # rather than having one aggregate score per trace.
    generation.score(
        name="completion_quality",
        value=1.0 if finish_reason == "stop" else 0.0,
        comment="completed normally"
        if finish_reason == "stop"
        else f"unexpected finish: {finish_reason}",
        metadata={
            "finish_reason": finish_reason,
            "response_length": len(model_output),
        },
    )

    # LLM-as-judge: extract the user question from the compiled messages and
    # ask the model to evaluate its own answer.
    user_message = next(
        (
            str(m["content"])
            for m in cast(list[dict[str, Any]], messages)
            if m["role"] == "user"
        ),
        "",
    )
    judge_score = llm_judge(user_message, model_output)
    generation.score(
        name="correctness",
        value=judge_score,
        data_type=ScoreDataType.BOOLEAN,
        comment="correct" if judge_score == 1.0 else "incorrect",
        metadata={
            "user_question": user_message,
            "model_answer": model_output,
        },
    )

    generation.end()
    span.end()


# Fetch (or create) the managed prompt from Langfuse
lf_prompt = get_or_create_prompt()
# Compile replaces {{order_type}} with the runtime value.
# Changing which product line or order type to ask about only requires updating this argument,
# while changing the prompt wording only requires editing it in Langfuse.
messages = cast(
    list[ChatCompletionMessageParam], lf_prompt.compile(order_type="Made-to-Order")
)

with propagate_attributes(tags=["12-evaluations-scores"]):
    run_traced_chat(messages, lf_prompt=lf_prompt)
langfuse.flush()
