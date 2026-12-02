"""01_session_tracking.py — Customer session tracking across multiple questions.

Scenario
--------
A Northwind Outfitters customer logs into the support chat and asks three questions
in sequence during one session:
  1. "What does standard delivery cost?"
  2. "How do I open an account?"
  3. "What is the maximum I can order?"

All three traces are linked by the same `session_id` so the support team
can reconstruct the full conversation in Langfuse's Sessions view.

Concept: session_id and user_id
---------------------------------
- `session_id` groups multiple traces from one conversation or workflow.
  Use it to represent a chat session, a checkout flow, or an agent run
  that spans several API calls.
- `user_id` links traces to a specific customer. Combined with session_id,
  you can find all conversations for a given customer.

These are threaded through nested spans automatically when you use
`propagate_attributes()`, so you don't need to pass them to every call.

Concept: set_current_trace_io()
----------------------------------
After the root span is open you can call `langfuse.set_current_trace_io()`
to update the trace's top-level input/output at any point — useful when
you know the final output only at the end of the session.

Run
---
    uv sync
    cp .env.example .env  # needs LANGFUSE_* and AZURE_OPENAI_* keys
    uv run python 01_session_tracking.py
"""

import os
import uuid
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

SYSTEM_PROMPT = "You are Flo, a Northwind Outfitters support assistant. Answer accurately and concisely. Do not give personalised safety advice."


def handle_one_question(
    session_span,
    question: str,
    turn: int,
) -> str:
    """Handle a single question within an existing session span."""
    turn_span = session_span.start_observation(
        name=f"turn-{turn}",
        as_type="span",
        input={"question": question, "turn": turn},
    )

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    gen = turn_span.start_observation(
        name="answer-generation",
        as_type="generation",
        model=MODEL,
        input=messages,
    )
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

    turn_span.update(output={"answer": answer})
    turn_span.end()

    print(f"T{turn} Q: {question}")
    print(f"T{turn} A: {answer[:100]}...\n")
    return answer


def run_customer_session(customer_id: str, questions: list[str]) -> None:
    """Run a full customer support session; link all turns by session_id.

    All turn spans are children of the session agent span.
    The session_id and user_id are propagated to every child automatically.
    """
    # Generate a unique session ID for this conversation.
    session_id = f"session-{uuid.uuid4().hex[:8]}"

    session_span = langfuse.start_observation(
        name="customer-support-session",
        as_type="agent",
        input={
            "customer_id": customer_id,
            "session_id": session_id,
            "num_questions": len(questions),
        },
    )

    answers: list[str] = []

    # propagate_attributes() ensures session_id and user_id flow to all
    # child observations created inside this context manager.
    with propagate_attributes(
        session_id=session_id,
        user_id=customer_id,
        tags=["15-sessions-users-production"],
    ):
        for i, question in enumerate(questions, start=1):
            answer = handle_one_question(session_span, question, i)
            answers.append(answer)

    session_span.update(
        output={
            "questions_answered": len(answers),
            "session_id": session_id,
        }
    )
    session_span.end()

    print(f"Session {session_id} complete — {len(answers)} question(s) answered.")
    print("Find this session in Langfuse → Sessions using the session_id above.")


def main() -> None:
    run_customer_session(
        customer_id="cust-07777",
        questions=[
            "What does standard delivery cost right now?",
            "How do I open an account with Northwind?",
            "What is the maximum order limit per account?",
        ],
    )

    langfuse.flush()


if __name__ == "__main__":
    main()
