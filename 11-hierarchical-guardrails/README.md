# 11 · Hierarchical Spans, Judges & Guardrails

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../00a-platform-setup/).

## Concept introduced

Model complex agent flows as nested observations, then add judge-based quality checks and safety gates.
Docs: [Get Started with Tracing](https://langfuse.com/docs/observability/get-started), [LLM-as-a-Judge](https://langfuse.com/docs/evaluation/evaluation-methods/llm-as-a-judge).

An agent traced as a nested story — in Python and TypeScript.

- **Nested spans**: child observations form a readable tree.
- **Tool call**: the model calls a web-search function (its own span).
- **Managed prompt**: step 2's prompt lives in Langfuse.
- **Judge**: scores each answer for faithfulness to its context.
- **Guardrail**: blocks unsafe / data-leaking output before it's shown.
- **Streaming vs. safety**: stream generic text live; buffer sensitive text and gate it.

## Guardrails vs evaluators

Guardrails and evaluators both create useful quality signals, but they answer
different questions.

| Concept | Runs when | Main job | Example |
|---|---|---|---|
| **Guardrail** | During the user-facing path | Allow, warn, block, rewrite, or route risky input/output before the user relies on it. | Block a response that leaks account data. |
| **Evaluator** | During or after the task, depending on the workflow | Measure how good the answer was and write a score for review, experiments, or CI. | Grade answer faithfulness against retrieved context. |

A guardrail is not just another evaluator. It can change the live response path.
Later lessons still reuse guardrail outcomes as production metadata, because
"blocked for safety" is a different failure mode from "low helpfulness score".

**Two implementations**
- [`python-ex/`](python-ex/) · [`node-ex/`](node-ex/)
- Setup: [Windows](docs/setup-windows.md) · [macOS](docs/setup-macos.md)

**Run:** see each subfolder's README.

## Learner tracks

| Track | Do first | Stop when |
|---|---|---|
| **Python-first** | Run [`python-ex`](python-ex/) only. | You can read the nested trace tree and identify the agent, tool, judge, and guardrail steps. |
| **TypeScript optional** | Run [`node-ex`](node-ex/) after Python. | You can explain that the same Langfuse concepts apply in a Node app. |
| **Safety path** | Try the unsafe/blocking examples. | You can see whether the answer failed during generation or was blocked by a guardrail. |

If this lesson feels dense, focus on the Python-first track. The main concept is
the nested trace tree; managed prompts, judges, streaming, and guardrails are
extensions layered on that tree.

## What to look for in Langfuse

- Filter by the `11-hierarchical-guardrails` tag.
- Expand the trace tree and follow the hierarchy: agent, tool call, managed prompt, judge, and guardrail.
- Compare safe and unsafe examples; the value is seeing where a response was generated, judged, blocked, or allowed.
- **Production debugging question:** "The user received a canned error message instead of an answer. Did the initial generation fail, or did the safety guardrail silently block the final output?"

## Single-lesson guardrail lifecycle exercise

After you can identify a blocked guardrail observation, run the [Single-Lesson Guardrail Lifecycle Exercise](../docs/guardrail-lifecycle-exercise.md). Start with the lesson 11 path only: trigger one blocked answer, inspect the Langfuse evidence, and explain why the user did not see the unsafe response. The optional extension then connects the same block to lesson 15 production alerting, lesson 16 datasets, offline evaluators, and CI gates.

## Done checklist

- You can read the nested trace tree and identify each observation type.
- You can explain guardrail vs evaluator responsibilities in one sentence each.
- You can identify at least one blocked scenario and explain why it was blocked.

## Environment setup

- Copy each subfolder's `.env.example` → `.env` and fill in your keys.
- Full guide: [`../docs/env-setup.md`](../docs/env-setup.md)

Where to get the Azure Foundry model URL + key:

![Foundry model URL and key](../docs/images/foundry-keys-location.png)
