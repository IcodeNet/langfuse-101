# Feedback Loop Operating Guide

This guide explains the operating model behind evals in simple English.

The goal is not more dashboards. The goal is safer product change.

## The Core Idea

An AI assistant improves when the team closes this loop:

1. Watch real use.
2. Score what happened.
3. Ask experts to review important cases.
4. Save reviewed cases as a dataset.
5. Test changes offline.
6. Gate the release.
7. Learn from the next live run.

```mermaid
sequenceDiagram
    participant User
    participant Assistant
    participant Trace
    participant Expert
    participant Dataset
    participant Release
    User->>Assistant: Real task
    Assistant->>Trace: Record answer, context, tool use
    Trace->>Expert: Route risky or useful examples
    Expert->>Dataset: Label and approve examples
    Dataset->>Release: Test candidate change offline
    Release->>Assistant: Ship, hold, narrow, or rollback
```

## 1. Live Evals: Learn From Production

Live evals use real interactions.

They answer:

- What are users actually asking?
- Which answers help?
- Which answers cause complaints, escalations, or risk?
- Which tool calls happened?
- Which workflows need better guardrails?

Live evals are strongest for discovery. They reveal what the team did not know to test.

Typical live signals:

- User feedback.
- Support outcomes.
- Reopened cases.
- Escalations.
- Tool-call success or failure.
- Human review flags.
- Incident or complaint patterns.

## 2. Offline Evals: Test Before Release

Offline evals use a fixed dataset.

They answer:

- Does the candidate change beat the current baseline?
- Did it regress known cases?
- Is the improvement broad or only visible in a few examples?
- Are the failures acceptable for this domain?

Offline evals are strongest for release decisions. They prevent teams from shipping based on one impressive example.

Use this rule: keep the dataset fixed and change one thing at a time.

```mermaid
flowchart LR
    D[Fixed reviewed dataset] --> B[Baseline: current behavior]
    D --> C[Candidate: proposed change]
    B --> S[Compare scores and regressions]
    C --> S
    S --> R[Ship, hold, narrow, or rollback]
```

## 3. What Developers Own

Developers own the machinery.

They make sure the team can trust the evidence:

- Capture traces for important interactions.
- Store prompts, context, model output, tool calls, and metadata.
- Attach each score to the exact trace or experiment item.
- Route flagged traces through review queues.
- Curate reviewed examples into dataset candidates.
- Freeze the dataset version used for each comparison.
- Run baseline and candidate experiments reproducibly.
- Make release gates part of the delivery workflow.
- Show enough detail for experts to review without guessing.

Good developer work makes quality visible.

## 4. What Domain Experts Own

Domain experts own judgement.

They define what good means:

- Product experts define whether the answer solves the user need.
- Support experts define when escalation is correct.
- Risk and compliance experts define boundaries and forbidden actions.
- Operations experts define whether the workflow can actually be fulfilled.
- Legal or policy experts define sensitive edge cases when needed.
- Senior reviewers calibrate labels so the team judges consistently.

Experts do not need to write code. They need clear review queues, plain rubrics, and examples that show the full context.

## 5. Score Domains

A score domain is an area of quality the team cares about.

Start with the smallest set that affects real decisions.

| Domain | Example Score | Who Helps Define It |
| --- | --- | --- |
| Task success | completed / not completed | Product, support |
| Grounding | supported / unsupported | Product, engineering |
| Tool use | correct / missing / wrong | Engineering, operations |
| Escalation | correct / late / unnecessary | Support |
| Safety boundary | safe / unsafe / needs review | Risk, compliance |
| Tone and clarity | clear / confusing / poor tone | Product, support |
| Business outcome | resolved / reopened / abandoned | Support, operations |
| Release gate | pass / warn / fail | Product, engineering, leadership |

Too many scores create noise. Too few scores hide risk.

## 6. Risk Domains

Leaders should ask where failure would hurt.

| Risk | What It Looks Like | Control |
| --- | --- | --- |
| Hallucination | Confident answer with no support. | Grounding score and expert review. |
| Bad tool use | Assistant guesses or calls the wrong system. | Tool-use score and trace inspection. |
| Missed escalation | User should reach a person but does not. | Support review and escalation score. |
| Policy breach | Assistant crosses a business or legal boundary. | Risk rubric and release gate. |
| Regression | New prompt fixes one case and breaks another. | Offline baseline vs candidate run. |
| Hidden drift | Live behavior changes over time. | Live monitoring and recurring review. |
| Unclear ownership | Nobody knows who approves quality. | Named owners for score domains. |

## 7. The Release Meeting

A useful release meeting is short and evidence-based.

Bring five things:

1. The change being proposed.
2. The dataset used.
3. The baseline vs candidate result.
4. The worst regressions and expert notes.
5. The recommended decision.

Decision options:

- Ship.
- Ship to a smaller audience.
- Hold for more review.
- Roll back.
- Add examples to the dataset.
- Rewrite the rubric.

## 8. Operating Cadence

```mermaid
flowchart TB
    Daily[Daily: inspect live issues and feedback]
    Weekly[Weekly: review queues and add dataset examples]
    Release[Per release: run offline eval and gate decision]
    Monthly[Monthly: review score domains and risk coverage]
    Daily --> Weekly --> Release --> Monthly --> Daily
```

A healthy cadence keeps evals close to delivery. It also keeps experts involved before risk becomes an incident.

## 9. Simple Definition Of Done

The evals loop is working when:

- Important interactions are traceable.
- Scores are understandable to non-engineers.
- Domain experts review high-risk cases.
- Reviewed examples become datasets.
- Offline experiments compare baseline and candidate behavior.
- Release decisions are based on evidence, not vibes.
