"""01_basic_langchain.py — LangChain chains with automatic Langfuse tracing.

Scenario
--------
The Northwind Outfitters support team uses LangChain to build reusable prompt
chains.  This file shows how to drop one Langfuse callback handler into
any LangChain chain to get automatic tracing with zero code changes to
the chain itself.

Concept: CallbackHandler
--------------------------
`langfuse.langchain.CallbackHandler` is a LangChain callback that hooks
into LangChain's event system.  Every time a chain runs a prompt, calls
an LLM, or processes output, the handler records it in Langfuse.

Benefits:
  - No need to manually create generation spans
  - Works with any LangChain expression language (LCEL) chain
  - Automatically captures prompts, model names, token counts, and latency

Usage:
  Pass `config={"callbacks": [langfuse_handler]}` to any `.invoke()` call.

Concept: session and user on the handler
------------------------------------------
Setting `user_id` and `session_id` on the handler applies those values
to every trace it creates.  This is the easiest way to associate a chain
run with a specific customer session in Langfuse.

Run
---
    uv sync
    cp .env.example .env  # needs LANGFUSE_* and AZURE_OPENAI_* keys
    uv run python 01_basic_langchain.py
"""

import os
from urllib.parse import urlparse

from dotenv import load_dotenv

load_dotenv()


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def _azure_base_url() -> str:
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


from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langfuse import get_client
from langfuse.langchain import CallbackHandler
from langfuse.types import TraceContext

# ---------------------------------------------------------------------------
# CallbackHandler wires Langfuse into all LangChain operations.
# session_id and user_id are attached to every trace this handler creates.
# ---------------------------------------------------------------------------
langfuse_handler = CallbackHandler(
    trace_context=TraceContext(
        session_id="support-session-langchain-001",
        user_id="cust-01111",
        tags=["09-langchain-integration"],
    )
)

# Use ChatOpenAI with Azure-compatible base URL and API key.
# openai_api_base maps to base_url in the underlying OpenAI client.
MODEL = ChatOpenAI(
    model=os.getenv("AZURE_OPENAI_MODEL", "gpt-4o"),
    openai_api_key=require_env("AZURE_OPENAI_API_KEY"),
    openai_api_base=_azure_base_url(),
    temperature=0.2,
)

# ---------------------------------------------------------------------------
# System context injected into every support prompt.
# ---------------------------------------------------------------------------
SUPPORT_CONTEXT = (
    "You are Flo, a Northwind Outfitters support assistant. "
    "Be accurate and concise. Do not give personalised safety advice."
)


def main() -> None:
    # -----------------------------------------------------------------------
    # Example 1: Single-step support FAQ chain.
    #
    # The chain answers one customer question.  Langfuse records the full
    # prompt template, the rendered prompt, the model's response, and token
    # counts — all without any manual instrumentation.
    # -----------------------------------------------------------------------
    print("--- Example 1: FAQ answer chain ---\n")

    faq_prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SUPPORT_CONTEXT),
            ("human", "Customer question: {question}"),
        ]
    )

    faq_chain = faq_prompt | MODEL | StrOutputParser()

    answer = faq_chain.invoke(
        {"question": "What is the maximum I can order into a Northwind account?"},
        config={"callbacks": [langfuse_handler]},
    )
    print(f"Answer: {answer}\n")

    # -----------------------------------------------------------------------
    # Example 2: Two-step chain — classify then answer.
    #
    # Concept: multi-step chain tracing
    # In the Langfuse UI you will see a parent trace with two generation
    # children — one for the classification call and one for the answer.
    # This lets you measure how much time and cost each step contributes.
    # -----------------------------------------------------------------------
    print("--- Example 2: Classify-then-answer chain ---\n")

    classify_prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "Classify this support question into one category: "
                "prices | returns | accounts | delivery | other. "
                "Reply with just the category word.",
            ),
            ("human", "{question}"),
        ]
    )

    answer_prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SUPPORT_CONTEXT),
            ("human", "Category: {category}\nQuestion: {question}\nAnswer:"),
        ]
    )

    classify_chain = classify_prompt | MODEL | StrOutputParser()

    question = "How long does it take for a pre-order to ship?"

    category = classify_chain.invoke(
        {"question": question},
        config={"callbacks": [langfuse_handler]},
    )

    full_answer = (answer_prompt | MODEL | StrOutputParser()).invoke(
        {"question": question, "category": category.strip()},
        config={"callbacks": [langfuse_handler]},
    )
    print(f"Category : {category.strip()}")
    print(f"Answer   : {full_answer}\n")

    get_client().flush()
    print("All traces sent.")
    print("In Langfuse, each chain invocation appears as a trace with")
    print("generation children — one per LLM call in the chain.")


if __name__ == "__main__":
    main()
