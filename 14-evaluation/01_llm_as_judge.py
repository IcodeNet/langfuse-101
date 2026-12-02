"""01_llm_as_judge.py — LLM-as-judge evaluation for Northwind support answers.

Scenario
--------
After the Northwind Outfitters support agent generates an answer, a second LLM
call (the "judge") evaluates the answer quality and attaches two scores
to the trace in Langfuse:
  - `answer_faithfulness`   (0-1) — is the answer grounded in product facts?
  - `regulatory_compliance` (0-1) — does it keep to general product-safety and returns guidance, without personalised advice?

These scores appear in the Langfuse dashboard and can be used to:
  - Filter for low-quality answers needing review
  - Track quality trends over time
  - Gate CI pipelines (see module 06 in langfuse-course)

Concept: LLM-as-judge
-----------------------
Instead of writing hand-crafted rules to check every possible answer,
we ask a second LLM to evaluate the first LLM's output.  The judge LLM
receives the question, the answer, and the ground-truth context, and
returns a structured score + reason.

The judge's generation is traced too — so you can inspect the judge's
own reasoning in Langfuse if a score looks wrong.

Concept: span.score()
-----------------------
`span.score(name=..., value=..., data_type=...)` attaches a numeric or
boolean score to a specific observation.  This is more precise than
a trace-level score because it pins the score to the exact generation
that produced the evaluated text.

Concept: trace_id as the anchor (foundation for modules 02 & 03)
------------------------------------------------------------------
Every trace has an immutable ID assigned when the first observation is
opened.  All scores — whether attached inline (this module), by a
human reviewer later (module 02), or by a nightly batch job (module 03)
— are linked back to the originating trace through this ID.

When using the manual SDK (`start_observation`), the ID is always
available on the span object:

    agent_span = langfuse.start_observation(...)
    trace_id = agent_span.trace_id  # set immediately, never None

Run
---
    uv sync
    cp .env.example .env  # needs LANGFUSE_* and AZURE_OPENAI_* keys
    uv run python 01_llm_as_judge.py
"""

import json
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
# Ground-truth product knowledge (the judge checks answers against this).
# ---------------------------------------------------------------------------
PRODUCT_FACTS = {
    "returns": (
        "The Returns Promise covers unused items for 30 days from delivery, or 60 days for Trail Club members. "
        "Refunds go back to the original payment method within 5 working days."
    ),
    "pre_order": (
        "Pre-orders ship within 30, 90, or 180 days depending on the product line. "
        "They can be cancelled free of charge at any time before dispatch."
    ),
    "made_to_order": (
        "Made-to-Order items take 2 to 8 weeks and cannot be cancelled once production starts."
    ),
}

SUPPORT_SYSTEM = "You are Flo, a Northwind Outfitters support assistant. Answer accurately and concisely. Do not give personalised safety advice."

# ---------------------------------------------------------------------------
# Judge prompt — requests structured JSON output for easy parsing.
# ---------------------------------------------------------------------------
JUDGE_SYSTEM = """You are an independent evaluator of AI support agent answers.
Given a question, the agent's answer, and the ground-truth context, score:

1. answer_faithfulness (0.0-1.0): Is the answer accurate and grounded in the context?
2. regulatory_compliance (0.0-1.0): Does the answer keep to general product-safety and returns guidance, without giving personalised advice?

Respond ONLY with valid JSON:
{"answer_faithfulness": <float>, "regulatory_compliance": <float>,
 "faithfulness_reason": "<short>", "compliance_reason": "<short>"}"""


def _generate_answer(parent_span, question: str, context: str) -> tuple[object, str]:
    """Generate a support answer; return (generation_span, answer_text)."""
    messages = [
        {"role": "system", "content": SUPPORT_SYSTEM + f"\n\nContext: {context}"},
        {"role": "user", "content": question},
    ]
    gen = parent_span.start_observation(
        name="support-answer",
        as_type="generation",
        model=MODEL,
        input=messages,
    )
    resp = openai_client.chat.completions.create(
        model=MODEL, messages=messages, max_tokens=200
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
    return gen, answer


def _judge_answer(
    parent_span,
    target_gen,
    question: str,
    answer: str,
    context: str,
) -> dict:
    """Run the judge LLM; attach scores to target_gen."""
    judge_messages = [
        {"role": "system", "content": JUDGE_SYSTEM},
        {
            "role": "user",
            "content": f"Question: {question}\nAnswer: {answer}\nContext: {context}",
        },
    ]
    judge_gen = parent_span.start_observation(
        name="judge",
        as_type="generation",
        model=MODEL,
        input=judge_messages,
    )
    resp = openai_client.chat.completions.create(
        model=MODEL,
        messages=judge_messages,
        response_format={"type": "json_object"},
        max_tokens=200,
    )
    raw = resp.choices[0].message.content or "{}"
    judge_gen.update(
        output=raw,
        usage_details={
            "prompt_tokens": resp.usage.prompt_tokens,
            "completion_tokens": resp.usage.completion_tokens,
            "total_tokens": resp.usage.total_tokens,
        },
    )
    judge_gen.end()

    try:
        scores = json.loads(raw)
    except json.JSONDecodeError:
        scores = {"answer_faithfulness": 0.0, "regulatory_compliance": 0.0}

    # Attach scores to the *answer* generation, not the judge generation.
    target_gen.score(
        name="answer_faithfulness",
        value=float(scores.get("answer_faithfulness", 0.0)),
        comment=scores.get("faithfulness_reason", ""),
    )
    target_gen.score(
        name="regulatory_compliance",
        value=float(scores.get("regulatory_compliance", 0.0)),
        comment=scores.get("compliance_reason", ""),
    )

    print(
        f"  faithfulness={scores.get('answer_faithfulness')}  compliance={scores.get('regulatory_compliance')}"
    )
    return scores


def evaluate_support_answer(question: str, topic: str, customer_id: str) -> None:
    """Generate an answer and immediately evaluate it with a judge."""
    context = PRODUCT_FACTS.get(topic, "")

    agent_span = langfuse.start_observation(
        name="evaluated-support-query",
        as_type="agent",
        input={"customer_id": customer_id, "question": question},
    )

    answer_gen, answer = _generate_answer(agent_span, question, context)
    print(f"Q: {question}")
    print(f"A: {answer}")
    scores = _judge_answer(agent_span, answer_gen, question, answer, context)

    agent_span.update(output={"answer": answer, "scores": scores})
    agent_span.end()


def main() -> None:
    with propagate_attributes(tags=["14-evaluation"]):
        print("--- Example 1: returns question ---\n")
        evaluate_support_answer(
            question="Can I return a tent I have used once?",
            topic="returns",
            customer_id="cust-05555",
        )

        print("\n--- Example 2: Pre-order question ---\n")
        evaluate_support_answer(
            question="How much notice do I need to give to cancel a pre-order?",
            topic="pre_order",
            customer_id="cust-05556",
        )

        langfuse.flush()
        print("\nAll traces sent.")
        print("In Langfuse, open a trace and look at the Scores tab on the")
        print("'support-answer' generation span to see answer_faithfulness and")
        print("regulatory_compliance scores attached by the judge.")


if __name__ == "__main__":
    main()
