"""02_langgraph_agent.py — LangGraph support agent with Langfuse observability.

Scenario
--------
The Northwind Outfitters support team builds a LangGraph agent that can:
  1. Classify a customer's question (delivery? accounts? returns? cancellations?)
  2. Look up the relevant product information using a tool
  3. Generate a final answer

We trace every graph node execution — state transitions, tool calls, and
LLM generations — through a single CallbackHandler.

Concept: LangGraph + Langfuse
------------------------------
LangGraph agents are state machines where nodes call LLMs and edges
control flow.  Because LangGraph is built on LangChain's callback system,
passing a CallbackHandler to `.invoke()` automatically traces:
  - Every node the graph visits (each gets its own span)
  - Every LLM call inside a node (generation span with tokens)
  - Tool calls and their results (tool spans)
  - The complete state at each transition

In the Langfuse UI you see the full agent graph execution as a nested
trace tree — far more useful for debugging than log files.

Concept: state machine observability
--------------------------------------
Tracing state machines lets you answer: "At which node did this run
diverge from the expected path?" and "How many times did the agent
loop before it converged?"

Run
---
    uv sync
    cp .env.example .env  # needs LANGFUSE_* and AZURE_OPENAI_* keys
    uv run python 02_langgraph_agent.py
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


from typing import Annotated, Sequence, TypedDict

from langchain_core.messages import BaseMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langfuse import get_client
from langfuse.langchain import CallbackHandler
from langfuse.types import TraceContext
from langgraph.graph import END, StateGraph
from langgraph.prebuilt import ToolNode

# TraceContext sets shared trace/session attributes once; the LangChain callback
# then applies them to every graph node and generation it observes.
langfuse_handler = CallbackHandler(
    trace_context=TraceContext(
        session_id="support-session-langgraph-001",
        user_id="cust-02222",
        tags=["09-langchain-integration"],
    )
)


# ---------------------------------------------------------------------------
# Tools available to the Northwind support agent.
# ---------------------------------------------------------------------------
@tool
def get_northwind_rates(delivery_option: str) -> str:
    """Return current delivery prices for a Northwind delivery option.

    delivery_option: one of standard_delivery, next_day, click_and_collect, pre_order, made_to_order
    """
    rates = {
        "standard_delivery": "£3.95, free over £50 (3–5 working days)",
        "next_day": "£5.95 (order before 8pm)",
        "click_and_collect": "Free (ready in 3 days)",
        "pre_order": "£3.95 (ships when stock arrives)",
        "made_to_order": "Free (ships in 2 to 8 weeks)",
    }
    return rates.get(
        delivery_option.lower().replace(" ", "_").replace("-", "_"),
        f"No price found for '{delivery_option}'. Valid options: {list(rates)}",
    )


@tool
def get_returns_info(days_since_delivery: int) -> str:
    """Return Returns Promise details for an item delivered N days ago."""
    window = 30
    days_left = max(window - days_since_delivery, 0)
    return (
        f"Delivered {days_since_delivery} day(s) ago: {days_left} day(s) left "
        f"to return unused items under the {window}-day Returns Promise "
        "(60 days for Trail Club members)."
    )


AGENT_TOOLS = [get_northwind_rates, get_returns_info]


# ---------------------------------------------------------------------------
# LangGraph state schema.
# ---------------------------------------------------------------------------
class SupportState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], lambda x, y: list(x) + list(y)]


# ---------------------------------------------------------------------------
# Agent node: the LLM decides what tool to call (if any).
# ---------------------------------------------------------------------------
model = ChatOpenAI(
    model=os.getenv("AZURE_OPENAI_MODEL", "gpt-4o"),
    openai_api_key=require_env("AZURE_OPENAI_API_KEY"),
    openai_api_base=_azure_base_url(),
    temperature=0.2,
).bind_tools(AGENT_TOOLS)

SYSTEM_MESSAGE = (
    "You are Flo, a Northwind Outfitters support assistant. "
    "Use the available tools to look up delivery prices and returns information. "
    "Answer accurately and concisely. Do not give personalised safety advice."
)


def agent_node(state: SupportState) -> dict:
    """Decide whether to call a tool or answer the customer."""
    from langchain_core.messages import SystemMessage

    messages = [SystemMessage(content=SYSTEM_MESSAGE)] + list(state["messages"])
    response = model.invoke(messages)
    return {"messages": [response]}


def should_continue(state: SupportState) -> str:
    """Route: call tools if the model requested them; otherwise finish."""
    last = state["messages"][-1]
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    return END


# ---------------------------------------------------------------------------
# Build the LangGraph state machine.
#
# Graph topology:
#   [agent] ──(tool_calls?)──► [tools] ──► [agent]  (loop)
#                └──(no tool calls)──► END
# ---------------------------------------------------------------------------
workflow = StateGraph(SupportState)
workflow.add_node("agent", agent_node)
workflow.add_node("tools", ToolNode(AGENT_TOOLS))
workflow.set_entry_point("agent")
workflow.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
workflow.add_edge("tools", "agent")
app = workflow.compile()


def run_support_query(question: str) -> str:
    """Run one customer question through the LangGraph agent."""
    result = app.invoke(
        {"messages": [HumanMessage(content=question)]},
        # Passing the callback in LangChain config is the integration point:
        # the graph code stays unchanged while Langfuse receives every event.
        config={"callbacks": [langfuse_handler]},
    )
    answer = result["messages"][-1].content
    print(f"Q: {question}")
    print(f"A: {answer}\n")
    return answer


def main() -> None:
    print("--- Example 1: Delivery price lookup ---\n")
    run_support_query("What does made-to-order delivery cost?")

    print("--- Example 2: Returns window ---\n")
    run_support_query("My boots arrived 20 days ago. Can I still return them?")

    print("--- Example 3: Combined question ---\n")
    run_support_query(
        "What does next-day delivery cost, and can I still return a jacket that arrived 25 days ago?"
    )

    get_client().flush()
    print("All traces sent.")
    print("In Langfuse each graph run shows nodes as spans:")
    print("  agent → tools → agent (when tools were called)")
    print("  agent → END         (when no tools needed)")


if __name__ == "__main__":
    main()
