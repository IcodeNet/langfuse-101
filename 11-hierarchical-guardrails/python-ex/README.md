# python-ex — Hierarchical Spans, Prompts, Judges & Guardrails

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../../00a-platform-setup/).

A small agent that answers a customer question about **northwind.example** in two
steps, fully traced in Langfuse. The trace tree is named so it reads like a
story, top to bottom:

```
python-ex · Customer asks what accounts Northwind offers        (agent / trace root)
├── Step 1 · Find out which accounts Northwind offers        (span)
│   ├── Step 1.1 · Decide to search the web                  (generation — tool call)
│   ├── Step 1.2 · Search northwind.example                    (tool)
│   ├── Step 1.3 · Summarise the accounts for the customer   (generation — streamed)
│   ├── Step 1.4 · Guardrail check the summary               (guardrail)
│   └── Step 1.5 · Grade the summary                         (generation — judge)
└── Step 2 · Tell the customer more about the first account  (span)
    ├── Step 2.1 · Explain the first account                 (generation — buffered)
    ├── Step 2.2 · Guardrail check before showing            (guardrail)
    └── Step 2.3 · Grade the explanation                     (generation — judge)
```

## Concepts demonstrated

### 1. Hierarchical spans (the whole point)

Observations nest by calling `.start_observation(...)` **on the parent object**,
not on the root `langfuse` client:

```python
agent_span    = langfuse.start_observation(name=..., as_type="agent")
reasoning     = agent_span.start_observation(name=..., as_type="span")
generation    = reasoning.start_observation(name=..., as_type="generation")
```

The root observation's name becomes the trace name. Use `as_type` to give each
node the right shape in the UI: `agent`, `span`, `generation`, `tool`,
`guardrail`, …

### 2. Tool calling

Step 1 exposes an OpenAI function tool (`search_northwind_web`). The model
decides to call it, the tool runs (self-contained fictional data — swap the body
for a real HTTP fetch), and the result is fed back so the model can answer. The
tool execution is its own `as_type="tool"` observation.

### 3. Managed prompts with versions & labels

Step 2's prompt lives in **Langfuse**, not the code, and uses a
`{{first_account}}` template variable compiled at runtime. Two labelled versions
exist under the same prompt name (`python-ex-account-details`):

- `production` — the safe prompt (default).
- `guardrail-demo` — deliberately tries to leak other customers' data, used to
  prove the guardrail works.

Fetching by **label** means you can promote a new version in the Langfuse UI
without a code change or redeploy. The generation links back to the exact prompt
version via `prompt=lf_prompt`.

### 4. LLM-as-judge scoring (with context)

After each answer, a second model call grades it and attaches a numeric
`answer_quality` score to the evaluated generation. **The judge is given the
retrieved context** (the tool result / known account summary) and grades
*faithfulness to that source* — not whether it can independently verify the
facts. Without context, a strict judge scores grounded answers `0.0` for being
"unverified"; with context, the same answers score correctly (Step 1 → `1.0`).

### 5. Guardrails

A separate LLM-as-judge **guardrail** decides whether an answer may be shown at
all (blocks third-party PII, guaranteed returns, unsafe content, …). It is
traced as `as_type="guardrail"` with a boolean `guardrail_passed` score. A judge
*scores*; a guardrail *gates*.

### 6. Streaming

Answers are produced with `stream=True` (plus
`stream_options={"include_usage": True}` so token counts still reach Langfuse).
Tokens are printed as they arrive for perceived performance.

## Streaming vs. guardrails — the core tension

**Guaranteed pre-emptive blocking and true token-by-token streaming of the same
output are mutually exclusive.** Once a token is on screen, a leak has already
happened — retracting it afterwards is too late (it may be seen, screenshotted,
cached, or logged). You pick a point on this spectrum:

| Strategy | Live tokens? | Blocks before user sees bad content? |
|---|---|---|
| Buffer-then-gate (generate fully → guard → show) | No | Yes (fully safe) |
| Rolling / chunk-level gate (hold back last sentence, guard each chunk) | Almost (small lag) | Yes, at chunk granularity |
| Optimistic stream + retract | Yes | No — user may glimpse bad tokens |
| Input guardrail (guard the prompt/context first) | Yes | Prevents many issues, but not output-dependent ones |

### What this demo does

It splits behaviour by **sensitivity of the content**:

- **Step 1** (generic product info) → **streamed live** (`echo=True`). No leak
  risk, so we take the perceived-performance win.
- **Step 2** (account-specific, could carry customer data) → **buffer-then-gate**
  (`echo=False`). The whole answer is collected silently, the guardrail approves
  it, and only then is it shown. Nothing renders before approval.

This keeps the lesson crisp, but it is the *simplest* safe pattern.

### What you'd do in production

- **Input guardrails first.** Validate/scrub the prompt and any retrieved
  context *before* generating — never put another customer's data in the context
  in the first place. Most leaks are data-access problems, not output problems.
- **Chunk/sentence-level gating instead of full buffering.** Stream into a small
  rolling buffer and gate each sentence/paragraph before flushing it. This buys
  back most of the perceived performance you lose with full buffering.
- **Use a fast moderation model / classifier for the gate, not a full LLM
  judge.** Per-token or per-chunk LLM-judge calls are too slow and expensive;
  reserve the LLM judge for asynchronous *scoring/eval*, and use a cheap, low
  latency moderation model (or deterministic rules) for the *blocking* path.
- **Defence in depth.** Combine deterministic rules (regex/PII detectors) with a
  moderation model, and log every guardrail decision to Langfuse for audit.
- **Fail closed for sensitive surfaces.** If the guardrail errors or times out,
  withhold rather than release.
- **Score asynchronously.** Run LLM-as-judge and Langfuse managed evaluators off
  the hot path so they never add latency to the user-facing response.

## Project structure

```
main.py                    entry point — asks whether to run the block scenario
config.py                  env + Langfuse/OpenAI clients
northwind.py               fictional data + web-search tool
prompts.py                 managed Langfuse prompts (safe + guardrail-demo)
judge.py                   LLM-as-judge scoring (faithfulness to context)
guardrail.py               LLM-as-judge guardrail that can block
utils.py                   usage_dict + stream_completion helpers
agent.py                   orchestration — wires the steps under one root span
steps/
  discover_accounts.py     Step 1 (live streaming)
  account_details.py       Step 2 (buffer-then-gate)
```

## Running

```bash
uv run python main.py
```

No `source .venv/bin/activate` is required.

You'll be asked:

```
Show the guardrail BLOCK scenario (tries to leak another customer's data)? [y/N]:
```

- **N (default)** — normal run: Step 1 streams live, Step 2 is buffered and
  released after the guardrail approves it.
- **y** — Step 2 uses the `guardrail-demo` prompt version. The guardrail blocks
  it and the customer sees a `[Withheld …]` message; the leaked content is never
  printed.

> The block prompt deliberately elicits fake PII purely to prove the guardrail
> withholds it. All northwind.example data here is fictional demo content.

## Required environment variables

```
LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_HOST
AZURE_OPENAI_API_KEY, AZURE_OPENAI_BASE_URL (or AZURE_OPENAI_ENDPOINT), AZURE_OPENAI_MODEL
```

