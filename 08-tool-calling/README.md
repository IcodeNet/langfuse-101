# 08 · Tool Calling

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../00a-platform-setup/).

## Concept introduced

Trace tool calls as `as_type="tool"` observations so Langfuse records which tools the agent used, what arguments it passed, and what they returned.
Docs: [Get Started with Tracing](https://langfuse.com/docs/observability/get-started).

**Why this matters in a real agent app:** When an agent acts on the real world (e.g. checking an account balance, refunding a charge), you must know exactly what structured data it passed to external APIs. If the agent hallucinates a parameter, tool traces let you audit the exact payload.

- **Tool spans** (`as_type="tool"`) show a wrench icon in the UI — distinct from LLM generations.
- `@observe(as_type="tool")` is the concise decorator form.
- OpenAI function-calling drives tool selection in `02_agent_with_tools.py`.
- `03_error_handling.py` shows per-attempt retry spans with WARNING/ERROR levels.

## Product questions this evidence answers

Tool traces are not only debugging detail. They are the evidence you need when a prompt, tool adapter, or tool-calling policy changes. By the end of this lesson and its later follow-ups, you should be able to answer:

| Product or release question | Evidence in this lesson | Where the course evaluates it later |
|---|---|---|
| Did the agent choose the right tool? | The agent span and child tool observation show which function was selected. | Lesson 16 `tool_selection` score in `backend/tool_eval.py` |
| Did it correctly avoid tool use when no tool was needed? | The trace shows whether the answer path skipped tool execution. | Lesson 14 evaluation-method choice and Lesson 16 tool evaluator |
| Did it pass safe and valid arguments? | The tool observation input records the exact structured payload. | Lesson 13 deterministic validation and Lesson 16 `tool_call_verdict/category/severity` |
| Did the tool return the expected data? | The tool observation output records the API/local-function result. | Lesson 16 tool evaluator and Lesson 19 tool-use widgets |
| Did the final answer actually use the tool result? | Compare the tool output with the final generation/output. | Lesson 16 `tool_output_utilization` score |
| Did user feedback show this helped or hurt? | The trace gives the exact execution later feedback can attach to. | Lesson 16 `user_feedback` and dataset promotion |
| Did a prompt change improve tool use or make it worse? | Stable tool traces make before/after behavior comparable. | Lesson 07 prompt labels, Lesson 16 experiments, Lesson 18 release gate |
| Did a tool adapter change break behavior? | Tool input/output and error spans expose contract or API regressions. | Lesson 13 deterministic gates and Lesson 16 tool evaluation gate |
| Did the CI/experiment gate catch the regression before release? | This lesson creates the trace shape that later evaluators need. | Lesson 13 CI validation and Lesson 16 experiment/CI loop |

The learning loop is:

```text
tool trace -> tool contract validation -> tool-use scores -> user feedback -> dataset examples -> experiment run -> CI gate -> dashboard trend -> product decision
```

That loop is the reason tool observability matters for product quality. If a new prompt makes Flo call the wrong tool, or a backend tool adapter starts returning a subtly different shape, the course should teach you how to see it, score it, test it, and decide whether the change is safe to ship.

**Run sequentially (incremental learning):**
```bash
uv run python 01_basic_tools.py
uv run python 02_agent_with_tools.py
uv run python 03_error_handling.py
```

## What to look for in Langfuse

- Filter by the `08-tool-calling` tag.
- Expand the agent span and inspect each child **tool** observation's input, output, and duration.
- In the error-handling file, compare `WARNING` and `ERROR` levels; this teaches how failed tool attempts remain explainable instead of disappearing into logs.
- Pick one product question from the table above and identify the exact trace field or observation that would answer it.
- **Production debugging question:** "The LLM decided to issue a refund, but the API returned 400 Bad Request. What exact JSON args did the LLM generate for the refund tool?"

## Done checklist

- You can identify tool observations and their payloads in Langfuse.
- You can explain the difference between tool traces and generation traces.
- You can inspect at least one retry/error path with WARNING or ERROR levels.
- You can explain how tool traces become `tool_selection`, `tool_call_verdict`, and `tool_output_utilization` scores in Lesson 16.
- You can describe how prompt changes, tool adapter changes, user feedback, experiments, and CI gates use the same tool-call evidence.

## Environment setup

- Copy `.env.example` → `.env` and fill in your keys.
- `01_basic_tools.py` and `03_error_handling.py` only need Langfuse keys.
- `02_agent_with_tools.py` also needs the Azure OpenAI keys.
- Full guide: [`../docs/env-setup.md`](../docs/env-setup.md)

## Files

| File | Concept |
|---|---|
| `01_basic_tools.py` | `@observe(as_type="tool")` decorator |
| `02_agent_with_tools.py` | OpenAI function-calling with traced tool execution |
| `03_error_handling.py` | Retry loops with per-attempt spans and WARNING/ERROR levels |

## Bridge to validation and feedback

This lesson shows the raw evidence. Later lessons turn that evidence into release decisions:

- Lesson 13 validates deterministic contracts, such as exact output shape and policy-safe behavior.
- Lesson 14 helps decide whether a tool issue needs a test, code evaluator, human review, or LLM judge.
- Lesson 16 scores tool behavior with `tool_selection`, `tool_call_verdict`, and `tool_output_utilization`, then connects user feedback to dataset examples and experiments.
- Lesson 19 turns tool-use scores into dashboard widgets so product and engineering can monitor whether tool changes are improving the product.
