# LLM Evaluations: A Strategic Guide for Product & Delivery Managers

When integrating Large Language Models (LLMs) into production products, traditional software testing (unit tests, integration tests) is no longer sufficient. LLMs are non-deterministic — they can generate different outputs for the exact same input.

To bridge the gap between "it works safely on my laptop" and "it is safe for millions of customers," organizations must implement robust Evaluations (Evals). This guide outlines how Product Managers, Service Line Managers, and Delivery Leads should structure, measure, and scale LLM evaluations to ensure AI products remain safe, cost-effective, and useful.

For each process in this guide, use the course practice anchors:

| Process | Course example |
|---|---|
| Score design | [12-evaluations-scores](12-evaluations-scores/) and [Score Taxonomy](LLM-Evaluations-Score-taxonomy.md) |
| Choosing tests, rules, humans, or judges | [14-evaluation](14-evaluation/) and [docs/evaluation-decision-tree.md](docs/evaluation-decision-tree.md) |
| Annotation queue operation | [docs/annotation-queue-workshop.md](docs/annotation-queue-workshop.md) |
| Production feedback loop | [16-user-feedback-loop](16-user-feedback-loop/) and [docs/retail-observable-agent-runbook.md](docs/retail-observable-agent-runbook.md) |
| Guardrail lifecycle | [docs/guardrail-lifecycle-exercise.md](docs/guardrail-lifecycle-exercise.md) |

---

## 1. The Paradigm Shift: From "Tests" to "Scores"

In traditional software, Quality Assurance (QA) results in a binary **Pass** or **Fail**. In AI systems, outputs are rarely universally right or wrong; they exist on a spectrum. We evaluate this spectrum using **Scores**.

A **score** is a numeric or categorical value attached to an LLM Trace (a recorded execution of an entire LLM interaction, including prompt assembly, tool calls, and generation). PMs must decide what to score based on business objectives.

**Common score categories:**
- **Quality Metrics:** Helpfulness, Politeness, Conciseness, Adherence to Brand Tone
- **Safety Metrics:** Toxicity, Hallucination/Faithfulness (did it make things up?), PII leakage
- **Business Metrics:** Task completion, User conversion, Time-to-resolution

**A note on score design — flat scores vs. decomposed scores:** A single score like `compliance_risk: 0.4` tells you something is wrong but not what action to take. Mature evaluation systems decompose each judgment into three dimensions: a **verdict** (did the problem occur?), a **category** (what kind of problem?), and a **severity** (how bad?). This pattern — borrowed from security (CVSS), incident management (ITIL), and clinical assessment (ICD-10) — is what enables precise queue routing, SLA assignment, and escalation policy. The full decomposition pattern is documented in the [Score Taxonomy](LLM-Evaluations-Score-taxonomy.md#score-decomposition-pattern).

---

## 2. The Evaluation Taxonomy: The 5 Layers of Signal

You cannot manually read every LLM response in production. Instead, mature AI product teams build a layered "ladder" of evaluations to gather signal at scale.

### Level 1: Deterministic Guardrails (The Cheap Check)

**What it is:** Code-based, non-AI rules (Regex, word counting, JSON schema validation, profanity blocklists).

**Business Value:** Immediate, 100% reliable, and zero-cost. If your application expects a structured JSON payload and the LLM outputs a conversational paragraph, evaluating it further is a waste of time. It fails here instantly.

### Level 2: Explicit User Feedback (The North Star)

**What it is:** In-app thumbs-up/thumbs-down, 5-star ratings, or written feedback from the end-user.

**Business Value:** This is the highest quality signal because it comes directly from the customer. However, it is sparse — typically only 1–5% of users will leave explicit feedback.

**PM Action:** Automatically route any "thumbs down" or 1-star ratings directly into an Annotation Queue (see Level 5) so product teams can investigate the failure in real-time.

### Level 3: Implicit User Feedback (The Behavioral Check)

**What it is:** Session tracking and telemetry. Did the user copy the code snippet? Did they immediately delete the email draft the AI wrote? Did they abandon the workflow?

**Business Value:** Extremely high volume. Implicit behavior tells you if the LLM output was useful even if the user didn't click "thumbs up." If an LLM generates a summary and the user immediately rewrites it, the model failed.

**User interaction signals include:**
- User copies code snippet
- User immediately rewrites response
- User adds product to basket
- User clicks calculator or verification button
- User abandons workflow
- User accepts suggestion without modification

**Tooling:** These signals are typically captured by product analytics platforms — **Mixpanel**, **Heap**, **Amplitude**, or **PostHog**. If your product already uses one of these, your Level 3 instrumentation may largely exist already. The critical engineering work is **correlating each analytics event back to a Langfuse Trace ID**, so the behavioral signal becomes a score on the specific trace that produced the AI output.

**Integration pattern:** When your LLM generates a response, emit the Langfuse `traceId` as a property on the user-facing UI component (e.g., as a `data-trace-id` attribute or a session variable). When the user's analytics event fires (copy, rewrite, abandon), include that `traceId` in the event payload. A lightweight webhook or scheduled job then reads those events and calls the Langfuse Scores API to attach the behavioral score to the correct trace.

### Level 4: LLM-as-a-Judge (The Scalable Reviewer)

**What it is:** Using a powerful (and often more expensive) model, like GPT-4o or Claude 3.5 Sonnet, to actively grade the outputs of your primary application model.

**Business Value:** Highly scalable. You can configure a "Live Judge" to sample 10% of production traffic asynchronously. The Judge evaluates the trace against a specific rubric (e.g., "Score from 0–1 on whether this response is polite").

**Trade-offs:** LLM Judges cost money and can also hallucinate. They are best used as an early warning system rather than absolute ground truth.

### Level 5: Human-in-the-Loop & Annotation Queues (The Ground Truth)

**What it is:** Routing complex, low-confidence, or highly sensitive traces to an Annotation Queue where human domain experts manually review and score them.

**Business Value:** Expensive, slow, but absolutely mandatory. Humans are the ultimate arbiters of quality.

**How it works:** A PM or Domain Expert logs into the observability platform (like Langfuse), opens the Queue, and reviews traces that runtime evaluators or feedback flagged as problematic. They manually attach scores, rationales, and corrected references. Those reviewed examples become **dataset candidates**; the accepted set is then frozen as a **dataset version** for experiments.

---

## 3. The Lifecycle: Offline vs. Online Evals

Product Managers must intimately understand the difference between testing a model before it ships versus monitoring it after it goes live.

### Offline Evaluations (Experimentation & CI/CD)

Before a new prompt, model, or RAG pipeline goes to production, you run an **Experiment.**

1. **The Golden Dataset Version:** The PM curates dataset candidates from the Annotation Queue, then freezes a fixed dataset version (e.g., 200 historically tricky customer queries and their ideal responses) for comparison.

2. **Baseline vs. Candidate:** You run your existing production system (the Baseline) against the dataset, and then run your proposed change (the Candidate) against the exact same dataset.

3. **Regression Testing:** Does moving from GPT-3.5 to GPT-4o improve the "Accuracy" score by 15%, but increase latency by 2 seconds? Does a new prompt accidentally increase "Hallucinations"?

**The PM Rule:** Never allow engineering to merge a prompt change without an Experiment report showing the Candidate metrics compared to the Baseline metrics.

### Online Evaluations (Production Monitoring)

Once a model is live, the environment is unpredictable. Online evals ensure ongoing health.

1. **Asynchronous Scoring:** Live Judges (Level 4) evaluate traffic in the background without slowing down the user experience.

2. **Continuous Triaging:** PMs use Annotation Queues as a daily/weekly ritual. Reviewing the worst-performing production traces is how you discover edge cases and missing context in your prompts.

### Runtime Judges vs Offline Judges (Operating Model)

PMs should explicitly separate judge purpose and ownership:

- **Runtime judges** are operational controls. They score live traces and route work to queues with SLA-bound owners.
- **Offline judges** are release controls. They score experiment run items and determine whether candidate changes pass CI gates.

| Judge mode | Primary decision | Typical owners | Action outcome |
|---|---|---|---|
| Runtime | "Who must act now?" | Support, compliance, finance, engineering | Queue routing, alerts, escalations |
| Offline | "Can we ship this change?" | PM, ML/platform, release owner | Promote candidate or block release |

If this distinction is not explicit, teams often overload one queue, blur accountability, and miss either SLAs (runtime) or regressions (offline).

---

## 4. Measuring ROI, Risk, and Trade-offs

Evaluating LLMs is at the heart of AI ROI. You must balance the "Iron Triangle" of AI: **Quality vs. Cost vs. Latency**.

### Cost Optimization

The most powerful models are expensive. Evals allow PMs to prove that a cheaper, smaller model (like GPT-4o-mini) can achieve a 95% comparable "Helpfulness" score to a flagship model on a specific task, saving the business thousands of dollars.

### Latency Management

Complex agentic workflows (where LLMs talk to other LLMs) can take 15–30 seconds. Implicit Evals (Level 3) will tell you exactly at what second mark your users drop off and abandon the session. Product analytics tools such as **Heap**, **Mixpanel**, or **Amplitude** can make that abandonment point visible through funnels, session replay, and behavioral event analysis — pair that with Langfuse trace timings to pinpoint which LLM call in your pipeline is the bottleneck.

### Risk Mitigation & Compliance

If your product handles sensitive data, Level 1 (Guardrails) and Level 4 (LLM Judges) act as compliance enforcers. If a trace violates a PII rule, the LLM Judge can flag it for immediate audit, ensuring you have a paper trail of automated governance.

---

## 5. When to Invest in Which Level

| Signal | Investment Level | Why |
|---|---|---|
| High brand risk (safety advice, medical info, legal guidance, regulated domain) | High | One bad answer can cause legal exposure. Invest in judges + human review. |
| High user volume (millions of requests/day) | Medium-High | You can't review every trace manually. Invest in scalable evaluation (judges, thresholds, automated routing). |
| Low user volume (hundreds/day, specialized users) | Medium | Hand-pick 20–30 exemplar traces for judges to learn from. Manual review when uncertain. |
| Mission-critical task (single trace failure causes downstream crisis) | High | Invest in multi-layer eval: guardrails + judges + human review. |
| Experimental stage (MVP, proof of concept) | Low | Start with user feedback + basic judge. Get real data before over-engineering. |

---

## Executive Summary

Managing AI products is fundamentally different from managing traditional software. It is less about writing deterministic requirements and more about specifying behavioral boundaries and measuring them continuously.

By defining strict evaluation rubrics, curating Golden Datasets, and utilizing automated Annotation Queues, management teams can confidently ship AI features that scale securely, cost-effectively, and safely.

The path forward:

1. **Start with Level 2 & 3** (user feedback + implicit signals). They're free or cheap and invaluable. If you already have Mixpanel, Heap, or Amplitude deployed, you likely have Level 3 signals today — the work is routing them into your eval pipeline via Trace IDs.
2. **Add Level 4** (LLM judges) once you have 100+ reviewed examples to train the judge on your rubric.
3. **Scale Level 5** (human review) as risk and volume increase. Budget for a part-time domain expert to review the Annotation Queue weekly.
4. **Retrofit Level 1** (guardrails) based on failures you see in production. Don't over-engineer rules before you know what fails.
5. **Measure continuously.** Monthly scorecards showing quality trends, cost per request, and compliance violations are your north star.
