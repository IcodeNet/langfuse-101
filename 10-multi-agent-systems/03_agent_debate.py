"""03_agent_debate.py — Two agents debate the best buying option.

Scenario
--------
A Northwind Outfitters customer asks:
"Should I buy the in-stock tent with Standard Delivery now, or order a
Made-to-Order expedition tent that takes six weeks?"

Two agents take opposing positions:
  - FlexibilityAdvocate  — argues for the in-stock tent (speed, easy returns)
  - CustomFitAdvocate    — argues for Made-to-Order (exact spec)

After two rounds of debate a neutral Judge agent scores both arguments
and recommends the approach that best balances the customer's needs.

Concept: agent debate pattern
-------------------------------
Having agents argue opposing sides surfaces trade-offs that a single
agent might smooth over.  Recording every round in Langfuse means you
can audit the reasoning process: what points did each agent raise, and
why did the judge decide the way it did?

Concept: per-round generation spans
--------------------------------------
Each debate round creates two sibling generation spans under a shared
round span.  This groups the exchange visually in the Langfuse UI and
makes it easy to see how each agent's argument evolved across rounds.

Run
---
    uv sync
    cp .env.example .env  # needs LANGFUSE_* and AZURE_OPENAI_* keys
    uv run python 03_agent_debate.py
"""

import os
from typing import Any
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


def _argue(parent_span: Any, agent_name: str, system: str, user: str) -> str:
    """Make one argument and record it as a generation under parent_span."""
    gen = parent_span.start_observation(
        name=agent_name,
        as_type="generation",
        model=MODEL,
        input=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    resp = openai_client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        max_tokens=150,
    )
    argument = resp.choices[0].message.content or ""
    gen.update(
        output=argument,
        usage_details={
            "prompt_tokens": resp.usage.prompt_tokens,
            "completion_tokens": resp.usage.completion_tokens,
            "total_tokens": resp.usage.total_tokens,
        },
    )
    gen.end()
    print(f"  [{agent_name}]: {argument[:120]}...")
    return argument


def run_debate(customer_query: str, customer_id: str, rounds: int = 2) -> str:
    """Run a multi-round debate between two agents, then call a judge.

    Trace tree:
        [agent] buying-options-debate
          └── [span] round-1
                └── [generation] flexibility-advocate (round 1)
                └── [generation] custom-fit-advocate       (round 1)
          └── [span] round-2
                └── [generation] flexibility-advocate (round 2)
                └── [generation] custom-fit-advocate       (round 2)
          └── [generation] judge
    """
    debate_span = langfuse.start_observation(
        name="buying-options-debate",
        as_type="agent",
        input={"customer_id": customer_id, "question": customer_query},
        metadata={"rounds": rounds},
    )

    flex_args: list[str] = []
    custom_args: list[str] = []

    FLEX_SYSTEM = (
        "You are the FlexibilityAdvocate in a buying-options debate. "
        "Argue strongly that the in-stock tent with Standard Delivery is better for the customer "
        "because it arrives this week and can be returned within 30 days. Be concise (2-3 sentences)."
    )
    CUSTOM_SYSTEM = (
        "You are the CustomFitAdvocate in a buying-options debate. "
        "Argue strongly that the Made-to-Order tent is better because it is built "
        "to the customer's exact spec. Be concise (2-3 sentences)."
    )

    for r in range(1, rounds + 1):
        round_span = debate_span.start_observation(
            name=f"round-{r}",
            as_type="span",
            input={"round": r},
        )

        context = ""
        if flex_args:
            context = (
                f"\nPrevious Flexibility argument: {flex_args[-1]}"
                f"\nPrevious Custom-fit argument: {custom_args[-1]}"
                f"\nNow counter the opponent's latest point."
            )

        flex_prompt = f"Customer question: {customer_query}{context}"
        custom_prompt = f"Customer question: {customer_query}{context}"

        flex = _argue(round_span, "flexibility-advocate", FLEX_SYSTEM, flex_prompt)
        yld = _argue(round_span, "custom-fit-advocate", CUSTOM_SYSTEM, custom_prompt)

        flex_args.append(flex)
        custom_args.append(yld)

        round_span.update(output={"flex": flex, "custom_fit": yld})
        round_span.end()

    # ------------------------------------------------------------------
    # Judge: read both arguments and recommend a balanced approach.
    # ------------------------------------------------------------------
    judge_input = (
        f"Customer question: {customer_query}\n\n"
        f"Flexibility arguments:\n"
        + "\n".join(f"- {a}" for a in flex_args)
        + f"\n\nCustom-fit arguments:\n"
        + "\n".join(f"- {a}" for a in custom_args)
        + "\n\nAs a neutral Northwind Outfitters product expert, give a balanced summary. "
        "Do not give personalised safety advice."
    )
    judge_gen = debate_span.start_observation(
        name="judge",
        as_type="generation",
        model=MODEL,
        input=[{"role": "user", "content": judge_input}],
    )
    judge_resp = openai_client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": judge_input}],
        max_tokens=200,
    )
    verdict = judge_resp.choices[0].message.content or ""
    judge_gen.update(
        output=verdict,
        usage_details={
            "prompt_tokens": judge_resp.usage.prompt_tokens,
            "completion_tokens": judge_resp.usage.completion_tokens,
            "total_tokens": judge_resp.usage.total_tokens,
        },
    )
    judge_gen.end()

    debate_span.update(output={"verdict": verdict})
    debate_span.end()

    print(f"\nJudge verdict: {verdict}")
    return verdict


def main() -> None:
    with propagate_attributes(tags=["10-multi-agent-systems"]):
        print("--- Northwind Outfitters: buying options debate ---\n")
        run_debate(
            customer_query=(
                "Should I buy the in-stock tent with Standard Delivery now, or order a Made-to-Order expedition tent that takes six weeks?"
            ),
            customer_id="cust-04444",
            rounds=2,
        )

        langfuse.flush()
        print("\nTrace sent. In Langfuse, expand 'buying-options-debate' to see:")
        print("  round-1 and round-2 spans, each containing two agent arguments")
        print("  and the final judge generation with the balanced recommendation.")


if __name__ == "__main__":
    main()
