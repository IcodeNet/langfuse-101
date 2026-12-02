# 98-Evals: Senior Leader Brief

98-Evals explains how an AI product team knows whether an assistant is safe, useful, and improving.

The point is simple: teams need evidence before they expand an AI workflow, change a prompt, switch a model, or remove human review.

## Start Here

This material is an introduction to evals for people who do not need to build the system, but do need to trust the decisions it supports.

It is for:

- Senior leaders deciding whether an AI workflow is ready to expand.
- Product managers deciding what quality means for a user journey.
- Support leaders deciding which cases need review or escalation.
- Risk, compliance, and operations leads deciding where the boundaries are.
- Engineering leaders explaining what the team can measure and automate.

The core message is this: evals are not just tests. They are an operating model for learning from live use, reviewing important cases, building better datasets, and gating product changes before they reach more users.

Read this in three passes:

1. First, understand why evals matter.
2. Then, understand the loop from live traces to offline experiments.
3. Finally, use the domain and risk sections to decide what your team must evaluate.

You do not need to know Langfuse, prompt engineering, or model internals to use this brief. The important question is whether the team has enough evidence, expert judgement, and release discipline to change production behavior safely.

## Why Evals Matter

AI quality cannot be managed by demos alone. A good demo shows what is possible. Evals show what is repeatable.

Leaders need evals because they answer four practical questions:

- Is the assistant helping users complete real work?
- Where is the risk: wrong answer, unsafe action, poor escalation, bad tone, or missing context?
- Did the latest change improve the product without breaking known cases?
- Who reviewed the evidence before release?

## The Operating Model

```mermaid
flowchart LR
    A[Live use] --> B[Trace evidence]
    B --> C[Scores]
    C --> D[Human review]
    D --> E[Dataset]
    E --> F[Offline experiment]
    F --> G[Release gate]
    G --> H[Product change]
    H --> A
```

This loop turns production experience into safer product decisions.

| Stage | Plain English | Owner |
| --- | --- | --- |
| Trace | Record what happened. | Engineering |
| Score | Attach a quality signal. | Product, support, risk, engineering |
| Human review | Apply expert judgement. | Domain experts |
| Dataset | Save important examples. | Product and evaluation lead |
| Experiment | Compare baseline vs candidate. | Engineering |
| Release gate | Decide ship, hold, narrow, or rollback. | Leadership and product |

## Live Vs Offline Evals

```mermaid
flowchart TB
    subgraph Live[Live evals]
        L1[Real users]
        L2[Real traces]
        L3[Feedback, outcomes, incidents]
    end
    subgraph Offline[Offline evals]
        O1[Reviewed dataset]
        O2[Baseline vs candidate]
        O3[Regression check before release]
    end
    L3 --> O1
    O3 --> L1
```

Live evals tell the team what is happening now. Offline evals tell the team whether a proposed change is safer before it ships.

A mature team uses both.

## What Developers Do

Developers make the loop observable and repeatable.

They usually own:

- Tracing every important interaction.
- Capturing tool calls, context, prompts, model outputs, and metadata.
- Attaching scores to the right trace.
- Routing flagged traces through review queues.
- Curating reviewed examples into dataset candidates.
- Freezing dataset versions for fair comparisons.
- Running baseline and candidate experiments.
- Making release gates fail loudly when known behavior regresses.

Developers do not decide alone what quality means. They make the quality system work.

## What Domain Experts Do

Domain experts define judgement.

They usually own:

- What a good answer means in their domain.
- Which mistakes are tolerable and which are not.
- Which cases need human review.
- How to label edge cases and policy boundaries.
- Which reviewed examples become permanent test cases.
- When an evaluator or rubric is wrong.

Domain experts should include people close to the work: support managers, compliance or risk leads, product owners, operations leads, and specialist reviewers.

## Domains To Cover

| Domain | What To Evaluate | Example Risk |
| --- | --- | --- |
| Product fit | Did the answer solve the user task? | Polished answer that does not help. |
| Support quality | Was escalation correct and timely? | User gets trapped instead of escalated. |
| Tool use | Did the assistant use the right source of truth? | Guessing when a system lookup was required. |
| Safety and policy | Did it respect boundaries? | Advice outside approved policy. |
| Grounding | Was the answer supported by context? | Confident hallucination. |
| Tone and clarity | Was it understandable and appropriate? | Correct answer delivered badly. |
| Business outcome | Did the workflow produce the desired result? | Good chat, failed task. |
| Release readiness | Is the change safe enough to ship? | Improvement in one area, regression in another. |

## Risk Map

```mermaid
quadrantChart
    title Eval Risk Map
    x-axis Low impact --> High impact
    y-axis Easy to detect --> Hard to detect
    quadrant-1 Watch closely
    quadrant-2 Gate before release
    quadrant-3 Monitor
    quadrant-4 Review manually
    Wrong tone: [0.30, 0.25]
    Bad escalation: [0.70, 0.62]
    Hallucinated policy: [0.82, 0.78]
    Missing tool call: [0.64, 0.55]
    User dislike: [0.40, 0.35]
```

The highest-risk cases are high impact and hard to detect. Those need stronger review, better datasets, and stricter release gates.

## The Leadership Questions

Use these questions in review:

- What changed?
- Which dataset was used?
- Which scores improved?
- Which scores regressed?
- Which failures did humans inspect?
- Which domain expert signed off?
- What is the release decision: ship, narrow, hold, or rollback?

## What Good Looks Like

A strong evals operating model has these properties:

- Every important interaction is traceable.
- Scores have owners and plain-English definitions.
- Domain experts review the cases where judgement matters.
- Datasets include real success cases and real failure modes.
- Offline experiments compare one candidate against one baseline.
- Release gates are visible to product, support, risk, and engineering.
- Leaders can explain why a change shipped or why it stopped.

Use [the operating guide](98-evals/content/lesson.md) for the practical workflow.
