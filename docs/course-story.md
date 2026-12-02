# Course Story: Who Is Here And Why It Matters

Read this before the hands-on lessons if the course feels like many separate examples. The examples are one story.

You are learning how an outdoor-gear retailer would build and operate an observable AI assistant. The assistant is called Flo. Flo works for Northwind Outfitters, a fictional online outdoor-gear retailer used throughout the course. Flo answers support and product questions, uses tools when account-like information is needed, avoids personalised safety advice, and leaves evidence behind in Langfuse so a real team can review and improve the system.

## The Goal Of The Course

The goal is not only to "send traces to Langfuse".

The goal is to understand the full operating loop:

```text
client asks -> agent answers -> Langfuse records -> user gives feedback -> team reviews -> good examples become datasets -> experiments test changes -> CI blocks bad releases
```

By the end, you should be able to explain how a company moves from one observed answer to a safer future release.

## The Main Actors

| Actor | Simple meaning | Role in the story |
|---|---|---|
| Learner | You. | Runs each lesson and checks the evidence in Langfuse. |
| Client | The person asking Flo a question. | Creates the real-world need: support, product explanation, account lookup, or escalation. |
| Flo | The Northwind assistant. | Answers questions, uses tools, and must stay inside compliance boundaries. |
| Northwind Outfitters | The retail domain. | Gives the course realistic rules: the returns window, delivery options, pre-order lead times, prices, and no personalised safety advice. |
| Langfuse | The observability and evaluation system. | Stores traces, scores, datasets, experiments, prompts, and review queues. |
| Support reviewer | A human operator. | Reviews bad or uncertain answers and decides what needs fixing. |
| Compliance reviewer | A human risk owner. | Reviews advice-boundary, PII, or policy-sensitive cases. |
| Engineer | The builder. | Fixes prompts, tools, routing, tests, and CI gates. |
| Product or delivery lead | The release decision owner. | Decides whether evidence is good enough to ship. |

## The Main Objects

| Object | Simple meaning | Why it exists |
|---|---|---|
| Trace | The full record of one interaction. | Lets the team answer: what happened? |
| Observation | One step inside a trace. | Shows agent work, tool calls, model calls, or guardrails. |
| Session | A group of related traces. | Shows the whole client journey, not only one message. |
| User ID | The client or account identity used for grouping. | Helps support and risk teams find affected users. |
| Score | A judgement attached to a trace or observation. | Turns quality, risk, or outcome into something measurable. |
| Score config | The definition of a score. | Keeps humans, code, and dashboards using the same rubric. |
| Annotation queue | A human review worklist. | Sends selected traces to the right reviewer. |
| Dataset item | One reusable example. | Saves an important question and expected answer for future tests. |
| Dataset | A collection of dataset items. | Lets experiments replay important examples after changes. |
| Experiment | A run of the current agent against a dataset. | Compares prompt, model, or tool changes before release. |
| CI gate | A release check. | Fails the build when quality or safety drops below the bar. |
| Prompt label | A release pointer like `production`, `staging`, or `canary`. | Controls which prompt version is live or being tested. |

## What Is `user-approved-responses`?

`user-approved-responses` is the lesson 16 dataset.

In plain English, it means:

> "These are answers a user approved, saved so future versions of Flo must keep handling them well."

It is not just storage. It is the bridge from feedback to release safety.

The story is:

1. Flo answers a Northwind question.
2. Langfuse records the trace.
3. The user clicks thumbs up.
4. The answer is added to `user-approved-responses`.
5. Later, an experiment replays those saved questions.
6. A CI gate fails if the new prompt, model, or tool behavior performs worse.

This is why the dataset matters: it turns a good production moment into future regression evidence.

## The Story Arc By Lesson Group

| Course section | Story step | What the learner should understand next |
|---|---|---|
| Setup | Prepare the stage. | The same local Langfuse project receives all evidence. |
| Lessons 01-05 | Make work visible. | Traces, spans, and generations show what the app did. |
| Lessons 06-07 | Move prompts into operations. | Prompt versions and labels matter because prompts are release artifacts. |
| Lessons 08-10 | Make agents inspectable. | Tools, frameworks, and multi-agent workflows need structured trace evidence. |
| Lesson 11 | Add safety before the user relies on output. | Online guardrails can allow, warn, or block. |
| Lessons 12-14 | Measure quality. | Scores, human feedback, judges, and batch evals answer different questions. |
| Lesson 15 | Add production context. | User, session, cost, and guardrail metadata decide routing and priority. |
| Capstone prep | Connect the parts. | Trace -> score -> dataset -> experiment -> CI is one loop. |
| Lesson 16 | Close the feedback loop. | User feedback becomes dataset evidence and release gates. |
| 99-ticket-project | Practice the production pattern. | The same loop applies to tickets, PII, cost, async eval, and CI. |

## What Comes Next After Each Big Moment

| Moment | What it means | Next step |
|---|---|---|
| You created a trace. | You can see one interaction. | Add user/session metadata so it belongs to a journey. |
| You attached feedback. | You know whether the user liked the answer. | Route weak or risky traces to review. |
| A trace entered a queue. | A human can inspect it. | Decide whether the case should become dataset evidence. |
| A case entered a dataset. | Future versions can be tested against it. | Run judge calibration and experiments. |
| An experiment ran. | You compared current behavior against saved evidence. | Use CI to block regressions. |
| CI failed. | The change is not safe enough to ship. | Fix the prompt/tool/evaluator or roll back the prompt label. |
| CI passed. | The evidence meets the current bar. | Promote carefully, monitor sampled production traces, and keep reviewing queues. |

## How To Read The Course

Do not treat each folder as a disconnected demo. Treat each folder as one chapter in the same operating model.

When you finish a lesson, ask:

- What new evidence did this create in Langfuse?
- Who would use that evidence in a real retail team?
- What is the next operational decision this evidence enables?
- Does this protect the current user, a future release, or both?

For the full command-by-command operating path, continue with [retail-observable-agent-runbook.md](retail-observable-agent-runbook.md).
