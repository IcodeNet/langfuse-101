# 14 · Evaluation

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../00a-platform-setup/).

## Concept introduced

Attach evaluation scores to traces — inline (LLM-as-judge), post-hoc (human feedback), and in bulk (custom rule-based metrics) — so you can measure and improve answer quality.
Docs: [Evaluation methods](https://langfuse.com/docs/evaluation/evaluation-methods/llm-as-a-judge).

Decision aid: [Evaluation Decision Tree](../docs/evaluation-decision-tree.md).
Troubleshooting aid: [Common Mistakes and Recovery Guide](../docs/common-mistakes.md).
Practice links: use [Annotation Queue Workshop](../docs/annotation-queue-workshop.md) for human-review calibration and [Retail Observable Agent Runbook](../docs/retail-observable-agent-runbook.md) for the dataset -> judge -> experiment -> CI path.

Lesson 12 introduced the score primitive: a quality signal attached to one
generation or trace. This lesson compares **when** and **how** those scores are
created.

## Choosing tests, rules, humans, and judges

Do not replace traditional tests with LLM judges. Use the cheapest reliable
check for the failure mode:

| Failure mode | Best first check | Why |
|---|---|---|
| Function returns malformed JSON | Unit/integration test or deterministic code evaluator | The expected contract is exact. |
| Tool adapter calls the wrong endpoint | Integration test plus trace inspection | The behavior is deterministic and external. |
| Answer ignores retrieved facts | Eval with rubric, human review, or LLM judge | The output may be phrased many valid ways. |
| Tone is unhelpful or unsafe | Human feedback or calibrated judge | The judgment is qualitative and context-sensitive. |
| Quality drifts after prompt changes | Dataset experiment with evaluators | You need repeated measurement across examples. |

The practical rule is: test what can be exactly specified; evaluate what needs a
rubric, comparison set, or human-quality judgment.

**Why this matters in a real agent app:** When users report "the agent's answers are worse lately", an anecdotal feeling isn't actionable. You need quantitative scores—thumbs up/down from humans, or automated compliance scores from a judge LLM—attached to the specific traces, so you can track metric regressions over time.

- `span.score()` pins a score to the exact generation that produced the evaluated text.
- `langfuse.create_score(trace_id=...)` attaches feedback after the trace is closed.
- Rule-based batch metrics are cheap to run at scale and cover correctness gaps.

"Post-hoc" means the score is written after the original trace has already
finished. That is the pattern used for human thumbs-up/down and later review
queues.

**Run sequentially (incremental learning):**
```bash
uv run python 01_llm_as_judge.py
uv run python 02_human_feedback.py
uv run python 03_custom_metrics.py
```

## What to look for in Langfuse

- Filter by the `14-evaluation` tag.
- Compare scores attached inline with `span.score()` against post-hoc scores attached by `trace_id`.
- In the custom metrics example, notice which checks are deterministic rules; not every evaluation needs another LLM call.
- **Production debugging question:** "Show me all traces in the last week with a human thumbs-down but a positive LLM-as-judge score. Our automated evaluator is missing something."

## Environment setup

- Copy `.env.example` → `.env` and fill in your keys.
- Full guide: [`../docs/env-setup.md`](../docs/env-setup.md)

Where to get the Azure Foundry model URL + key:

![Foundry model URL and key](../docs/images/foundry-keys-location.png)

## Files

| File | Concept |
|---|---|
| `01_llm_as_judge.py` | LLM judge evaluates faithfulness and compliance inline |
| `02_human_feedback.py` | Capture `trace_id` for post-hoc human scoring |
| `03_custom_metrics.py` | Rule-based batch metrics attached by `trace_id` |

## Bridge to Lesson 14b

Evaluation scores are useful only when the trace has enough context to act on
them. Before moving into production sessions and guardrail alerts, run
[`14b-correlation-tags-metadata`](../14b-correlation-tags-metadata/) to design
the contract for correlation, tags, metadata, scores, and observations.

## Bridge to Lesson 16

Here you learn evaluation mechanisms. In Lesson 16, those mechanisms become a
feedback operating loop: user scores create datasets, judges calibrate against
human feedback, experiments replay approved examples, and CI gates decide whether
a prompt/model change is safe to ship.

## Done checklist

- You can explain when to use inline judge, post-hoc human feedback, and batch rule checks.
- You can identify at least one failure mode that should start with deterministic checks.
- You can identify at least one failure mode that requires rubric-based or human judgment.
- You can trace one score from creation point to where it appears in Langfuse.
