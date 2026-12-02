"""Step 1: discover which accounts northwind.example offers, using the web tool.

Traced as a child span containing two generations (the tool decision and the
final answer) with the tool execution nested in between, plus a judge.
"""

import json
from typing import cast

from openai.types.chat import ChatCompletionMessageParam

from config import client, model_name
from northwind import NORTHWIND_TOOLS, search_northwind_web
from guardrail import review_content
from judge import judge_answer
from utils import stream_completion, usage_dict


# Narrative names so the Langfuse tree reads like a story.
SPAN_NAME = "Step 1 · Find out which accounts Northwind offers"
DECISION_GEN_NAME = "Step 1.1 · Decide to search the web"
TOOL_NAME = "Step 1.2 · Search northwind.example"
ANSWER_GEN_NAME = "Step 1.3 · Summarise the accounts for the customer"
GUARDRAIL_NAME = "Step 1.4 · Guardrail check the summary"
JUDGE_GEN_NAME = "Step 1.5 · Grade the summary"


def discover_accounts(agent_span) -> str:
    reasoning_span = agent_span.start_observation(
        name=SPAN_NAME,
        as_type="span",
    )

    prompt_1 = "What accounts does northwind.example offer? Use the web search tool."
    messages: list[ChatCompletionMessageParam] = [{"role": "user", "content": prompt_1}]

    # 1a. Let the model decide whether to call the web search tool.
    decision = client.chat.completions.create(
        model=model_name,
        messages=messages,
        tools=NORTHWIND_TOOLS,
        tool_choice="auto",
    )
    decision_message = decision.choices[0].message

    decision_gen = reasoning_span.start_observation(
        name=DECISION_GEN_NAME,
        as_type="generation",
        model=model_name,
        input=messages,
    )
    decision_gen.update(
        output=decision_message.model_dump(),
        usage_details=usage_dict(decision),
    )
    decision_gen.end()

    # 1b. Execute any tool calls the model requested, tracing each one.
    messages.append(cast(ChatCompletionMessageParam, decision_message.model_dump()))
    tool_context_parts: list[str] = []
    for tool_call in decision_message.tool_calls or []:
        if tool_call.type != "function":
            continue
        args = json.loads(tool_call.function.arguments or "{}")

        tool_obs = reasoning_span.start_observation(
            name=TOOL_NAME,
            as_type="tool",
            input=args,
        )
        tool_result = search_northwind_web(**args)
        tool_obs.update(output=tool_result)
        tool_obs.end()

        tool_context_parts.append(tool_result)
        messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": tool_result,
            }
        )

    tool_context = "\n\n".join(tool_context_parts)

    # 1c. Stream the summary live — this is generic product info, so showing
    # tokens as they arrive is safe and gives the customer perceived speed.
    print("--- Step 1: streaming the accounts summary ---")
    accounts_answer, usage = stream_completion(messages, echo=True)

    answer_gen = reasoning_span.start_observation(
        name=ANSWER_GEN_NAME,
        as_type="generation",
        model=model_name,
        input=messages,
    )
    answer_gen.update(output=accounts_answer, usage_details=usage)
    answer_gen.end()

    # 1d. Guardrail check (the summary is generic, so it should pass).
    allowed, _ = review_content(reasoning_span, GUARDRAIL_NAME, accounts_answer)
    if not allowed:
        answer_gen.update(level="ERROR", status_message="blocked by guardrail")
        accounts_answer = "[Summary withheld by the content guardrail.]"

    # 1e. LLM-as-judge grades faithfulness to the retrieved tool context.
    judge_answer(
        reasoning_span,
        answer_gen,
        JUDGE_GEN_NAME,
        question=prompt_1,
        answer=accounts_answer,
        context=tool_context,
    )

    reasoning_span.update(output=accounts_answer)
    reasoning_span.end()

    return accounts_answer
