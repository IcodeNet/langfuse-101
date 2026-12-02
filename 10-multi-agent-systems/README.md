# 10 · Multi-Agent Systems

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../00a-platform-setup/).

## Concept introduced

Design and trace multi-agent systems — supervisor routing, parallel fan-out, and adversarial debate — so you can measure each agent's contribution independently.
Docs: [Get Started with Tracing](https://langfuse.com/docs/observability/get-started).

**Why this matters in a real agent app:** In a multi-agent routing architecture, tracking the "hand-off" between agents is the hardest part. If the final output is wrong, was the supervisor routing decision flawed, or did the specialist agent hallucinate? Langfuse visualizes the exact hand-offs so you can tune routing vs. execution.

- **Supervisor pattern**: one agent classifies and routes to specialist sub-agents.
- **Parallel agents**: fan-out to concurrent fact-checkers; Langfuse shows overlapping bars.
- **Agent debate**: two agents argue opposing positions; a judge scores them.

**Run sequentially (incremental learning):**
```bash
uv run python 01_supervisor_pattern.py
uv run python 02_parallel_agents.py
uv run python 03_agent_debate.py
```

## What to look for in Langfuse

- Filter by the `10-multi-agent-systems` tag.
- In the supervisor example, follow routing from classifier to specialist agents to synthesis.
- In the parallel example, use the timeline to see sibling checker spans overlap.
- In the debate example, compare per-round generations and the final judge output to understand how each agent affected the result.
- **Production debugging question:** "The user asked for invoice details, but the billing agent gave general pricing. Did the supervisor incorrectly route it to the Sales agent instead of the Billing agent?"

## Done checklist

- You can trace routing decisions across supervisor and specialist agents.
- You can identify parallel execution in the timeline.
- You can explain how debate rounds and judge output combine into final behavior.

## Environment setup

- Copy `.env.example` → `.env` and fill in your keys.
- Full guide: [`../docs/env-setup.md`](../docs/env-setup.md)

Where to get the Azure Foundry model URL + key:

![Foundry model URL and key](../docs/images/foundry-keys-location.png)

## Files

| File | Concept |
|---|---|
| `01_supervisor_pattern.py` | Supervisor → specialist sub-agents → synthesis |
| `02_parallel_agents.py` | Concurrent checkers with `ThreadPoolExecutor` |
| `03_agent_debate.py` | Adversarial debate with per-round generation spans |
