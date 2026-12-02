# 09 · LangChain Integration

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../00a-platform-setup/).

## Concept introduced

Add Langfuse observability to any LangChain or LangGraph chain with a single
`CallbackHandler` — no changes to the chain itself.
Docs: [LangChain integration](https://langfuse.com/integrations/frameworks/langchain).

**Why this matters in a real agent app:** Mature frameworks like LangChain and LangGraph abstract away the low-level loops and HTTP requests. Without the Langfuse callback integration, your giant LangGraph agent is totally opaque. The callback auto-wires every framework abstraction (nodes, chains, tools) into a readable Langfuse trace.

Two framework terms before you run it:

| Term | Plain-language meaning |
|---|---|
| **LCEL** | LangChain Expression Language: a pipeline syntax for chaining prompts, models, parsers, and functions. |
| **LangGraph** | A state-machine style agent graph where named nodes read/update state and choose the next step. |

- `langfuse.langchain.CallbackHandler` hooks into LangChain's event system automatically.
- Every node, LLM call, and tool call in a LangGraph graph is captured as a nested span.
- A custom `BaseCallbackHandler` can add compliance scores after every LLM response.

**Run sequentially (incremental learning):**
```bash
uv run python 01_basic_langchain.py
uv run python 02_langgraph_agent.py
uv run python 03_custom_callback.py
```

## What to look for in Langfuse

- Filter by the `09-langchain-integration` tag.
- Compare the LCEL and LangGraph traces; the callback captures chain steps, graph nodes, tool calls, and LLM generations without manual spans around every call.
- In the custom callback example, inspect the added compliance scores. This shows when to extend LangChain tracing instead of replacing the official handler.
- **Production debugging question:** "My LangGraph agent is stuck in an infinite loop parsing dates. Which exact node in the agent graph is failing, and what state was passed to it?"

## Done checklist

- You can run all three examples with Langfuse callback tracing enabled.
- You can explain what LCEL and LangGraph contribute to trace structure.
- You can show where custom callback scoring extends default tracing.

## Environment setup

- Copy `.env.example` → `.env` and fill in your keys.
- Full guide: [`../docs/env-setup.md`](../docs/env-setup.md)

Where to get the Azure Foundry model URL + key:

![Foundry model URL and key](../docs/images/foundry-keys-location.png)

## Files

| File | Concept |
|---|---|
| `01_basic_langchain.py` | `CallbackHandler` on LCEL chains |
| `02_langgraph_agent.py` | LangGraph state machine with automatic tracing |
| `03_custom_callback.py` | Custom `BaseCallbackHandler` for compliance scoring |
