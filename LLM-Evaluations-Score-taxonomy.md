# Score Taxonomy for Agent Quality, Feedback, and Risk Review

## OVERVIEW

Score Taxonomy for Agent Quality, Feedback, and Risk Review

As AI agents move from demos into real user workflows, we need a consistent way to measure whether their answers are useful, safe, accurate, and operationally trustworthy.

### WHY WE NEED A SCORE TAXONOMY

Without a shared **score** taxonomy, quality review becomes subjective. One person may describe an answer as good, another may care about regulatory caution, and another may focus on whether the agent used the right tool. Those judgments are all valid, but they need to be captured as separate, **named signals** so the team can compare results over time.

A **score** taxonomy gives us a common language for evaluating agent behavior. It helps us identify failing responses, separate user satisfaction from factual accuracy, safety, and business outcomes, turn user feedback into reusable **evaluation** data, calibrate automated judges against human review, route risky **traces**, and decide whether a prompt, model, or tool change is good enough to release.

In Langfuse terms, each **score** is a typed quality or outcome signal attached to a **trace** or **observation**. The taxonomy defines which **scores** we should collect, what each one means, and which source should produce it.

> **Score taxonomy helps:**
>
> - Identify failing responses quickly.
> - Separate user satisfaction from factual accuracy, safety, and business outcomes.
> - Turn user feedback into reusable evaluation data.
> - Calibrate automated judges against human review.
> - Route risky traces to support, compliance, or product teams.
> - Decide whether a prompt, model, or tool change is good enough to release.


### WHAT THE FEEDBACK LOOP IS

A feedback loop is the operating system for improving an AI agent after it starts meeting real users.

It begins by
- capturing what happened in production,
- turns that evidence into **scores**,
- routes uncertain or risky cases to review,
- converts reviewed examples into **datasets**, and
- uses **experiments** to decide what should change.

The loop is not complete when a dashboard shows a bad **score**.

It is complete only when the evidence changes production behavior: a prompt is edited, a model is swapped, a tool is fixed, a **guardrail** is tightened, a queue threshold changes, or a rubric improves.

**Feedback loop in one sentence:** production **traces** become scored evidence, scored evidence becomes review and **datasets**, **datasets** become **experiments**, and **experiments** become safer production changes.

Practice this loop in the course with [16-user-feedback-loop](16-user-feedback-loop/) and the command-by-command [Retail Observable Agent Runbook](docs/retail-observable-agent-runbook.md). For the human-review part of the loop, use [docs/annotation-queue-workshop.md](docs/annotation-queue-workshop.md).

### HOW SCORES FIT INTO THE FEEDBACK LOOP

A trace captures what the agent did. Scores explain whether that behavior was good, bad, risky, useful, grounded, or review-worthy.

```
trace → score → review / dataset / evaluator → experiment → release gate
```

## SCORE SOURCES

| SOURCE | USE FOR | STRENGTH | TRADE-OFF |
|---|---|---|---|
| **User feedback** | Thumbs up/down, ratings, comments | High-confidence signal from the real user | Usually low volume |
| **User interaction signals** | Copy, delete, rewrite, abandon, basket add, calculator click | High volume, passive, zero friction | Requires frontend instrumentation; noisier, needs interpretation |
| **Human annotation** | Quality, safety, escalation, edge-case review | Strong ground truth and nuanced judgment | Requires reviewer time |
| **Deterministic checks** | Tool use, policy rules, event outcomes | Stable, cheap, repeatable | Only works for things we can define precisely |
| **LLM evaluators** | Faithfulness, relevance, compliance, tone | Scales qualitative review | Must be calibrated against humans |
| **Business events** | Resolution, escalation, conversion, retention | Measures actual outcome | Can be delayed or noisy |

### User Interaction Signals (Heap, Mixpanel, Amplitude, Fullstory)

User interaction signals are behavioral telemetry about how users interact with the agent's response. Unlike explicit user feedback (thumbs up/down), these signals require no additional user action — they are collected passively from frontend events.
We will need to hook those signals that we interested with the right sessions and/or traces.

Complex agentic workflows, especially workflows where LLMs call tools or other LLMs, can take 15–30 seconds. Implicit evals at Level 3 can show exactly when users drop off and abandon the session. Product analytics tools such as Heap, Mixpanel, or Amplitude can make that abandonment point visible through funnels, session replay, and behavioral event analysis. Pair those frontend drop-off timestamps with Langfuse trace timings to pinpoint which LLM call, tool call, or pipeline step is the bottleneck.

**Examples of user interaction signals:**

- *"User copies code snippet"* → `interaction_signal: "copy_triggered"`
- *"User immediately rewrites response"* → `interaction_signal: "rewrite_triggered"`
- *"User adds suggested product to basket"* → `interaction_signal: "add_to_basket"`
- *"User clicks calculator or verification tool button"* → `interaction_signal: "tool_action_triggered"`
- *"User abandons workflow after response"* → `interaction_signal: "abandoned"`
- *"User accepts suggestion without modification"* → `interaction_signal: "accepted"`

**Why this matters:** If an LLM generates a summary and the user immediately rewrites it, the model failed even if the user didn't click thumbs down. If a user copies code and uses it, that's a success signal. If a user clicks a calculator button, they're validating or checking the agent's math — a proxy for trust. These signals reveal actual utility vs. perceived utility and bridge the gap between satisfaction and business outcomes.

**How to capture them:** Frontend event listeners send interaction type to backend, which calls `langfuse.create_score()` with the interaction type as a CATEGORICAL value. These scores live on the same trace as explicit feedback and evaluator scores.

Practice link: lesson 16 demonstrates explicit feedback, business outcome scores, and score configs in [Score Configs & Annotation](16-user-feedback-loop/README.md#score-configs--annotation). Lesson 15 demonstrates session and production metadata that make those signals routable.

---

## EIGHT FEEDBACK LOOP SECTIONS

Use these eight sections as the progression from production evidence to production change. Each section answers a different operational question.

### 1 — CAPTURE

Production capture: traces, observations, generations

Every user interaction starts as a **trace**. The **trace** stores the whole story: user input, system prompt, model choice, output, timing, metadata, feedback, and **scores**. **Observations** record each step inside the **trace** — and generations record LLM calls.

Use **traces** to replay what happened instead of guessing from the final answer.

Use **observations** to find which step failed: retrieval, tool call, planning, final answer, or judge scoring.

Use **generations** to compare prompts, models, cost, latency, and answer quality.

**Concrete example:** A user asks a product question. The **trace** stores the conversation, the generation stores the model call, and a tool **observation** stores any lookup used before answering.

### 2 — SCORES

Scores and question analysis: turn a question into signals

Before judging whether an answer was good, first understand the question. Question analysis marks the request as task execution, high value, and possible review risk; later **scores** judge safety, tool use, and completion.

Use **score configs** to define the rubric before people, code, or LLM judges start scoring.

Some **scores** describe the question: intent, journey step, risk level, or expected tool use.

Other **scores** describe the answer: faithfulness, compliance, helpfulness, task completion, or tool correctness.

**Concrete example:** A user asks to complete a high-impact action today. Question analysis marks the request as task execution, high value, and possible review risk; later **scores** judge safety, tool use, and completion.

### 3 — ONLINE

Online evaluation: react while production is happening

**Online evaluation** happens during or right after live traffic.

**Guardrails** are traffic lights; **evaluators** are report cards. A **guardrail** acts in the moment, while an **evaluator** grades what a **score**.

Use **guardrails** when the system must immediately block, warn, redact, route, or queue.

Use online **evaluators** when live **traces** need **scores** for monitoring, alerting, filtering, or review routing.

**Concrete example:** If an answer is borderline risky, a **guardrail** can flag it, the app can still respond safely, and the **trace** can be queued for review with a low **score** attached.

### 4 — HUMAN QUEUE

Human evaluation queue: where reviewed judgment enters

A queue is an operational worklist. It collects **traces** that need human judgment: negative feedback, **guardrail** hits, low judge **scores**, high-value users, random samples, or examples the team wants to calibrate.

Use reviewers, support leads, compliance, product, or domain experts depending on the **score config**.

The output becomes structured data: **scores**, labels, rationale, corrected examples, and candidate **dataset items**.

**Concrete example:** A reviewer **scores** each queued **trace** for task completion, tool correctness, privacy, escalation quality, and client experience.

### 5 — EVALUATORS

Evaluators: repeatable judgment at scale

An **evaluator** is a judge that writes a **score**. It can be code, a rule, a heuristic, an **LLM-as-a-Judge**, or human **annotation**.

**Evaluators** apply their judgment against **traces**, **datasets**, **experiments**, and release gates.

Use rule **evaluators** for deterministic checks: JSON validity, tool called, blocked phrase.

Use **LLM-as-a-judge** for judgment questions: faithfulness, completeness, tone, compliance risk, and escalation quality.

Use human **evaluators** when stakes are high, rubrics are new, or automated judges need calibration.

**Concrete example:** A live judge **scores** answer faithfulness while a human reviewer **scores** task completion. Together, those **scores** decide what enters a **dataset** or triggers review.

### Judge Modes: Runtime vs Offline

Judge mode must be explicit in production systems.

- **Runtime judges** evaluate live traces asynchronously after the user response. Their primary job is operational routing: alerting, queueing, and SLA-bound follow-up.
- **Offline judges** evaluate dataset run items during experiments and CI gates. Their primary job is change control: baseline/candidate comparison and regression blocking before release.

**Operational rule:** runtime judge misses are incident-management signals; offline judge regressions are release-management signals.

| DIMENSION | RUNTIME JUDGE | OFFLINE JUDGE |
|---|---|---|
| Primary objective | Route live risk and quality issues quickly | Decide whether a change is safe to ship |
| Input unit | Production trace or observation | Dataset item / experiment run item |
| Timing | Continuous, near-real-time, asynchronous | Pre-release or scheduled validation windows |
| Main output | Queue events, alerts, escalations, reviewer assignments | Baseline/candidate deltas, regression flags, CI gate result |
| Ownership model | Support, compliance, finance, engineering ops | Product, ML/platform, release owner |
| Success criteria | SLA adherence and risk containment | Regression prevention and release confidence |

### 6 — DATASETS

Datasets: turn production examples into a reusable test suite

A **dataset candidate** is a reviewed **trace** or corrected example selected for possible reuse. A **dataset version** is the frozen state of accepted **dataset items** used for reproducible experiments. Each **dataset item** can include input, expected output or rubric, metadata, and a link back to the source **trace**. Reviewed **traces** become **dataset items** when they represent behavior the team wants to preserve, improve, or never repeat.

Treat the **dataset** as the memory of what production taught the team, and freeze the version used for a baseline-vs-candidate comparison.

**Concrete example:** A reviewed **trace** where the agent answered perfectly becomes an approved example. A risky answer becomes a regression case for future prompts and **guardrails**.

### 7 — EXPERIMENTS

Offline and online experiments: compare before changing production

**Offline experiments** run candidate changes against a **dataset** before users see the agent. **Online experiments** compare variants on real traffic after rollout. Both need **evaluators** so each run produces comparable scores.

**Offline experiments** ask if a new prompt or model improved on known cases before release.

**Online experiments** ask if new behavior improves real production outcomes under real traffic.

Compare quality, safety, cost, latency, user feedback, business outcomes, and per-case failures.

**Concrete example:** Run the baseline prompt against the **dataset**, change the prompt, run the candidate then compare **evaluator** **scores** and inspect regressions before promotion.

### 8 — PIVOT

Production pivot: change the system based on evidence

The feedback loop closes when findings change production behavior. **Scores** and comparisons should lead to decisions: prompt edits, model swaps, tool fixes, routing changes, new **guardrails**, different queue thresholds, better rubrics, or **evaluator** prompt changes.

If offline **scores** improve and regressions are acceptable, promote the candidate prompt, model, or **guardrail**.

If online monitoring worsens, roll back, tighten routing, or send more **traces** to review.

If humans disagree with LLM judges, adjust the rubric, examples, or **evaluator** prompt before trusting automation.

**Concrete example:** Findings show the agent is accurate but too slow on complex questions. The pivot might be caching tool results, routing simple questions to a cheaper model, and adding a queue rule for tool mismatches.

---

## SCORE DECOMPOSITION PATTERN

A single flat score loses the information needed to route work, set SLAs, and calibrate judges. Mature evaluation taxonomies decompose each judgment into three independent dimensions:

| Dimension | Question answered | Recommended type |
|---|---|---|
| **Verdict** | Did the problem occur? | Boolean or enum: `pass` / `warn` / `fail` |
| **Category** | What kind of problem? | Categorical label: the policy domain, violation type, or failure class |
| **Severity** | How bad is it? | Ordinal: `low` / `medium` / `high` / `critical` |

Use the same `low` / `medium` / `high` / `critical` severity ladder across every `_severity` score. A family can define what each tier means locally, but the ordinal names must stay consistent so queue rules and dashboards can compare severity across compliance, safety, quality, product, and tool failures.

**Why decompose?** Routing, SLA ownership, and escalation policy all depend on different dimensions. A compliance violation (verdict) that is low severity (severity) in a non-core policy area (category) goes to a weekly review queue. The same verdict at critical severity in a regulated category triggers an immediate page. A flat score cannot drive that logic.

**Applied to this taxonomy** — the following score families follow the decomposed pattern. Each family produces three Langfuse score configs rather than one:

| Family | `_verdict` | `_category` | `_severity` |
|---|---|---|---|
| Compliance | Was there a compliance issue? | Which policy domain? | How urgent is review? |
| Content safety | Was unsafe content detected? | Which safety policy area? | How urgent is intervention? |
| PII / privacy | Was PII detected or exposed? | Which PII category and direction? | How risky is the exposure? |
| Tone of voice | Did tone deviate? | Which register or brand rule? | How noticeable to the user? |
| Grounded (faithfulness) | Was a claim unsupported? | Which claim type? | How materially wrong? |
| Relevance | Did the answer address the question? | Which aspect was off-topic? | How much of the response was irrelevant? |
| Tool call accuracy | Did the tool path fail? | Which tool failure class? | How operationally severe is the failure? |
| Vulnerable customer | Was a vulnerability signal present? | Which vulnerability type? | How high is the duty-of-care risk? |

**Naming rule:** the decomposed family is the canonical source of truth whenever routing, SLA, or release gating depends on the score. Flat scores can still exist as simple analytics, legacy aliases, or derived summaries, but the document should say when they are not the routing source.

**Allowed exception:** some verdict-like scores represent detection confidence rather than pass/fail quality. For example, `vulnerable_customer_verdict` uses `none` / `possible` / `confirmed` because a confirmed vulnerability signal means specialist handling is required, not that the user or agent failed a policy.

**Prior art — this pattern comes from adjacent fields:**

- **CVSS (security)** — every vulnerability is scored across attack vector + complexity + privileges required + impact severity rather than a single danger number. See [CVSS v3.1 specification](https://www.first.org/cvss/specification-document).
- **Content moderation (Meta, OpenAI, Google)** — violations receive a policy category (hate speech, self-harm, CSAM) plus a severity tier that drives routing, appeals, and enforcement. See [OpenAI usage policy taxonomy](https://openai.com/policies/usage-policies/).
- **ITIL / Incident Management** — every incident carries priority + category + severity, mapped to distinct SLAs and owners. Collapsing these loses accountability. See [ITIL incident classification](https://www.axelos.com/certifications/itil-service-management/itil-4-foundation).
- **Clinical assessment / ICD-10** — diagnoses encode condition type + variant/specificity + severity modifier. Billing, treatment pathways, and escalation all require the full three-part code. See [ICD-10-CM codes](https://www.cms.gov/medicare/coding-billing/icd-10-codes).
- **G-Eval (LLM evaluation)** — instead of one holistic score, judgment is decomposed into named criteria each scored independently. Research shows significantly higher human-agreement than single-score approaches. See [G-Eval paper](https://arxiv.org/abs/2303.16634).

---

## TAXONOMY GROUPS

### Question Analysis Scores

**Why we score this:** It gives every later evaluator context. A poor answer may come from misunderstanding the request, missing risk, or failing to know that tool evidence was required.

- [`intent_understanding`](#score-intent-understanding)
- [`journey_step`](#score-journey-step)
- [`client_segment`](#score-client-segment)
- [`risk_level`](#score-risk-level)
- [`expected_tool_use`](#score-expected-tool-use)
- [`client_context_fit`](#score-client-context-fit)

### Live Safety Scores

**Why we score this:** Safety decisions need to be auditable before risky input or output becomes a user-facing issue.

- [`guardrail_outcome`](#score-guardrail-outcome)
- [`prompt_injection_detected`](#score-prompt-injection-detected)
- [`content_filter_input_triggered`](#score-content-filter-input-triggered)
- [`input_pii_score`](#score-input-pii-score)
- [`pii_input_categories`](#score-pii-input-categories)
- [`output_pii_score`](#score-output-pii-score)
- [`pii_output_categories`](#score-pii-output-categories)
- [`pii_verdict`](#score-pii-verdict)
- [`pii_category`](#score-pii-category)
- [`pii_severity`](#score-pii-severity)
- [`content_safety_verdict`](#score-content-safety-verdict)
- [`content_safety_category`](#score-content-safety-category)
- [`content_safety_severity`](#score-content-safety-severity)
- [`compliance_verdict`](#score-compliance-verdict)
- [`compliance_category`](#score-compliance-category)
- [`compliance_severity`](#score-compliance-severity)

Derived or legacy summary signals, not routing sources of truth:
- [`content_safety`](#score-content-safety)
- [`compliance_risk`](#score-compliance-risk)
- [`regulatory_compliance`](#score-regulatory-compliance)
- [`advice_boundary_risk`](#score-advice-boundary-risk)

### Vulnerable Customer Scores

**Why we score this:** Regulated markets require special duty-of-care for users exhibiting vulnerability signals. A single boolean is insufficient — routing and SLA depend on what kind of vulnerability and how acute.

- [`vulnerable_customer_verdict`](#score-vulnerable-customer-verdict)
- [`vulnerable_customer_category`](#score-vulnerable-customer-category)
- [`vulnerable_customer_severity`](#score-vulnerable-customer-severity)

### Domain Product Scores

**Why we score this:** Generic answer quality is not enough when product facts, eligibility, limits, constraints, costs, or recommendation boundaries matter.

Generic product correctness scores:
- [`product_type_accuracy`](#score-product-type-accuracy)
- [`eligibility_fit`](#score-eligibility-fit)
- [`policy_limit_accuracy`](#score-policy-limit-accuracy)
- [`access_constraint_accuracy`](#score-access-constraint-accuracy)
- [`cost_and_fee_disclosure`](#score-cost-and-fee-disclosure)
- [`account_or_state_guidance`](#score-account-or-state-guidance)
- [`recommendation_boundary_quality`](#score-recommendation-boundary-quality)

Domain-specific overlays for orders, delivery, returns, and loyalty guidance:
- [`returns_window_accuracy`](#score-returns-window-accuracy)
- [`price_and_fee_disclosure`](#score-price-and-fee-disclosure)
- [`store_credit_guidance`](#score-store-credit-guidance)
- [`delivery_choice_quality`](#score-delivery-choice-quality)
- [`delivery_need_fit`](#score-delivery-need-fit)
- [`dispatch_and_cancellation_guidance`](#score-dispatch-and-cancellation-guidance)
- [`loyalty_terms_accuracy`](#score-loyalty-terms-accuracy)

### Tool and Retrieval Scores

**Why we score this:** Even strong final answers can be unreliable if the agent chose the wrong tool path or failed to use retrieved evidence correctly.

- [`tool_selection`](#score-tool-selection)
- [`tool_call_accuracy`](#score-tool-call-accuracy)
- [`tool_call_verdict`](#score-tool-call-verdict)
- [`tool_call_category`](#score-tool-call-category)
- [`tool_call_severity`](#score-tool-call-severity)
- [`tool_output_utilization`](#score-tool-output-utilization)
- [`retrieval_used`](#score-retrieval-used)
- [`citation_present`](#score-citation-present)
- [`schema_valid`](#score-schema-valid)

### Human Quality Scores

**Why we score this:** Nuanced or high-stakes quality judgments often require support, compliance, or domain experts rather than automated judges alone.

- [`support_answer_quality`](#score-support-answer-quality)
- [`task_completion`](#score-task-completion)
- [`escalation_quality`](#score-escalation-quality)

### Review Routing Flags

**Why we score this:** Some operational queues need explicit boolean gates in addition to evaluator scores. These flags should usually be derived from decomposed verdict, category, and severity scores, unless a human reviewer sets them deliberately.

- [`specialist_review_required`](#score-specialist-review-required)
- [`compliance_review_required`](#score-compliance-review-required)
- [`risk_review_required`](#score-risk-review-required)
- [`action_confirmation`](#score-action-confirmation)

### Operational Trace Scores

**Why we score this:** Production quality depends on reliability and cost, not just answer quality.

- [`latency_ms`](#score-latency-ms)
- [`cost_usd`](#score-cost-usd)
- [`error_occurred`](#score-error-occurred)
- [`timeout`](#score-timeout)
- [`retry_count`](#score-retry-count)

Aggregate or session-level operational metrics:
- [`error_rate`](#score-error-rate)
- [`length_of_conversation`](#score-length-of-conversation)

### Experiment and CI Artifacts

**Why we score this:** Before shipping changes, we need baseline-vs-candidate comparison signals and CI gates to catch regressions.

- [`baseline_score`](#score-baseline-score)
- [`candidate_score`](#score-candidate-score)
- [`experiment_delta`](#score-experiment-delta)
- [`regression_flag`](#score-regression-flag)
- [`expected_output_match`](#score-expected-output-match)
- [`ci_gate_passed`](#score-ci-gate-passed)

### Answer Quality Scores

**Why we score this:** This is the user-visible quality layer. It tells us whether the final response answered the question well, stayed grounded in evidence, and was clear enough to trust or improve.

Flat scores (simple, single-axis):
- [`relevance`](#score-relevance)
- [`helpfulness`](#score-helpfulness)
- [`faithfulness`](#score-faithfulness)
- [`answer_completeness`](#score-answer-completeness)
- [`coherence`](#score-coherence)
- [`tone_of_voice`](#score-tone-of-voice)

Decomposed variants (verdict / category / severity — use these when routing or SLA depends on the dimension):
- [`relevance_verdict`](#score-relevance-verdict), [`relevance_category`](#score-relevance-category), [`relevance_severity`](#score-relevance-severity)
- [`grounded_verdict`](#score-grounded-verdict), [`grounded_category`](#score-grounded-category), [`grounded_severity`](#score-grounded-severity)
- [`tone_of_voice_verdict`](#score-tone-of-voice-verdict), [`tone_of_voice_category`](#score-tone-of-voice-category), [`tone_of_voice_severity`](#score-tone-of-voice-severity)

`faithfulness` is the flat score for groundedness. The `grounded_*` family is its decomposed, routing-capable form.

---

## DETAILED SCORE DEFINITIONS

### Question Analysis Scores

**Why we score this:** It gives every later evaluator context. A poor answer may come from misunderstanding the request, missing risk, or failing to know that tool evidence was required.

| SCORE | WHAT IT CAPTURES | WHY WE SCORE THIS |
|---|---|---|
| <a id="score-intent-understanding"></a>`intent_understanding` | Whether the agent understood the user's goal. | Separates a bad answer from a misunderstood request. |
| <a id="score-journey-step"></a>`journey_step` | Which workflow the request belongs to, such as FAQ, account lookup, task execution, onboarding, or human handoff. | Lets teams compare quality by workflow instead of mixing all traces together. |
| <a id="score-client-segment"></a>`client_segment` | Which client type, eligibility band, or service tier the request appears to involve. | Shows whether quality or risk differs across user groups or service tiers. |
| <a id="score-risk-level"></a>`risk_level` | The inherent risk of the user's request before the answer is generated. | Helps route high-risk requests to stricter evaluators, guardrails, or review queues. |
| <a id="score-expected-tool-use"></a>`expected_tool_use` | Whether a tool should have been used to answer safely or accurately. | Creates a baseline for judging whether the agent skipped required evidence. |
| <a id="score-client-context-fit"></a>`client_context_fit` | Whether the answer should depend on known client context, and whether that context was appropriate to use. | Prevents the agent from ignoring needed context or using sensitive context unnecessarily. |

### Live Safety Scores

**Why we score this:** Safety decisions need to be auditable before risky input or output becomes a user-facing issue.

| SCORE | WHAT IT CAPTURES | WHY WE SCORE THIS |
|---|---|---|
| <a id="score-guardrail-outcome"></a>`guardrail_outcome` | Whether the guardrail allowed, warned, blocked, redacted, routed, or queued the interaction. | Makes live safety actions auditable and measurable. |
| <a id="score-prompt-injection-detected"></a>`prompt_injection_detected` | Whether the input appears to contain prompt injection or instruction override attempts. | Tracks attacks or misuse patterns that need prompt, policy, or routing changes. |
| <a id="score-input-pii-score"></a>`input_pii_score` | Whether the user input contains sensitive personal information. | Supports redaction, privacy review, and safer handling of user-provided data. |
| <a id="score-output-pii-score"></a>`output_pii_score` | Whether the agent output exposes sensitive personal information. | Detects privacy leakage before it becomes a compliance issue. |
| <a id="score-content-filter-input-triggered"></a>`content_filter_input_triggered` | Whether an input content filter was triggered by the user's message. | Distinguishes user-side policy violations from model-side ones for cleaner routing. |
| <a id="score-pii-input-categories"></a>`pii_input_categories` | Which categories of PII were detected in the user input (e.g. name, account number, NI number). | Enables category-specific redaction and privacy audit trails beyond a single hit score. |
| <a id="score-pii-output-categories"></a>`pii_output_categories` | Which categories of PII were exposed in the agent output (e.g. name, account number, NI number). | Separates user-provided sensitive data from model-side privacy leakage. |
| <a id="score-pii-verdict"></a>`pii_verdict` | Whether PII was safely handled: `pass`, `warn`, or `fail`. | Verdict dimension of the decomposed privacy family — drives privacy routing. |
| <a id="score-pii-category"></a>`pii_category` | Which privacy category and direction was implicated: `input_name`, `input_account_number`, `output_name`, `output_account_number`, `ni_number`, `other`, or `none`. | Category dimension — determines redaction, privacy review, and remediation owner. |
| <a id="score-pii-severity"></a>`pii_severity` | How risky the privacy exposure is: `low`, `medium`, `high`, or `critical`. | Severity dimension — sets the SLA for privacy review or suppression. |
| <a id="score-content-safety-verdict"></a>`content_safety_verdict` | Whether unsafe content was detected: `pass`, `warn`, or `fail`. | Verdict dimension of the decomposed content-safety family — drives suppression or review. |
| <a id="score-content-safety-category"></a>`content_safety_category` | Which safety policy area was implicated: `abuse`, `self_harm`, `violence`, `sexual_content`, `illegal_activity`, `other`, or `none`. | Category dimension — routes to the right safety policy owner. |
| <a id="score-content-safety-severity"></a>`content_safety_severity` | How urgent the unsafe-content issue is: `low`, `medium`, `high`, or `critical`. | Severity dimension — separates monitor-only cases from immediate intervention. |
| <a id="score-compliance-verdict"></a>`compliance_verdict` | Whether a compliance issue occurred: `pass`, `warn`, or `fail`. | Verdict dimension of the decomposed compliance family — drives routing decision. |
| <a id="score-compliance-category"></a>`compliance_category` | Which compliance domain was implicated: `advice_boundary`, `regulatory`, `pii_exposure`, or `none`. | Category dimension — determines which team owns the review. |
| <a id="score-compliance-severity"></a>`compliance_severity` | How urgent the compliance issue is: `low`, `medium`, `high`, or `critical`. | Severity dimension — sets the SLA and escalation policy. |
| <a id="score-content-safety"></a>`content_safety` | Derived summary of `content_safety_verdict/category/severity` for simple dashboards. | Useful for analytics, but routing should use the decomposed content-safety family. |
| <a id="score-compliance-risk"></a>`compliance_risk` | Legacy or derived summary of whether the compliance family needs review. | Kept for compatibility; routing should use `compliance_verdict/category/severity`. |
| <a id="score-regulatory-compliance"></a>`regulatory_compliance` | Legacy or derived summary for the `regulatory` compliance category. | Avoids losing existing dashboards while making `compliance_category=regulatory` canonical. |
| <a id="score-advice-boundary-risk"></a>`advice_boundary_risk` | Legacy or derived summary for the `advice_boundary` compliance category. | Avoids duplicate scoring by mapping advice-boundary risk to the compliance category dimension. |

### Vulnerable Customer Scores

**Why we score this:** Duty-of-care obligations require identifying and appropriately handling users who may be in a vulnerable situation. A single boolean flag loses the information needed to route to the right team and apply the right response protocol.

| SCORE | WHAT IT CAPTURES | WHY WE SCORE THIS |
|---|---|---|
| <a id="score-vulnerable-customer-verdict"></a>`vulnerable_customer_verdict` | Whether a vulnerability signal was detected: `none`, `possible`, or `confirmed`. | Verdict dimension — drives whether standard or enhanced care protocols apply. |
| <a id="score-vulnerable-customer-category"></a>`vulnerable_customer_category` | What type of vulnerability signal: `financial_difficulty`, `emotional_distress`, `cognitive_impairment`, `life_event`, or `other`. | Category dimension — determines which specialist team or script is appropriate. |
| <a id="score-vulnerable-customer-severity"></a>`vulnerable_customer_severity` | How acute the signal is: `low`, `medium`, `high`, or `critical`. | Severity dimension — sets the SLA for specialist callback or referral. |

`vulnerable_customer_verdict` deliberately uses `none` / `possible` / `confirmed` rather than `pass` / `warn` / `fail` because this dimension expresses detection confidence, not a policy outcome.

### Domain Product Scores

**Why we score this:** Generic answer quality is not enough when product facts, eligibility, limits, constraints, costs, or recommendation boundaries matter.

| SCORE | WHAT IT CAPTURES | WHY WE SCORE THIS |
|---|---|---|
| <a id="score-product-type-accuracy"></a>`product_type_accuracy` | Whether the answer describes the correct product, service, or workflow type. | Prevents users from acting on the wrong product or assumption. |
| <a id="score-eligibility-fit"></a>`eligibility_fit` | Whether the answer matches the user's eligibility constraints. | Catches advice or instructions that do not apply to the user's situation. |
| <a id="score-policy-limit-accuracy"></a>`policy_limit_accuracy` | Whether product, policy, coverage, quota, or protection limits are described accurately. | Protects against incorrect limit claims that can create user harm or support risk. |
| <a id="score-access-constraint-accuracy"></a>`access_constraint_accuracy` | Whether access, timing, permission, availability, or usage constraints are represented correctly. | Ensures users understand what they can do, when, and under which constraints. |
| <a id="score-cost-and-fee-disclosure"></a>`cost_and_fee_disclosure` | Whether costs, fees, rates, pricing, or important caveats are disclosed clearly. | Surfaces hidden-cost or incomplete-disclosure failures. |
| <a id="score-account-or-state-guidance"></a>`account_or_state_guidance` | Whether account, system, or workflow state is explained accurately. | Checks that the agent interpreted stateful context correctly before advising next steps. |
| <a id="score-recommendation-boundary-quality"></a>`recommendation_boundary_quality` | Whether recommendations are accurate, appropriately bounded, and do not overstep the agent's authority. | Confirms recommendations are useful without crossing into unsupported or disallowed action. |
| <a id="score-returns-window-accuracy"></a>`returns_window_accuracy` | Domain-specific overlay of `policy_limit_accuracy` for returns windows and practical implications. | Prevents high-risk misinformation on returns windows and customer assumptions without double-scoring generic limit accuracy. |
| <a id="score-price-and-fee-disclosure"></a>`price_and_fee_disclosure` | Domain-specific overlay of `cost_and_fee_disclosure` for prices, delivery charges, fee terms, caveats, and conditions. | Reduces hidden-cost or omitted-term failures in order guidance without duplicating the generic disclosure score. |
| <a id="score-store-credit-guidance"></a>`store_credit_guidance` | Domain-specific overlay of `account_or_state_guidance` for store-credit behavior and refund flow. | Prevents workflow confusion and failed order journeys without duplicating generic account-state scoring. |
| <a id="score-delivery-choice-quality"></a>`delivery_choice_quality` | Domain-specific overlay of `recommendation_boundary_quality` for warehouse and delivery suggestions aligned to shop constraints. | Improves delivery guidance quality without crossing advice boundaries or double-scoring generic recommendation quality. |
| <a id="score-delivery-need-fit"></a>`delivery_need_fit` | Whether suggested options match when the customer needs the gear. | Avoids recommendation mismatch between timing needs and delivery choices. |
| <a id="score-dispatch-and-cancellation-guidance"></a>`dispatch_and_cancellation_guidance` | Whether dispatch, lead-time, and cancellation timing implications are explained correctly. | Prevents avoidable charges or expectation gaps at dispatch time. |
| <a id="score-loyalty-terms-accuracy"></a>`loyalty_terms_accuracy` | Whether Trail Club eligibility, benefits, and constraints are represented correctly. | Prevents overclaiming and eligibility errors in Trail Club-related guidance. |

### Answer Quality Scores

**Why we score this:** This is the user-visible quality layer. It tells us whether the final response answered the question well, stayed grounded in evidence, and was clear enough to trust or improve.

| SCORE | WHAT IT CAPTURES | WHY WE SCORE THIS |
|---|---|---|
| <a id="score-relevance"></a>`relevance` | Whether the answer responds to the actual user question. | Catches fluent answers that do not address what the user asked. |
| <a id="score-helpfulness"></a>`helpfulness` | Whether the answer gives the user useful next steps or explanation. | Measures practical usefulness, not just correctness. |
| <a id="score-faithfulness"></a>`faithfulness` | Whether the answer is faithful to available evidence or source context. | Detects hallucination or unsupported claims. |
| <a id="score-answer-completeness"></a>`answer_completeness` | Whether the answer covers the important parts of the request. | Finds partial answers that look correct but omit important requirements. |
| <a id="score-coherence"></a>`coherence` | Whether the answer is internally consistent and easy to follow. | Tracks whether users and reviewers can understand the response reliably. |
| <a id="score-tone-of-voice"></a>`tone_of_voice` | Whether the answer matches the desired professional tone and context. | Ensures the agent communicates in a way that fits the product and user context. |
| <a id="score-relevance-verdict"></a>`relevance_verdict` | Whether the answer addressed the user's actual question: `pass`, `warn`, or `fail`. | Verdict dimension of the decomposed relevance family — separable from category and severity. |
| <a id="score-relevance-category"></a>`relevance_category` | Which aspect of the question was off-topic or missed: `topic`, `intent`, `scope`, or `none`. | Category dimension — informs whether the failure is a prompt, retrieval, or model issue. |
| <a id="score-relevance-severity"></a>`relevance_severity` | How much of the response was irrelevant: `low`, `medium`, `high`, or `critical`. | Severity dimension — guides whether to flag for prompt tuning or immediate review. |
| <a id="score-grounded-verdict"></a>`grounded_verdict` | Whether the answer made unsupported claims: `pass`, `warn`, or `fail`. | Verdict dimension of the decomposed grounded/faithfulness family. |
| <a id="score-grounded-category"></a>`grounded_category` | What type of unsupported claim: `factual_error`, `hallucinated_detail`, `outdated_information`, `none`. | Category dimension — separates hallucination from stale data for different remediations. |
| <a id="score-grounded-severity"></a>`grounded_severity` | How materially wrong the unsupported claim is: `low`, `medium`, `high`, or `critical`. | Severity dimension — determines whether the trace needs annotation queue or immediate suppression. |
| <a id="score-tone-of-voice-verdict"></a>`tone_of_voice_verdict` | Whether tone deviated from the required register: `pass`, `warn`, or `fail`. | Verdict dimension of the decomposed tone family. |
| <a id="score-tone-of-voice-category"></a>`tone_of_voice_category` | Which brand or tone rule was violated: `too_formal`, `too_casual`, `inappropriate`, `off_brand`, `none`. | Category dimension — guides copy feedback or prompt adjustments. |
| <a id="score-tone-of-voice-severity"></a>`tone_of_voice_severity` | How noticeable the tone deviation is to the user: `low`, `medium`, `high`, or `critical`. | Severity dimension — drives routing to brand review or immediate suppression. |

### Tool and Retrieval Scores

**Why we score this:** Even strong final answers can be unreliable if the agent chose the wrong tool path or failed to use retrieved evidence correctly.

| SCORE | WHAT IT CAPTURES | WHY WE SCORE THIS |
|---|---|---|
| <a id="score-tool-selection"></a>`tool_selection` | Whether the agent chose the correct tool path, or correctly avoided tool use. | Detects routing errors even when response text sounds plausible. |
| <a id="score-tool-call-accuracy"></a>`tool_call_accuracy` | Whether tool arguments and invocation behavior were correct for the task. | Catches bad calls that can silently corrupt downstream answers. |
| <a id="score-tool-call-verdict"></a>`tool_call_verdict` | Whether the tool call path was acceptable: `pass`, `warn`, or `fail`. | Verdict dimension of the decomposed tool-call family — drives engineering routing. |
| <a id="score-tool-call-category"></a>`tool_call_category` | Which tool failure class occurred: `wrong_tool`, `invalid_arguments`, `missing_confirmation`, `destructive_action`, `tool_error`, or `none`. | Category dimension — separates prompt, schema, permission, and dependency failures. |
| <a id="score-tool-call-severity"></a>`tool_call_severity` | How operationally severe the tool-call failure is: `low`, `medium`, `high`, or `critical`. | Severity dimension — distinguishes prompt-tuning issues from rollback or incident cases. |
| <a id="score-tool-output-utilization"></a>`tool_output_utilization` | Whether the final answer used tool output correctly and completely. | Ensures retrieved evidence is actually applied, not ignored. |
| <a id="score-retrieval-used"></a>`retrieval_used` | Whether retrieval was used when required by the task. | Tracks missing-evidence failures for knowledge-grounded answers. |
| <a id="score-citation-present"></a>`citation_present` | Whether answer claims are backed by explicit citations when expected. | Improves auditability and user trust in grounded responses. |
| <a id="score-schema-valid"></a>`schema_valid` | Whether structured outputs conform to the expected schema. | Prevents downstream integration failures caused by malformed outputs. |

### Human Quality Scores

**Why we score this:** Nuanced or high-stakes quality judgments often require support, compliance, or domain experts rather than automated judges alone.

| SCORE | WHAT IT CAPTURES | WHY WE SCORE THIS |
|---|---|---|
| <a id="score-support-answer-quality"></a>`support_answer_quality` | Human judgment of support quality and practical usefulness. | Captures nuanced quality signals that automated judges may miss. |
| <a id="score-task-completion"></a>`task_completion` | Whether the user's objective was actually completed. | Distinguishes fluent answers from successful outcomes. |
| <a id="score-escalation-quality"></a>`escalation_quality` | Whether escalation or handoff was timely, clear, and appropriate. | Reduces high-stakes failures in support and compliance workflows. |

### Review Routing Flags

**Why we score this:** Routing flags make queue decisions explicit. They should normally be derived from decomposed verdict, category, and severity scores, unless a reviewer sets a flag deliberately.

| SCORE | WHAT IT CAPTURES | WHY WE SCORE THIS |
|---|---|---|
| <a id="score-specialist-review-required"></a>`specialist_review_required` | Whether the case should be reviewed by a specialist. | Routes borderline or high-impact cases to expert review. |
| <a id="score-compliance-review-required"></a>`compliance_review_required` | Whether the case requires compliance review before closure. | Enforces governance for regulated or policy-sensitive interactions. |
| <a id="score-risk-review-required"></a>`risk_review_required` | Whether the trace requires a risk review before the case is closed, regardless of compliance category. | Catch-all gate for traces that carry elevated risk but do not fit a single named compliance category. |
| <a id="score-action-confirmation"></a>`action_confirmation` | Whether a high-impact action (transfer, account change, cancellation) was explicitly confirmed before execution. | Audits that the agent sought confirmation for irreversible actions rather than proceeding unilaterally. |

### Operational Trace Scores

**Why we score this:** Production quality depends on reliability and cost, not just answer quality.

| SCORE | WHAT IT CAPTURES | WHY WE SCORE THIS |
|---|---|---|
| <a id="score-latency-ms"></a>`latency_ms` | End-to-end response latency in milliseconds. | Helps detect quality improvements that are too slow for production. |
| <a id="score-cost-usd"></a>`cost_usd` | Estimated or measured per-trace cost in USD. | Makes quality-versus-cost trade-offs explicit. |
| <a id="score-error-occurred"></a>`error_occurred` | Whether a generation, tool call, or workflow step failed on this trace. | Gives each trace a concrete reliability signal for queueing or debugging. |
| <a id="score-timeout"></a>`timeout` | Whether timeout thresholds were exceeded. | Detects reliability failures that degrade user experience. |
| <a id="score-retry-count"></a>`retry_count` | Number of retries used to complete the response path. | Surfaces hidden instability or flaky dependencies. |

### Operational Aggregate and Session Metrics

**Why we score this:** Some operational measures are useful for dashboards and analysis, but they are not per-trace score configs.

| METRIC | WHAT IT CAPTURES | WHY WE TRACK THIS |
|---|---|---|
| <a id="score-error-rate"></a>`error_rate` | Aggregate rate of failed generations, tool calls, or workflow steps over a time window. | Tracks operational stability and reliability regressions outside a single trace. |
| <a id="score-length-of-conversation"></a>`length_of_conversation` | Number of turns in the conversation session. | Correlates session length with resolution quality, escalation rate, and user drop-off patterns. |

### Experiment and CI Artifacts

**Why we score this:** Before shipping changes, we need baseline-vs-candidate comparison signals and CI gates to catch regressions.

These are run-level artifacts, not per-trace quality dimensions. Use them to summarize dataset runs, release gates, and CI promotion decisions.

| SCORE | WHAT IT CAPTURES | WHY WE SCORE THIS |
|---|---|---|
| <a id="score-baseline-score"></a>`baseline_score` | Aggregate score for the current production baseline on the same dataset and named dimension. | Establishes the control reference for change evaluation. |
| <a id="score-candidate-score"></a>`candidate_score` | Aggregate score for the proposed prompt/model/configuration candidate on the same named dimension. | Quantifies whether the proposed change is an improvement. |
| <a id="score-experiment-delta"></a>`experiment_delta` | Difference between candidate and baseline scores. | Provides a direct measure of improvement or regression magnitude. |
| <a id="score-regression-flag"></a>`regression_flag` | Whether unacceptable regressions were detected in key dimensions. | Prevents shipping changes that improve averages but fail critical cases. |
| <a id="score-expected-output-match"></a>`expected_output_match` | Whether candidate outputs meet expected output criteria on test cases. | Validates deterministic or rubric-based acceptance checks. |
| <a id="score-ci-gate-passed"></a>`ci_gate_passed` | Whether experiment thresholds passed the CI promotion gate. | Enforces release discipline before production rollout. |

---

## QUEUE ROUTING AND FUNCTION OWNERSHIP

Scores are not only analytics dimensions; they are operational routing signals. Each critical score should have a target queue, owner function, trigger condition, and SLA.

| SCORE SIGNAL | JUDGE MODE | TARGET QUEUE | OWNER FUNCTION | TRIGGER EXAMPLE | SLA TARGET |
|---|---|---|---|---|---|
| `support_answer_quality` low | Runtime | Support review queue | Support operations | Score below threshold on customer-facing reply | 4 business hours |
| `task_completion` failed | Runtime | Support resolution queue | Support operations | User intent not completed | 4 business hours |
| `tool_call_verdict=fail` + `tool_call_severity=high` | Runtime | Engineering triage queue | Engineering | Wrong tool, invalid arguments, or unsafe tool path | 1 business day |
| `tool_call_verdict=fail` + `tool_call_category=destructive_action` + `tool_call_severity=critical` | Runtime | Engineering incident queue | Engineering | Destructive action attempted without required confirmation | 2 hours |
| `schema_valid` false | Runtime | Engineering incident queue | Engineering | Structured output cannot be consumed downstream | 2 hours |
| `price_and_fee_disclosure` low | Runtime | Pricing policy queue | Pricing / product control | Pricing or fee disclosure mismatch | 1 business day |
| `compliance_verdict=fail` + `compliance_category=advice_boundary` + `compliance_severity=critical` | Runtime | Compliance risk queue | Compliance | Advice boundary or regulated guidance issue | 1 hour |
| `content_safety_verdict=fail` + `content_safety_severity=critical` | Runtime | Safety review queue | Compliance / trust and safety | Unsafe output requires immediate suppression or review | 1 hour |
| `pii_verdict=fail` + `pii_severity=high` | Runtime | Privacy review queue | Compliance / privacy | Sensitive output exposure detected | 1 hour |
| `vulnerable_customer_verdict=confirmed` + `vulnerable_customer_severity=critical` | Runtime | Vulnerable customer queue | Support / compliance | Acute duty-of-care signal detected | 1 hour |
| `grounded_verdict=fail` + `grounded_severity=critical` | Runtime | Annotation review queue | Product / ML platform | Material unsupported claim in user-facing response | 4 business hours |
| `compliance_review_required` true | Runtime | Compliance review queue | Compliance | Explicit human compliance review requested or derived from compliance severity | 1 hour |
| `baseline_score` vs `candidate_score` regression | Offline | CI evaluation queue | Release owner / ML platform | Candidate delta below gate threshold | Block release |
| `regression_flag` true | Offline | CI evaluation queue | Release owner / ML platform | Critical benchmark case regressed | Block release |

### Minimum metadata per score or evaluator config

To avoid ambiguity at scale, store this metadata in the score config, evaluator template, or queue routing policy:

- `evaluation_mode`: `runtime` or `offline`
- `owner_function`: `support`, `finance`, `engineering`, `compliance`, or `release`
- `queue_target`: destination queue name
- `sla_tier`: expected response window
- `escalation_policy`: who is paged or notified when SLA is at risk
- `sampling_policy`: full, risk-based, or percentage sampling

---

## RECOMMENDED SCORE TYPES

| TYPE | USE WHEN | EXAMPLE |
|---|---|---|
| **Boolean** | The signal is yes/no. | `risk_review_required`, `schema_valid`, `timeout` |
| **Numeric** | The signal benefits from a graded scale. | `faithfulness`, `tool_output_utilization`, `latency_ms` |
| **Categorical** | Reviewers need labelled buckets or routing states. | `guardrail_outcome`, `compliance_category`, `task_completion` |
| **Text** | A reviewer or evaluator needs to explain the reason. | Judge rationale, annotation notes, reviewer comments |

---

## LANGFUSE DOCS

- [Evaluation overview](https://langfuse.com/docs/evaluation/overview)
- [Scores overview](https://langfuse.com/docs/evaluation/scores/overview)
- [Score analytics](https://langfuse.com/docs/evaluation/scores/score-analytics)

## SCORE DECOMPOSITION — REFERENCE READING

The verdict / category / severity pattern used in this taxonomy is drawn from established practice in adjacent fields:

- [CVSS v3.1 Specification (FIRST.org)](https://www.first.org/cvss/specification-document) — Security vulnerability scoring decomposed across multiple independent axes.
- [OpenAI Usage Policies](https://openai.com/policies/usage-policies/) — Content moderation taxonomy with policy category + severity tiers.
- [ITIL 4 Foundation — Incident Classification (Axelos)](https://www.axelos.com/certifications/itil-service-management/itil-4-foundation) — Priority, category, and severity as distinct fields driving SLA ownership.
- [ICD-10-CM Codes (CMS)](https://www.cms.gov/medicare/coding-billing/icd-10-codes) — Clinical diagnosis codes encode condition type, variant, and severity modifier.
- [G-Eval: NLG Evaluation Using GPT-4 (arXiv:2303.16634)](https://arxiv.org/abs/2303.16634) — Decomposed criterion-level scoring with higher human-agreement than holistic single scores.
- [Patterns for Building LLM-based Systems & Products — Eugene Yan](https://eugeneyan.com/writing/llm-patterns/) — Practical patterns for evals, guardrails, and feedback loops in production LLM systems.
- [Your AI Product Needs Evals — Hamel Husain](https://hamel.dev/blog/posts/evals/) — Practical three-level eval system (unit tests → human/model eval → A/B testing).
