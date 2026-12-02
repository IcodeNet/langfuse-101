# node-ex — TypeScript

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../../00a-platform-setup/).

TypeScript port of the `python-ex` agent, using the Langfuse JS/TS SDK v5
(OpenTelemetry-based) and the OpenAI SDK against Azure OpenAI. It produces the
same trace shape and demonstrates the same concepts — see the
[root README](../README.md) for the full concept walkthrough and the
streaming-vs-guardrails discussion.

## Layout

```
src/
  instrumentation.ts   OpenTelemetry + LangfuseSpanProcessor (imported first)
  config.ts            env + OpenAI (Azure) + Langfuse clients
  northwind.ts         fictional data + web-search tool
  utils.ts             usageDetails + streamCompletion helpers
  prompts.ts           managed Langfuse prompts (safe + guardrail-demo)
  judge.ts             LLM-as-judge scoring (faithfulness to context)
  guardrail.ts         LLM-as-judge guardrail that can block
  agent.ts             orchestration — wires the steps under one root span
  main.ts              entry point — asks whether to run the block scenario
  steps/
    discoverAccounts.ts  Step 1 (live streaming)
    accountDetails.ts    Step 2 (buffer-then-gate)
```

## SDK mapping (Python → TypeScript)

| Python (`langfuse` v4) | TypeScript (`@langfuse/*` v5) |
|---|---|
| `Langfuse(...)` client | `@langfuse/otel` `LangfuseSpanProcessor` + `@opentelemetry/sdk-node` |
| `langfuse.start_observation(as_type=...)` | `startObservation(name, params, { asType })` from `@langfuse/tracing` |
| `parent.start_observation(...)` | `parent.startObservation(...)` |
| `obs.update(...)` / `obs.end()` | `obs.update(...)` / `obs.end()` |
| `generation.score(...)` | `langfuse.score.create({ traceId, observationId, ... })` from `@langfuse/client` |
| `langfuse.get_prompt / create_prompt` | `langfuse.prompt.get / prompt.create` |
| `langfuse.flush()` | `langfuse.flush()` + `langfuseSpanProcessor.forceFlush()` |

Tracing is OpenTelemetry-based: `instrumentation.ts` registers the
`LangfuseSpanProcessor` and must be imported before any observation is created.

## Setup & run

```bash
npm install
cp .env.example .env   # fill in the same Azure OpenAI + Langfuse credentials
npm run build          # bundle src -> dist with tsup
npm start              # node dist/main.js
```

For an iterative loop: `npm run dev` (tsup `--watch` + re-run on success).
Type-check without emitting: `npm run typecheck`.

You'll be asked:

```
Show the guardrail BLOCK scenario (tries to leak another customer's data)? [y/N]:
```

- **N (default)** — Step 1 streams live; Step 2 is buffered and released only
  after the guardrail approves it.
- **y** — Step 2 uses the `guardrail-demo` prompt version. The guardrail blocks
  it and the customer sees a `[Withheld …]` message; the leaked content never
  prints.

> The block prompt deliberately elicits fake PII purely to prove the guardrail
> withholds it. All northwind.example data here is fictional demo content.
