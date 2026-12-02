"""03_custom_callback.py — A custom LangChain callback for compliance scoring.

Scenario
--------
The Northwind Outfitters compliance team wants two extra scores attached to every
support chain run:
  - `response_length_ok`  — was the response within the 2-4 sentence target?
  - `no_personal_safety_advice` — did the response avoid giving direct advice?

They don't want to modify the chain itself.  We implement a custom
LangChain callback handler that intercepts the LLM's output and scores
it in Langfuse automatically after every chain run.

Concept: custom BaseCallbackHandler
--------------------------------------
LangChain's BaseCallbackHandler defines hooks you can override:
  - `on_llm_end`    — called after every LLM response
  - `on_chain_end`  — called after the full chain completes
  - `on_tool_end`   — called after a tool returns

Implementing these hooks lets you attach side-effects (scoring, logging,
alerting) to any chain without touching the chain's own code.

Concept: composing with LangfuseCallbackHandler
-------------------------------------------------
Our custom handler *wraps* the official `LangfuseCallbackHandler`.  We
call the official handler's methods first so Langfuse still captures the
full trace, then add our compliance scores on top using `create_score()`.

This composition pattern is cleaner than re-implementing Langfuse tracing
from scratch in a custom handler.

Run
---
    uv sync
    cp .env.example .env  # needs LANGFUSE_* and AZURE_OPENAI_* keys
    uv run python 03_custom_callback.py
"""

import os
import re
from typing import Any
from urllib.parse import urlparse
from uuid import UUID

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


from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langfuse import get_client
from langfuse.langchain import CallbackHandler as LangfuseCallbackHandler
from langfuse.types import TraceContext

langfuse = get_client()


# ---------------------------------------------------------------------------
# Compliance scoring helpers.
# ---------------------------------------------------------------------------
ADVICE_PHRASES = [
    "you should",
    "i recommend",
    "i suggest",
    "you must",
    "you need to",
    "best option for you",
    "i advise",
]


def score_response_length(text: str) -> float:
    """Return 1.0 if the response is 2-4 sentences, 0.0 otherwise."""
    sentences = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
    return 1.0 if 2 <= len(sentences) <= 5 else 0.0


def score_no_personal_safety_advice(text: str) -> float:
    """Return 1.0 if no direct advice phrases detected, else 0.0."""
    text_lower = text.lower()
    for phrase in ADVICE_PHRASES:
        if phrase in text_lower:
            return 0.0
    return 1.0


# ---------------------------------------------------------------------------
# Custom callback handler.
# ---------------------------------------------------------------------------
class NorthwindComplianceCallback(BaseCallbackHandler):
    """Extends LangChain callbacks to add Northwind compliance scoring.

    Every LLM response is evaluated for:
      1. Length compliance (concise responses expected)
      2. Absence of direct safety advice phrases

    Scores are attached to the Langfuse trace automatically.
    """

    def __init__(self) -> None:
        super().__init__()
        # Wrap the official handler so Langfuse tracing still works normally.
        self.langfuse_handler = LangfuseCallbackHandler(
            trace_context=TraceContext(
                tags=["09-langchain-integration"],
            )
        )

    # ------------------------------------------------------------------
    # Forward all standard events to the official LangfuseCallbackHandler.
    # ------------------------------------------------------------------

    def on_chain_start(self, serialized: dict, inputs: dict, **kwargs: Any) -> None:
        self.langfuse_handler.on_chain_start(serialized, inputs, **kwargs)

    def on_chain_end(self, outputs: dict, **kwargs: Any) -> None:
        self.langfuse_handler.on_chain_end(outputs, **kwargs)

    def on_llm_start(self, serialized: dict, prompts: list, **kwargs: Any) -> None:
        self.langfuse_handler.on_llm_start(serialized, prompts, **kwargs)

    def on_chat_model_start(
        self, serialized: dict, messages: list, **kwargs: Any
    ) -> None:
        if hasattr(self.langfuse_handler, "on_chat_model_start"):
            self.langfuse_handler.on_chat_model_start(serialized, messages, **kwargs)

    def on_llm_end(self, response: LLMResult, *, run_id: UUID, **kwargs: Any) -> None:
        """After the LLM responds, score the output and send to Langfuse."""
        self.langfuse_handler.on_llm_end(response, run_id=run_id, **kwargs)

        # Extract the text response.
        try:
            text = response.generations[0][0].text
        except (IndexError, AttributeError):
            return

        # ------------------------------------------------------------------
        # Score 1: response length compliance.
        # ------------------------------------------------------------------
        length_score = score_response_length(text)
        langfuse.create_score(
            name="response_length_ok",
            value=length_score,
            data_type="BOOLEAN",
            comment=f"Sentence count: {len([s for s in text.split('.') if s.strip()])}",
        )

        # ------------------------------------------------------------------
        # Score 2: no direct safety advice.
        # ------------------------------------------------------------------
        advice_score = score_no_personal_safety_advice(text)
        langfuse.create_score(
            name="no_personal_safety_advice",
            value=advice_score,
            data_type="BOOLEAN",
            comment="Advice phrase detected" if advice_score == 0.0 else "Clean",
        )

        status = "OK" if advice_score == 1.0 else "ADVICE DETECTED"
        print(f"  Compliance scores — length_ok={length_score}  advice={status}")

    def flush(self) -> None:
        get_client().flush()


def main() -> None:
    compliance_handler = NorthwindComplianceCallback()

    model = ChatOpenAI(
        model=os.getenv("AZURE_OPENAI_MODEL", "gpt-4o"),
        openai_api_key=require_env("AZURE_OPENAI_API_KEY"),
        openai_api_base=_azure_base_url(),
        temperature=0.2,
    )

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are Flo, a Northwind Outfitters support assistant. Be accurate and concise. "
                "Do not give personalised safety advice.",
            ),
            ("human", "{question}"),
        ]
    )

    chain = prompt | model

    questions = [
        "What is the difference between Standard Delivery and a Made-to-Order item?",
        "How does the Returns Promise work at Northwind?",
    ]

    for q in questions:
        print(f"\nQ: {q}")
        result = chain.invoke(
            {"question": q},
            config={"callbacks": [compliance_handler]},
        )
        print(f"A: {result.content}")

    compliance_handler.flush()
    print("\nAll traces sent with compliance scores attached.")
    print("In Langfuse, open a trace and check the Scores tab to see")
    print("response_length_ok and no_personal_safety_advice scores.")


if __name__ == "__main__":
    main()
