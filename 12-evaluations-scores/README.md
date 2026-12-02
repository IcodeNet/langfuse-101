# 12 · Evaluations & Scores

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../00a-platform-setup/).

## Concept introduced

Attach measurable quality scores to outputs so behavior can be tracked and compared over time.
Docs: [Evaluation Overview](https://langfuse.com/docs/evaluation/overview), [LLM-as-a-Judge](https://langfuse.com/docs/evaluation/evaluation-methods/llm-as-a-judge).

Decision aid: [Evaluation Decision Tree](../docs/evaluation-decision-tree.md).
Troubleshooting aid: [Common Mistakes and Recovery Guide](../docs/common-mistakes.md).
Practice map: [Score Taxonomy](../LLM-Evaluations-Score-taxonomy.md) shows where each score process goes next; lesson 16 turns those scores into queue, dataset, judge, experiment, and CI evidence.
Standalone concept docs: [Score Type Selection](../docs/evaluation/score-type-selection.md) and [Decomposed Score Families](../docs/evaluation/decomposed-score-families.md).

Attach quality **scores** to traced generations.

- A **score** is a number or label on a trace/generation.
- Sources: rule-based, **LLM-as-judge**, embedding similarity, or human.
- Types: NUMERIC, BOOLEAN, CATEGORICAL, TEXT.
- **Decomposition pattern:** complex judgments (compliance, tone, faithfulness, relevance) are split into three score configs — `_verdict` (did it happen?), `_category` (what kind?), `_severity` (how bad?) — so queue routing and SLA ownership can each key off the right dimension. See the [Score Taxonomy — Score Decomposition Pattern](../LLM-Evaluations-Score-taxonomy.md#score-decomposition-pattern).

If a team is designing scores together, use the standalone [Scorer Setup Workshop](../docs/evaluation/scorer-setup-workshop.md). It does not assume course context and includes definitions, steps, outputs, and validation commands.

## Evals vs traditional tests

Traditional tests ask, "Did the code produce the exact expected result for this
known case?" They are best for deterministic behavior: parsers, routing rules,
JSON schemas, tool adapters, and policy checks where one answer is plainly right
or wrong.

Evals ask, "Was this model output good enough for the task, rubric, user, or
release bar?" They are best for non-deterministic behavior: helpfulness,
faithfulness, tone, regulatory caution, summarization quality, and retrieval
grounding where multiple acceptable answers may exist.

Use both:

| Traditional tests | Evals |
|---|---|
| Protect deterministic code contracts. | Measure model and agent quality. |
| Usually return pass/fail. | Often return numeric, boolean, categorical, or text scores. |
| Should be stable and cheap enough to run on every commit. | May use humans, rules, embeddings, or LLM judges depending on risk and cost. |
| Catch "the code is broken." | Catch "the answer is worse, riskier, less grounded, or less useful." |

This lesson starts with the eval building block: a score attached to the trace or
generation being judged.

**LLM-as-judge**
- A second model call grades the first answer.
- Store the verdict as a score with a comment.

**Why it matters**
- Scores turn "looks fine" into measurable quality you can track over time.
- This lesson is about the **score primitive**: how one answer gets one or more quality signals attached to it.
- Lesson 14 comes later and compares **evaluation methods**: inline judge scoring, post-hoc human feedback, and batch rule checks.
- Lesson 13 shows how deterministic tests and eval scores can both become CI release gates.

**Run:** `uv run python main.py`.

**Decomposed score example:** `uv run python 04_decomposed_scores.py`.
This extension scores the same generation twice: once as a flat `compliance_risk`
number, then as `compliance_verdict`, `compliance_category`, and
`compliance_severity` using a real LLM judge that returns structured JSON.
No `source .venv/bin/activate` is required.

## What to look for in Langfuse

- Filter by the `12-evaluations-scores` tag.
- Open the generation and inspect its attached scores and score comments.
- Compare the answer with the judge verdict; the teaching point is that evaluation becomes trace data you can sort, trend, and review.
- For `04_decomposed_scores.py`, compare the flat `compliance_risk` score with
	the three decomposed compliance scores. The teaching point is that the flat
	score ranks risk, while the decomposed scores support routing: verdict says
	whether to act, category says who should own it, and severity says how fast.
- **Production debugging question:** "If overall answer helpfulness dipped this week, can I filter Langfuse for all scores where `helpfulness` < 0.5 to find out what kind of questions failed?"

## How this differs from Lesson 14

| Lesson | Focus | Mental model |
|---|---|---|
| **12** | Attach scores to a generation. | "Can I turn this answer's quality into trace data?" |
| **14** | Choose when and how evaluation runs. | "Should the score come from an inline judge, later human feedback, or a batch rule?" |

After this lesson, you should recognise a score in Langfuse and understand why
it is useful. Lesson 14 then broadens the question to evaluation workflows.

## Done checklist

- You can point to at least one score attached to a generation and explain what it measures.
- You can explain one case where a deterministic test is better than an eval.
- You can explain one case where an eval is needed because outputs are non-deterministic.
- You can describe what changed in lesson 12 vs what is deferred to lesson 14.

## Environment setup

- Copy `.env.example` → `.env` and fill in your keys.
- Full guide: [`../docs/env-setup.md`](../docs/env-setup.md)

Where to get the Azure Foundry model URL + key:

![Foundry model URL and key](../docs/images/foundry-keys-location.png)
