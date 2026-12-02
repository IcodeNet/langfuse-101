"""Agent orchestration: wire the story steps together under one root span."""

import os

from openai import AuthenticationError
from langfuse import propagate_attributes

from config import langfuse
from northwind import NORTHWIND_ACCOUNTS, extract_first_account
from steps.account_details import account_details
from steps.discover_accounts import discover_accounts


# Root span name — doubles as the trace name in the Langfuse UI.
TRACE_NAME = "python-ex · Customer asks what accounts Northwind offers"


def run_agent(block_scenario: bool = False) -> None:
    # propagate_attributes sets trace-level fields once so every child span is
    # filterable under the same lesson tag in Langfuse.
    with propagate_attributes(tags=["11-hierarchical-guardrails"]):
        # The root agent observation is the learner's map of the whole flow;
        # every tool, judge, and guardrail step is nested under it.
        agent_span = langfuse.start_observation(
            name=TRACE_NAME,
            as_type="agent",
            input="What accounts does northwind.example offer?",
        )
        agent_span.update(
            metadata={
                "env": "local Development",
                "user": os.getenv("USER", "unknown"),
                "block_scenario": block_scenario,
            }
        )

        try:
            accounts_answer = discover_accounts(agent_span)

            first_account = extract_first_account(accounts_answer)
            if first_account is None:
                first_account = NORTHWIND_ACCOUNTS[0]["name"]

            details = account_details(
                agent_span, first_account, block_scenario=block_scenario
            )

            agent_span.update(output=details)
        except AuthenticationError as exc:
            agent_span.update(level="ERROR", status_message=str(exc))
            raise RuntimeError(
                "Azure OpenAI authentication failed. Check AZURE_OPENAI_API_KEY, "
                "the Azure OpenAI resource endpoint in AZURE_OPENAI_BASE_URL, and that "
                "AZURE_OPENAI_MODEL is the deployment name for that resource, not just "
                "the base model family name."
            ) from exc
        finally:
            agent_span.end()
