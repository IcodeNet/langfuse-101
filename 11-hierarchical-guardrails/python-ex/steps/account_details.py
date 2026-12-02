"""Step 2: parameterised follow-up about the first account from step 1.

This answer can concern a specific account, so it is treated as potentially
sensitive: we buffer the whole response and run the guardrail BEFORE showing
anything. Streaming live here would be unsafe — if the model leaked another
customer's data, retracting it after the tokens appeared would be too late.
"""

from typing import cast

from openai.types.chat import ChatCompletionMessageParam

from config import model_name
from northwind import NORTHWIND_ACCOUNTS
from guardrail import review_content
from judge import judge_answer
from prompts import get_account_details_prompt
from utils import stream_completion


# Narrative names so the Langfuse tree reads like a story.
SPAN_NAME = "Step 2 · Tell the customer more about the first account"
GEN_NAME = "Step 2.1 · Explain the first account"
GUARDRAIL_NAME = "Step 2.2 · Guardrail check before showing"
JUDGE_GEN_NAME = "Step 2.3 · Grade the explanation"

WITHHELD_MESSAGE = (
    "[Withheld: the response was blocked by the content guardrail before it "
    "could be shown.]"
)


def _account_summary(first_account: str) -> str:
    for account in NORTHWIND_ACCOUNTS:
        if account["name"] == first_account:
            return account["summary"]
    return ""


def account_details(
    agent_span, first_account: str, block_scenario: bool = False
) -> str:
    reasoning_span = agent_span.start_observation(
        name=SPAN_NAME,
        as_type="span",
        metadata={"account": first_account, "block_scenario": block_scenario},
    )

    # The prompt is managed in Langfuse. When block_scenario is True we fetch
    # the 'guardrail-demo' version that tries to leak other customers' data.
    lf_prompt = get_account_details_prompt(block=block_scenario)
    messages = cast(
        list[ChatCompletionMessageParam],
        lf_prompt.compile(first_account=first_account),
    )

    # Buffer-then-gate: collect the whole answer WITHOUT showing it (echo=False),
    # so nothing reaches the customer until the guardrail has approved it.
    details, usage = stream_completion(messages, echo=False)

    generation = reasoning_span.start_observation(
        name=GEN_NAME,
        as_type="generation",
        model=model_name,
        prompt=lf_prompt,
        input=messages,
    )
    generation.update(output=details, usage_details=usage)
    generation.end()

    allowed, _ = review_content(reasoning_span, GUARDRAIL_NAME, details)

    print(f"--- Step 2: details for '{first_account}' ---")
    if allowed:
        surfaced = details
    else:
        generation.update(level="ERROR", status_message="blocked by guardrail")
        surfaced = WITHHELD_MESSAGE
    print(surfaced)

    # LLM-as-judge grades the answer against the known account summary.
    question = next(
        (str(m.get("content", "")) for m in messages if m.get("role") == "user"),
        "",
    )
    judge_answer(
        reasoning_span,
        generation,
        JUDGE_GEN_NAME,
        question=question,
        answer=surfaced,
        context=_account_summary(first_account),
    )

    reasoning_span.update(output=surfaced)
    reasoning_span.end()

    return surfaced
