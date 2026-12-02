# Evaluator Trace Shape

This document defines one concept: recording trace evidence so evaluators can judge correctly. A trace is one recorded user interaction or workflow run. Trace evidence is the useful information inside that record, such as the user request, final answer, tool calls, retrieved sources, metadata, and scores.

An evaluator is code, a rule, a human reviewer, or an LLM judge that writes a score. A score is a structured judgement such as `pass`, `fail`, or `0.82`. An evaluator can only judge the evidence it can see. If the trace does not record tool inputs, tool outputs, source evidence, prompt labels, or final answers, the evaluator may still produce a score, but the score will not be reliable.

## Minimum Trace Evidence

| Evidence | Where it should appear | Why it matters |
|---|---|---|
| User request | Agent observation input. An observation is one step inside a trace, such as an agent call or tool call. | Judges intent and task completion. |
| Final answer | Agent observation output | Judges what the user received. |
| Tool selected | Tool observation name | Judges routing and workflow choice. |
| Tool arguments | Tool observation input JSON | Judges argument correctness and confirmation. |
| Tool result | Tool observation output JSON | Judges whether the answer used facts correctly. |
| Source or policy evidence | Retrieval output, tool output, or policy lookup output | Judges grounding and compliance. |
| Session and user | `session_id` and `user_id` metadata | Groups multi-turn journeys and affected users. |
| Prompt and model version | Generation metadata and prompt label | Supports release comparison and rollback. |
| Guardrail decision | Guardrail observation or score family | Separates blocked risk from low quality. |
| Human label | Annotation score plus rationale | Calibrates judges and rubrics. |
| Judge label | Evaluator score plus reason | Audits automated decisions. |

## Tool Evaluation Shape

Tool evaluators need more than the final answer.

```text
Agent observation
  input: user message
  output: final answer

Tool observation
  name: selected tool
  input: arguments passed to tool
  output: returned data or error
```

Use this shape to answer three separate questions:

| Question | Score |
|---|---|
| Did the agent choose the right tool? | `tool_selection` |
| Did the tool call make sense? | `tool_call_verdict/category/severity` |
| Did the answer use the tool result? | `tool_output_utilization` |

## Session Rule

Use one stable `session_id` for one coherent conversation. If a user starts a new independent conversation, create a new session. For a long-running case that spans days, keep the same case or ticket identifier in metadata, but decide explicitly whether each day is a new chat session.

## Done Check

Before adding an evaluator template, inspect one trace and confirm every variable in the judge prompt maps to a real trace field.
