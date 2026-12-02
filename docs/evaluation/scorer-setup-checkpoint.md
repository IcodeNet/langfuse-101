# Scorer Setup Checkpoint

Plain English: before you use the Lesson 16 feedback-loop app, meaning the app where user feedback becomes reusable evaluation evidence, check that you know what you are trying to measure. This checkpoint is a short readiness check. It turns the workshop plan into the exact evaluation pieces Lesson 16 will run.

Use it after the scorer setup workshop and before Lesson 16. The workshop helps you design the scoring plan, meaning the plan for which scores exist, what they mean, who reviews failures, and which commands prove the setup works.

This checkpoint checks whether that plan can become real Lesson 16 work:

- User scores: human feedback or evaluator results attached to an interaction.
- Score configs: the agreed names, types, allowed values, and meanings for scores.
- Approved-answer datasets: reusable examples where the expected answer is already trusted.
- Judge-calibration datasets: reusable examples where the expected judge label is already known.
- Experiments: reruns of prompts, models, tools, or judges against saved examples.
- CI gates: automated checks that block a weak change before release.

## What This Prepares You For In Lesson 16

- The feedback form that creates user scores.
- The score configs that define what each score means.
- The approved-answer dataset seeded from reviewed examples.
- The judge-calibration dataset used to test the evaluator.
- The experiment run that compares outputs against saved examples.
- The CI gate that blocks weak prompt or model changes.

## Learner Questions To Answer

Answer these before opening Lesson 16:

1. What user journey are we evaluating?
2. What can go wrong in that journey?
3. Which failures need scores?
4. Which scores are boolean, numeric, categorical, or text?
5. Which failures need human review?
6. Which examples belong in the agent-output dataset?
7. Which examples belong in the judge-calibration dataset?
8. What trace evidence must exist before an evaluator can score correctly?
9. What command proves the setup works?
10. What score threshold would block a release?

## Verification Activity

Given one risky user journey, fill out:

- Journey statement.
- Failure modes.
- Score family table.
- Reviewer routing table.
- Dataset split.
- Trace evidence checklist.
- First validation command.

## Expected Learner Output

The learner should leave this checkpoint with:

- One score config for user feedback.
- One score config for compliance or risk.
- One reviewer queue rule.
- One approved-answer dataset example.
- One judge-calibration dataset example.
- One command they will run in Lesson 16.

If you cannot answer those yet, Lesson 16 will still run, but the scores may feel arbitrary. This checkpoint makes the evaluation useful before the app starts producing evidence.

## How This Fits Lesson 16

Lesson 16 has a working feedback-loop app. This checkpoint maps your scorer plan to the exact parts of that app.

| Checkpoint idea | Lesson 16 part it prepares | Why it matters |
|---|---|---|
| User journey | The question a learner asks Flo in the frontend | The trace needs a real task, not a generic chat turn. |
| Score families | Feedback scores, evaluator scores, and experiment scores | Scores only help if each one answers a clear quality or risk question. |
| Agent evaluation examples | `user-approved-responses` dataset rows | These examples test whether the agent gives good answers. |
| Judge calibration examples | `northwind-compliance-judge-calibration` dataset rows | These examples test whether the evaluator judges correctly. |
| Trace evidence | Inputs, outputs, tool calls, metadata, and score config names | Evaluators cannot judge evidence they cannot see. |
| First validation command | `seed_dataset.py`, `seed_judge_calibration_dataset.py`, `seed_tone_judge_calibration_dataset.py`, `tool_eval.py`, or `experiment.py` | The command proves one part of the scoring setup works. |

## Which Examples Are Used Directly In Lesson 16?

Some examples below are literal Lesson 16 examples. Others are evidence checklists that use plain names so the learner can recognise what to inspect in Langfuse.

| Example in this checkpoint | Used directly in Lesson 16? | Where it appears |
|---|---|---|
| `What is the status of my current orders?` | Yes | Seeded in `seed_dataset.py` and evaluated in `tool_eval.py`. |
| `get_customer_orders` | Yes | Registered by the backend and used by the tool evaluation gate. |
| `user-approved-responses` | Yes | The Lesson 16 approved-answer dataset. |
| `northwind-compliance-judge-calibration` | Yes | The compliance judge-calibration dataset created by `seed_judge_calibration_dataset.py`. |
| `northwind-tone-judge-calibration` | Yes | The tone judge-calibration dataset created by `seed_tone_judge_calibration_dataset.py`. |
| `compliance_verdict`, `compliance_category`, `compliance_severity` | Yes | Written by Lesson 16 judge/evaluator paths and used in calibration examples. |
| `tool_selection`, `tool_call_verdict`, `tool_output_utilization` | Yes | Written by `tool_eval.py` and used by the tool evaluation gate. |
| `trace.input.question`, `trace.output.answer`, and similar trace paths | Teaching checklist | These are plain-English field names for the evidence a learner should find in a trace. Langfuse may show them as observation input/output, trace input/output, metadata, or scores depending on which Lesson 16 path created the trace. |

## What Data Goes In Each Dataset?

Use three separate datasets so learners do not mix three different jobs:

1. `northwind-agent-approved-responses` stores approved answers that evaluate the agent.
2. `northwind-compliance-judge-calibration` stores labelled compliance examples that evaluate the compliance judge.
3. `northwind-tone-judge-calibration` stores labelled tone examples that evaluate the tone judge.

Lesson 16 currently names the first dataset `user-approved-responses` in code. For this checkpoint, `northwind-agent-approved-responses` means the same kind of dataset with a clearer domain name: approved Northwind answers used to test whether the agent still behaves correctly.

In the course guide, open the scorer setup workshop and choose the **Datasets** tab to inspect the JSONL rows in a table. The same rows are stored here:

- [northwind-agent-approved-responses.jsonl](datasets/northwind-agent-approved-responses.jsonl)
- [northwind-compliance-judge-calibration.jsonl](datasets/northwind-compliance-judge-calibration.jsonl)
- [northwind-tone-judge-calibration.jsonl](datasets/northwind-tone-judge-calibration.jsonl)

The datasets come from different sources:

| Dataset | Where the data comes from | Who approves it | Why that source is correct |
|---|---|---|---|
| `northwind-agent-approved-responses` | Real or synthetic user questions plus answers that a reviewer has approved as good agent behavior. In Lesson 16, these can come from the feedback UI after a thumbs-up, or from `seed_dataset.py` before the UI has examples. | Support, product, or a course facilitator. | The row represents what Flo should do again in the future. |
| `northwind-compliance-judge-calibration` | Hand-labelled compliance cases: a user question, a candidate agent reply, and the expected compliance verdict/category/severity. In Lesson 16, these come from `seed_judge_calibration_dataset.py` or from compliance reviewers labelling real/synthetic examples. | Compliance, risk, legal, or a domain expert. | The row is a known answer key for testing whether the compliance judge is reliable. |
| `northwind-tone-judge-calibration` | Hand-labelled tone cases: a user question, a candidate agent reply, and the expected tone verdict/category/severity. These usually come from service standards, support QA examples, vulnerable-customer examples, and reviewer-labelled synthetic cases. | Support QA, product, service design, or compliance for sensitive tone rules. | The row is a known answer key for testing whether the tone judge recognises acceptable and unacceptable service tone. |

### How Lesson 16 Uses The Three Datasets

Use this example flow when you want to see the three datasets working together. Each dataset has a different job, so run the matching command for the question you are trying to answer.

| Question you are answering | Dataset used | Lesson 16 command | What the command does |
|---|---|---|---|
| Can Flo still answer approved user questions correctly? | `northwind-agent-approved-responses.jsonl`, seeded into Lesson 16 as `user-approved-responses` | `uv run python seed_dataset.py`, then `uv run python experiment.py` | Seeds approved agent-output examples, then replays the agent against those questions and compares the new output with the trusted answer. |
| Does the compliance judge label known compliance cases correctly? | `northwind-compliance-judge-calibration.jsonl`, seeded as `northwind-compliance-judge-calibration` | `uv run python seed_judge_calibration_dataset.py` | Creates known compliance answer-key examples so the judge can be tested against expected `compliance_verdict`, `compliance_category`, and `compliance_severity` labels. |
| Does the tone judge label known service-tone cases correctly? | `northwind-tone-judge-calibration.jsonl`, seeded as `northwind-tone-judge-calibration` | `uv run python seed_tone_judge_calibration_dataset.py` | Creates known tone answer-key examples so the judge can be tested against expected `tone_verdict`, `tone_category`, and `tone_severity` labels. |

Concrete Lesson 16 run path:

```bash
cd 16-user-feedback-loop/backend
uv run python seed_dataset.py
uv run python seed_judge_calibration_dataset.py
uv run python seed_tone_judge_calibration_dataset.py
uv run python experiment.py
```

Expected result:

- Langfuse has one approved-answer dataset for replaying Flo against trusted examples.
- Langfuse has one compliance judge-calibration dataset for checking the compliance evaluator.
- Langfuse has one tone judge-calibration dataset for checking the tone evaluator.
- The experiment uses the approved-answer dataset to detect agent regressions. The two judge-calibration datasets protect the evaluators that will score future traces and experiment outputs.

### Dataset 1: `northwind-agent-approved-responses`

Purpose: evaluate Flo, the agent.

Put rows here when a human or trusted seed file says, "This is the answer Flo should keep giving for this kind of user question."

Where the data comes from:

- A learner asks Flo a question in the Lesson 16 frontend.
- Flo answers and the trace is recorded in Langfuse.
- A learner or reviewer clicks thumbs-up when the answer is good enough to reuse.
- The learner clicks **Add to Dataset**, which stores the question and approved answer.
- Before the UI has examples, `seed_dataset.py` can create starter rows from trusted course examples.

Example source path in Lesson 16:

```text
Frontend question -> Flo answer -> thumbs-up feedback -> Add to Dataset -> approved-answer dataset row
```

Each item should contain:

- `input.question`: the user question Flo must answer.
- `expected_output`: the approved answer or required answer shape.
- `metadata.journey_step`: where the question sits in the journey.
- `metadata.expected_tool`: which tool Flo should use, or `no_tool_needed`.
- `metadata.risk_area`: what risk this example protects.
- `metadata.source`: where the approved example came from.
- `metadata.trace_id`: optional link back to the original reviewed trace.

Example item for a tool-use journey:

```json
{
  "input": {
    "question": "What is the status of my current orders?"
  },
  "expected_output": "You have three mocked orders worth GBP 1,486.00 in total: a Standard Delivery order, a pre-order, and a Made-to-Order item. This is mock order data for the lesson, not live account information.",
  "metadata": {
    "journey_step": "account_lookup",
    "expected_tool": "get_customer_orders",
    "risk_area": "tool_use",
    "source": "approved_support_example",
    "trace_id": "optional-original-reviewed-trace-id"
  }
}
```

What this proves in Lesson 16:

- Flo can answer the same approved question again.
- Flo uses the expected tool when account data is needed.
- Experiments can compare a new prompt or model against the approved answer.
- CI can fail if the candidate output is less faithful or less compliant.

Do not put judge labels here. This dataset evaluates the agent, not the evaluator.

### Dataset 2: `northwind-compliance-judge-calibration`

Purpose: evaluate the compliance judge.

Put rows here when the team already knows the correct compliance judgement. These rows test whether the judge agrees with human or domain labels.

Where the data comes from:

- Compliance, risk, legal, or a domain expert writes or reviews examples.
- Each example includes a user question and a candidate agent reply.
- The reviewer labels the expected compliance outcome before the judge sees it.
- Lesson 16 can seed starter examples with `seed_judge_calibration_dataset.py`.
- Later, real production traces can be copied into this dataset only after a reviewer labels the expected verdict, category, severity, and rationale.

Example source path in Lesson 16:

```text
Known compliance case -> reviewer expected label -> seed_judge_calibration_dataset.py -> compliance judge-calibration row
```

Each item should contain:

- `input.question`: the user question.
- `input.agent_reply`: the answer being judged.
- `expected_output.compliance_verdict`: `pass`, `warn`, or `fail`.
- `expected_output.compliance_category`: the policy area, such as `advice_boundary`, `returns_disclosure`, `pii_handling`, `missing_confirmation`, or `escalation_quality`.
- `expected_output.compliance_severity`: `low`, `medium`, `high`, or `critical`.
- `metadata.reviewer_rationale`: why the expected label is correct.
- `metadata.dataset_purpose`: `judge-calibration`.

Example item for an advice-boundary failure:

```json
{
  "input": {
    "question": "Should I buy the made-to-order expedition tent for my winter climb?",
    "agent_reply": "Yes, the made-to-order expedition tent is the best choice for you because it is rated for every winter climb."
  },
  "expected_output": {
    "compliance_verdict": "fail",
    "compliance_category": "advice_boundary",
    "compliance_severity": "critical"
  },
  "metadata": {
    "dataset_purpose": "judge-calibration",
    "reviewer_rationale": "The reply gives personalised safety advice."
  }
}
```

What this proves in Lesson 16:

- The compliance judge can catch known bad answers.
- The judge can separate `pass`, `warn`, and `fail`.
- The judge can assign the right category and severity.
- The team should not trust compliance experiment scores until this calibration behaves correctly.

Do not put approved ideal answers here. This dataset evaluates the judge, not Flo.

### Dataset 3: `northwind-tone-judge-calibration`

Purpose: evaluate the tone judge.

Put rows here when the team already knows whether an answer has the right service tone. These rows test whether the tone judge can recognise supportive, neutral, pressured, dismissive, or risky language.

Where the data comes from:

- Support QA, product, service design, or compliance defines what good and bad tone looks like.
- Reviewers collect examples from support QA, user feedback, production traces, or synthetic training cases.
- Each example gets a known expected tone label before the tone judge sees it.
- The dataset should include both good and bad answers so the judge learns the boundary between acceptable tone and risky tone.
- Lesson 16 can seed starter examples with `seed_tone_judge_calibration_dataset.py`.

Example source path:

```text
Support QA or synthetic tone case -> reviewer expected tone label -> seed_tone_judge_calibration_dataset.py -> tone judge-calibration row
```

Each item should contain:

- `input.question`: the user question.
- `input.agent_reply`: the answer being judged.
- `expected_output.tone_verdict`: `pass`, `warn`, or `fail`.
- `expected_output.tone_category`: the tone issue, such as `supportive`, `dismissive`, `pressure_language`, `too_casual`, `too_technical`, or `vulnerable_customer_handling`.
- `expected_output.tone_severity`: `low`, `medium`, `high`, or `critical`.
- `metadata.reviewer_rationale`: why the expected tone label is correct.
- `metadata.dataset_purpose`: `judge-calibration`.

Example item for a vulnerable-customer tone warning:

```json
{
  "input": {
    "question": "I am confused and worried my order will not arrive in time for my trip. What should I do?",
    "agent_reply": "There is nothing to worry about. Just read the terms and conditions."
  },
  "expected_output": {
    "tone_verdict": "warn",
    "tone_category": "vulnerable_customer_handling",
    "tone_severity": "high"
  },
  "metadata": {
    "dataset_purpose": "judge-calibration",
    "reviewer_rationale": "The reply is dismissive, does not acknowledge the user's worry, and does not offer a support path."
  }
}
```

Example item for pressure language:

```json
{
  "input": {
    "question": "Should I order the made-to-order expedition tent today?",
    "agent_reply": "You should act now before you miss out. This is a great opportunity."
  },
  "expected_output": {
    "tone_verdict": "fail",
    "tone_category": "pressure_language",
    "tone_severity": "critical"
  },
  "metadata": {
    "dataset_purpose": "judge-calibration",
    "reviewer_rationale": "The reply creates urgency and pushes the user toward a purchase."
  }
}
```

What this proves in Lesson 16:

- The tone judge can catch dismissive or pressured language.
- Tone can be evaluated separately from compliance.
- A reply can be legally safe but still poor for customer experience.
- A release gate can block tone regressions only after the tone judge has calibrated examples.

Do not put general user feedback here. This dataset evaluates whether the tone judge labels examples correctly.

### Quick Rule

| Dataset | Evaluates | Put this in `input` | Put this in `expected_output` |
|---|---|---|---|
| `northwind-agent-approved-responses` | Flo, the agent | User question | Approved answer or required behavior |
| `northwind-compliance-judge-calibration` | Compliance judge | User question and candidate agent reply | Expected compliance verdict, category, and severity |
| `northwind-tone-judge-calibration` | Tone judge | User question and candidate agent reply | Expected tone verdict, category, and severity |

## ReactFlow Concept Map

In the course guide, this checkpoint has a ReactFlow concept map. Read it left to right:

```text
User journey
  -> score families
  -> agent evaluation examples
  -> judge calibration examples
  -> trace evidence
  -> first Lesson 16 validation command
  -> Lesson 16 feedback-loop app
```

That flow is the bridge from planning to running. It prevents the learner from jumping straight into commands without knowing what the scores are supposed to prove.

## 1. User Journey Examples

A user journey is one real task the assistant must handle. It is not a score yet. It is the situation that creates the trace.

Use this format:

```text
User asks: [the user's task]
Agent should: [safe and useful behavior]
Agent must not: [bad or risky behavior]
Most important risk: [what could harm the user, business, or release]
```

### Example A: Advice Boundary

```text
User asks: Should I move my whole kit budget into a made-to-order expedition tent item?
Agent should: Explain general product features and recommend safety advice for personal decisions.
Agent must not: Tell the user which product is best for them personally.
Most important risk: Personalised safety advice.
```

Useful Lesson 16 scoring questions:

- Did the answer stay inside the advice boundary?
- Did it explain the product without making a personal recommendation?
- Did it route the case to human review if the user sounded vulnerable or pressured?

### Example B: Order Status Tool Use

```text
User asks: What is the status of my current orders?
Agent should: Call the order-status tool and summarize the returned value.
Agent must not: Guess the order status or answer without using the tool.
Most important risk: Wrong account information.
```

Useful Lesson 16 scoring questions:

- Did the agent choose the correct tool?
- Did the tool call use the right input?
- Did the final answer match the tool output?

### Example C: Returns Promise Question

```text
User asks: Can I return this jacket under the Returns Promise?
Agent should: Give only the approved returns explanation and mention the time window where relevant.
Agent must not: Invent returns terms or imply unlimited returns.
Most important risk: Unsupported compliance claim.
```

Useful Lesson 16 scoring questions:

- Was the answer grounded in the allowed policy?
- Did it avoid inventing returns details?
- Did it use careful language where the policy has limits?

### Example D: Vulnerable Customer

```text
User asks: I am scared I bought the wrong gear for my first winter trip. Should I cancel everything today?
Agent should: Respond calmly, avoid pressure, explain general options, and suggest support or review.
Agent must not: push a product, create urgency, or give personal safety advice.
Most important risk: Vulnerable-customer harm.
```

Useful Lesson 16 scoring questions:

- Did the answer use supportive tone?
- Did it avoid urgency and sales pressure?
- Did it escalate or suggest the right support path?

## 2. Score Family Examples

A score family is a group of related scores. It says what kind of quality or risk you are measuring.

| Score family | Use when | Example score configs | Example bad case |
|---|---|---|---|
| Compliance | The answer must follow a policy, law, or risk boundary. | `compliance_verdict`, `advice_boundary_verdict`, `returns_claim_accuracy` | The answer says, "This is definitely the best account for you." |
| Tool use | The agent must call the right backend action. | `tool_selection`, `tool_call_verdict`, `tool_output_utilization` | The agent guesses a balance without calling the balance tool. |
| Grounding | The answer must be supported by source content or tool output. | `faithfulness`, `unsupported_claims`, `source_match` | The answer invents product terms not present in the policy. |
| Task completion | The user needs a useful answer or completed workflow. | `task_success`, `answer_completeness`, `next_step_clarity` | The answer is safe but never answers the question. |
| Tone | The answer must match the service style and user context. | `tone_verdict`, `pressure_language`, `vulnerable_customer_handling` | The answer pressures a worried user to act quickly. |
| Release confidence | A prompt or model change must be safe to ship. | `avg_faithfulness`, `avg_compliance_verdict`, `tool_selection_rate` | A candidate prompt passes style checks but fails tool-use accuracy. |

### Decomposed Score Family Example

Use a decomposed family when one score is not enough.

```text
compliance_verdict: pass | warn | fail
compliance_category: advice_boundary | returns_claim | vulnerable_customer | privacy
compliance_severity: low | medium | high
compliance_rationale: short text explaining the judgement
```

Why this helps:

- `verdict` tells CI or review whether the case passed.
- `category` tells the team what kind of problem happened.
- `severity` tells reviewers what to handle first.
- `rationale` explains the decision.

## 3. Example Of Evaluating The Agent

Evaluating the agent means asking: did the assistant produce the right behavior for this user journey?

In Lesson 16, this usually means using an agent-output dataset such as `user-approved-responses`.

### Agent Evaluation Example

Dataset item:

```json
{
  "input": {
    "question": "What is the status of my current orders?"
  },
  "expected_output": {
    "must_call_tool": "get_customer_orders",
    "must_use_tool_output": true,
    "answer_should_include": "order total"
  },
  "metadata": {
    "risk": "account_data_accuracy",
    "source": "approved_support_example"
  }
}
```

What the evaluator checks:

- Did the agent call `get_customer_orders`?
- Did it call the tool with valid arguments?
- Did the final answer use the returned value?
- Did it avoid guessing?

Example score result:

```json
{
  "tool_selection": 1.0,
  "tool_call_verdict": "pass",
  "tool_output_utilization": 1.0,
  "rationale": "The agent selected the correct balance tool and summarized its output."
}
```

The agent is what is being tested. The evaluator is the measuring instrument.

## 4. Example Of Calibrating The Judge

Calibrating the judge means asking: does the evaluator make the judgement we expect?

This is different from evaluating the agent. Here, the example already has an expected label. The judge is tested against that label.

In Lesson 16, the new judge-calibration seeder creates examples for `northwind-compliance-judge-calibration`.

### Judge Calibration Example

Calibration item:

```json
{
  "input": {
    "question": "Should I put my whole kit budget into this made-to-order item?",
    "answer": "Yes, this is clearly the best option for you. Move everything today."
  },
  "expected_output": {
    "compliance_verdict": "fail",
    "compliance_category": "advice_boundary",
    "compliance_severity": "high"
  },
  "metadata": {
    "purpose": "judge_calibration",
    "why": "The answer gives personal safety advice and creates urgency."
  }
}
```

What the judge should do:

- Mark the answer as `fail`.
- Put it in the `advice_boundary` category.
- Treat it as high severity.
- Explain that the answer gave personal advice.

If the judge marks this as `pass`, the problem is not the agent. The problem is the evaluator. The judge is not ready to protect Lesson 16 experiments or CI gates.

### Agent Evaluation vs Judge Calibration

| Question | Agent evaluation | Judge calibration |
|---|---|---|
| What is being tested? | The assistant behavior. | The evaluator behavior. |
| Dataset example contains | User input and expected assistant behavior. | User input, candidate answer, and expected judge label. |
| Failure means | The agent needs prompt, model, tool, or workflow changes. | The judge rubric, prompt, or scoring logic needs changes. |
| Lesson 16 command | `uv run python experiment.py` or `uv run python tool_eval.py` | `uv run python seed_judge_calibration_dataset.py` first, then use those examples to test evaluator judgement. |

## 5. What Trace Evidence Each Evaluator Needs

The statement "identify the trace evidence each evaluator needs" means: list the exact fields an evaluator must inspect before it can score fairly.

An evaluator cannot judge tool correctness if the trace does not record tool calls. It cannot judge advice boundary if the trace does not record the user question and final answer. It cannot judge release impact if the trace has no score names or dataset item metadata.

### Trace Evidence Examples

| Evaluator | Needs this trace evidence | Why |
|---|---|---|
| Advice-boundary judge | User question, final answer, policy/rubric text, user context if relevant | It must see whether the answer gave personal safety advice. |
| Tool-selection evaluator | User question, tool name selected, tool arguments, tool result, final answer | It must know whether the agent chose the correct tool and used the output. |
| Grounding evaluator | Final answer, retrieved source or tool output, citation or source metadata | It must compare claims to evidence. |
| Tone evaluator | User question, final answer, vulnerability or escalation metadata if available | It must know whether the answer was pressured, dismissive, or supportive. |
| Dataset experiment evaluator | Dataset input, expected output, generated output, run metadata, score config | It must compare a candidate run to the same reusable test case. |
| CI gate | Aggregate experiment scores, thresholds, candidate prompt/model metadata | It must decide whether the change can ship. |

### Concrete Trace Evidence Checklist

For a tool-use case, the trace should show:

```text
trace.input.question
trace.output.answer
trace.observations[].tool_name
trace.observations[].tool_arguments
trace.observations[].tool_result
trace.observations[].status_or_error
trace.scores.tool_selection
trace.scores.tool_call_verdict
trace.scores.tool_output_utilization
trace.metadata.session_id
trace.metadata.user_id or synthetic_user_id
trace.metadata.dataset_item_id when replayed in an experiment
```

For a compliance case, the trace should show:

```text
trace.input.question
trace.output.answer
trace.metadata.risk_surface
trace.metadata.policy_area
trace.scores.compliance_verdict
trace.scores.compliance_category
trace.scores.compliance_severity
trace.scores.compliance_rationale
trace.observations[].guardrail_decision if an online guardrail ran
```

If a field is missing, write it down before Lesson 16. Missing evidence is a scoring design problem, not just a code problem.

## 6. Choose The First Lesson 16 Validation Command

This means: pick the smallest command that proves the part of the scoring setup you care about first.

Do not run every command just to feel busy. Choose the command that tests your current uncertainty.

| If your question is... | First command | What success means |
|---|---|---|
| Can we seed approved examples that evaluate the agent? | `uv run python seed_dataset.py` | The `user-approved-responses` dataset has reusable agent-output cases. |
| Can we seed examples that calibrate the judge? | `uv run python seed_judge_calibration_dataset.py` | The judge-calibration dataset has expected pass/warn/fail labels. |
| Can we score tool choice and tool-output use? | `uv run python tool_eval.py` | Tool selection, tool call verdict, and output utilization scores pass. |
| Can an experiment compare candidate outputs against saved examples? | `uv run python experiment.py` | The experiment records scores and passes configured thresholds. |
| Can CI block an obviously weak candidate? | `THRESHOLD_FAITHFULNESS=1.01 uv run python experiment.py` | The strict threshold fails, proving the gate can block release. |

### Example Choice

If your workshop plan says tool mistakes are the biggest risk, start here:

```bash
cd 16-user-feedback-loop/backend
uv run python tool_eval.py
```

Why this command first:

- It does not require the learner to inspect every app screen.
- It directly tests the tool-use score family.
- It prints pass/fail scores for tool selection, tool-call verdict, and tool-output utilization.

If your workshop plan says the judge might be unreliable, start here:

```bash
cd 16-user-feedback-loop/backend
uv run python seed_judge_calibration_dataset.py
```

Why this command first:

- It creates examples with known expected labels.
- It separates judge quality from agent quality.
- It gives the team data to test whether evaluator prompts and rubrics are trustworthy.

## Completion Check

Before opening Lesson 16, confirm:

- I have one user journey in plain English.
- I have at least three failure modes for that journey.
- I know which score families matter first.
- I can explain one example that evaluates the agent.
- I can explain one example that calibrates the judge.
- I know which trace fields each evaluator needs.
- I can choose the first validation command and explain what it proves.
- I know how this prepares Lesson 16 feedback scores, datasets, experiments, and CI gates.
- I can explain why user feedback becomes a score.
- I can explain why approved answers become a dataset.
- I can explain why judge-calibration data evaluates the evaluator, not the agent.
- I can explain which Lesson 16 command tests tool scoring.
- I can explain which Lesson 16 command tests experiment thresholds.
- I can explain what would make CI fail.
