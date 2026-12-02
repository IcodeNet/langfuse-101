# Langfuse 101 — Course Lessons

## Shared glossary

Keep these terms in mind as you move through the lessons:

| Term | Plain-language meaning | First used deeply |
|---|---|---|
| **Langfuse** | The local observability app where lesson traces, prompts, scores, datasets, experiments, and review queues are inspected. | 00b |
| **Trace** | One recorded request, task, conversation turn, or workflow run. | Lesson 01 |
| **Observation** | Any recorded step inside a trace. Spans, generations, tools, agents, and guardrails are all observation types. | Lesson 01 |
| **Span** | A timed generic step, such as routing logic, a database query, or a block of Python code. | Lesson 01 |
| **Generation** | An LLM call with prompt/messages, response, model, latency, and token usage. | Lesson 02 |
| **Context propagation** | Passing trace IDs, user IDs, tags, and session IDs through related work so separate events can be inspected as one journey. | Lesson 03 |
| **Trace ID / Session ID** | A trace ID identifies one execution; a session ID groups related executions. | Lesson 03 |
| **Correlation** | The design practice of connecting related traces, sessions, users, datasets, reviews, releases, and source evidence. | Lesson 14b |
| **Tags** | Coarse, low-cardinality buckets used for common filtering and grouping in Langfuse. | Lesson 01 / 14b |
| **Metadata** | Stable structured context that makes traces filterable, routable, dashboard-ready, and reproducible. | Lesson 14b |
| **Prompt** | The instruction text sent to a model; later lessons move prompts into Langfuse for versioning. | Lesson 06 |
| **Agent** | A workflow that may call a model, choose tools, route steps, and produce a final answer. | Lesson 08 |
| **Tool** | A deterministic function or API call used by an agent. | Lesson 08 |
| **Tool observation** | The recorded evidence for a tool call, including arguments, result, latency, and errors. | Lesson 08 |
| **Guardrail** | A safety, policy, or compliance check that can allow, warn, or block output before the user relies on it. | Lesson 11 / 15 |
| **Rubric** | The rulebook for deciding which score value a human reviewer, rule, or judge should assign. | Lesson 12 |
| **Score** | A quality or outcome signal attached to a trace or observation. Scores follow a **verdict / category / severity** decomposition pattern: three separate signals per judgement family so routing, ownership, and escalation logic can each use the right dimension. | Lesson 12 |
| **Eval** | A rubric, rule, human review, or judge that measures model or agent quality. | Lesson 12 |
| **Evaluator** | Code or an LLM judge that turns an output into a score. An evaluator can act as an online guardrail in the serving path or an offline guardrail over datasets, sampled traces, and experiment runs. | Lesson 12 / 14 |
| **Traditional test** | A deterministic check for a known code contract or exact expected behavior. | Lesson 13 |
| **Dataset** | A reusable collection of test examples for experiments and regression checks. | Lesson 13 / 14 |
| **Experiment** | A replay of prompts, models, tools, or judges against saved examples so outputs and scores can be compared. | Lesson 13 / 16 |
| **CI gate** | An automated release check that fails when required scores or tests do not meet the threshold. | Lesson 13 |
| **Annotation queue** | A human review worklist where selected traces are scored, corrected, or labelled. | Lesson 14 / 16 |
| **Human feedback loop** | The operating cycle where traces are captured, scores flag risk, runtime evaluators route queue review, reviewers curate dataset candidates, frozen dataset versions support experiments, offline evaluators calibrate results, and release gates decide what ships. | Lesson 16 |
| **Session** | A group of related traces, usually a multi-turn conversation for one user. | Lesson 03 / 15 |

The early lessons intentionally use only traces, spans, and generations. Agent,
tool, and guardrail types appear later once the workflows need them.

## 📄 Course Reading Material

> Before or alongside the hands-on lessons, read these reference documents:
>
> ### Score Taxonomy for Agent Quality, Feedback, and Risk Review
>
> Definitive reference for every score type, taxonomy group, and feedback-loop section used across all lessons. Includes the 5-layer evaluation taxonomy, score sources (user feedback, implicit signals, human annotation, LLM judges, business events), and detailed score definitions.
>
> - **[LLM Evaluations: Score-taxonomy.md](LLM-Evaluations-Score-taxonomy.md)**
>
> ### LLM Evaluations: A Strategic Guide for Product & Delivery Managers
>
> High-level guide explaining evaluation concepts, the 5-layer signal taxonomy (Guardrails → User Feedback → Implicit Behavior → LLM-as-a-Judge → Annotation Queues), offline vs. online evals, ROI/risk trade-offs, and decision frameworks. Written for PMs and Delivery Leads.
>
> - **[LLM Evaluations: A Strategic Guide for Product & Delivery Managers.md](LLM-Evaluations-A-Strategic-Guide-for-Product-&-Delivery-Managers.md)**
>
> ### Practical Decision and Recovery Guides
>
> - **[Course Story: Who Is Here And Why It Matters](docs/course-story.md)**
> - **[Agent Prompts For Course Platform Setup](docs/agent-platform-setup-prompts.md)**
> - **[Retail Observable Agent Runbook](docs/retail-observable-agent-runbook.md)**
> - **[Evaluation Decision Tree](docs/evaluation-decision-tree.md)**
> - **[Scorer Setup Workshop](docs/evaluation/scorer-setup-workshop.md)**
> - **[Guardrail Lifecycle Exercise](docs/guardrail-lifecycle-exercise.md)**
> - **[Annotation Queue Workshop](docs/annotation-queue-workshop.md)**
> - **[Common Mistakes and Recovery Guide](docs/common-mistakes.md)**

>
>

---

Welcome to **Langfuse 101**! This course teaches you how to instrument realistic AI agent applications using Langfuse. Rather than isolated examples, the course follows a progressive narrative: we will build and instrument a **Customer Support & Retail AI Agent**.

By the end of this course, you will understand how to gain full observability into complex agent workflows, from basic spans all the way up to multi-agent cost monitoring and guardrails.

Course design, implementation, and learning materials by **Byron Thanopoulos**.

All lessons send telemetry to a local Langfuse instance. Some lessons also call Azure OpenAI or Anthropic for model output or judge scoring; those provider keys are separate from Langfuse.

> **Tip — AI coding skills for this repo (and any repo)**
>
> Install the [IcodeNet agent skills](https://github.com/IcodeNet/agent-skills)
> to get context-aware help when asking questions, extending examples, or
> building new features on top of this course:
>
> ```bash
> npx github:IcodeNet/agent-skills
> ```
>
> The skills work in any repository — not just this one.

## First step: start the course guide app

![Course Guide](docs/images/course-guide.png)
![Learning Ladder](docs/images/learning-ladder.png)
![Learner Concept Map](docs/images/learner-concept-map.png)

Run the interactive guide first. It serves `00-course-guide`, shows the lesson
order, and keeps the current lesson README and concept map beside the learning
tasks.

The guide also includes a **Scenario map** tab. Use it when you know what you
are trying to inspect in Langfuse but do not know which lesson covers it.
Clicking a scenario jumps straight to the relevant lesson README.

```bash
cd 00-course-guide
npm install
npm run dev
```

Open the local URL printed by Vite, usually <http://localhost:5173>. Then follow
the guide from the course story into `00a-platform-setup`, local Langfuse setup,
and the lessons.

Before setup, read the simple-English [Course Story](docs/course-story.md). It
introduces Flo, Northwind, Langfuse, review queues, datasets such as
`user-approved-responses`, experiments, CI gates, and what comes next after each
major step.

If you want an AI coding agent to help prepare your machine, use
[Agent Prompts For Course Platform Setup](docs/agent-platform-setup-prompts.md).
Those prompts guide the agent through platform checks, missing-tool installs,
local Langfuse startup, `.env` preparation, and a smoke test without asking you
to paste secrets into chat.

## Course Map & Incremental Learning Path

This course uses a **micro-increment learning ladder**. Instead of throwing you into a massive agent codebase, each lesson has one primary learning objective. Capstone lessons combine earlier concepts into a realistic workflow.

New to the repo? Start with the interactive guide in [`00-course-guide`](00-course-guide/). It shows the recommended order, what to do in each lesson, and an always-visible concept map that previews how each idea leads to the next.

Inside many lessons (like 04 through 15), you will find tiny, step-by-step progressive scripts (`01_...`, `02_...`, `03_...`). Run them in order. This ensures you master the exact "diff" in observability before moving on.

The folder numbers now match the recommended learning order. The only exception is `99-ticket-project`, which stays numbered as an advanced workshop outside the main ladder.

Because the course runs against a local Langfuse instance, lessons should prefer solid end-to-end examples whenever the concept supports it: create the trace, attach the relevant score or metadata, route the trace or run item when there is an operational follow-up, and tell the learner exactly where to verify the result in Langfuse. Lesson 08 in `99-ticket-project` now follows this shape for PII masking: trace -> decomposed PII scores -> compliance review queue.

For the smoothest path into the capstones, use this sequence:

```text
00-course-guide -> Course Story -> 00a-platform-setup -> 00b-langfuse-local-setup -> 01 -> 02 -> 03 -> 04 -> 05 -> 06 -> 07 -> 08 -> 09 -> 10 -> 11 -> 12 -> 13 -> 14 -> 14b -> 15 -> Capstone Prep -> 16 -> 17 -> 18 -> 19 -> 99
```

Before lesson 16 or `99-ticket-project`, read
[`docs/capstone-prep.md`](docs/capstone-prep.md). It explains how scores, CI
gates, evaluation methods, and production metadata combine into the feedback-loop
capstones.

When you want the production-style operating path, use
[`docs/retail-observable-agent-runbook.md`](docs/retail-observable-agent-runbook.md).
It links each scenario to the simple next step: trace, feedback, queue, dataset,
judge calibration, experiment, CI, owner routing, and prompt rollback.

When a team needs to decide which scorers to build first, use the standalone
[`docs/evaluation/scorer-setup-workshop.md`](docs/evaluation/scorer-setup-workshop.md).
It defines every required concept and walks from one user journey to score
configs, queue routing, datasets, trace evidence, and a first runnable check.

When you want to connect guardrails to production safety end to end, use
[`docs/guardrail-lifecycle-exercise.md`](docs/guardrail-lifecycle-exercise.md).
It follows one blocked response from live guardrail decision to Langfuse evidence,
alert/risk routing, dataset evidence, offline evaluator, and CI gate.

When a guide names an operating process, use this practice map to jump to the concrete course example:

| Process mentioned | Practice it here |
|---|---|
| Trace/span capture | [`01-minimal-span`](01-minimal-span/) and [`04-basic-tracing`](04-basic-tracing/) |
| Context propagation across a workflow | [`03-context-propagation`](03-context-propagation/) and [`15-sessions-users-production`](15-sessions-users-production/) |
| Tool-call observability and tool-change validation | [`08-tool-calling`](08-tool-calling/) and [`16-user-feedback-loop/backend/tool_eval.py`](16-user-feedback-loop/backend/tool_eval.py) |
| Prompt promotion or rollback | [`07-prompt-templates-labels`](07-prompt-templates-labels/) and lesson 16 managed prompts |
| Online guardrail decision | [`11-hierarchical-guardrails`](11-hierarchical-guardrails/) |
| Guardrail incident lifecycle | [`docs/guardrail-lifecycle-exercise.md`](docs/guardrail-lifecycle-exercise.md) and [`15-sessions-users-production/04_guardrail_lifecycle.py`](15-sessions-users-production/04_guardrail_lifecycle.py) |
| Score creation and decomposition | [`12-evaluations-scores`](12-evaluations-scores/) |
| CI evaluation gate | [`13-ci-validation-gating`](13-ci-validation-gating/) |
| Choosing eval method | [`14-evaluation`](14-evaluation/) and [`docs/evaluation-decision-tree.md`](docs/evaluation-decision-tree.md) |
| Correlation, tags, and metadata design | [`14b-correlation-tags-metadata`](14b-correlation-tags-metadata/) |
| Choosing scorer setup | [`docs/evaluation/scorer-setup-workshop.md`](docs/evaluation/scorer-setup-workshop.md) |
| Annotation queue calibration | [`docs/annotation-queue-workshop.md`](docs/annotation-queue-workshop.md) and [`16-user-feedback-loop/backend/seed_calibration_traces.py`](16-user-feedback-loop/backend/seed_calibration_traces.py) |
| Dataset, judge, experiment, release loop | [`16-user-feedback-loop`](16-user-feedback-loop/) and [`docs/retail-observable-agent-runbook.md`](docs/retail-observable-agent-runbook.md) |
| External financial benchmark comparison | [`17-financebench-evaluation`](17-financebench-evaluation/) |
| Deployed chat feedback loop and prompt/model release gate | [`18-librechat-langfuse-actions`](18-librechat-langfuse-actions/) |
| Dashboard and widget automation | [`19-dashboard-widgets`](19-dashboard-widgets/) and [`scripts/langfuse/create_dashboard_widgets.py`](scripts/langfuse/create_dashboard_widgets.py) |
| Advanced production workflow | [`99-ticket-project`](99-ticket-project/) |

If you are deciding which evaluation method to use, start with
[`docs/evaluation-decision-tree.md`](docs/evaluation-decision-tree.md). If you
hit setup or interpretation issues while following lessons, use
[`docs/common-mistakes.md`](docs/common-mistakes.md).

## Role-based learning paths

Use the full ladder if you want the complete journey. If you want a focused path, start here:

- Junior developer path:
	`00-course-guide -> 00a -> 00b -> 01 -> 02 -> 03 -> 04 -> 05 -> 08 -> 10 -> 11 -> 14b -> 15 -> 16 -> 19`
- Product manager path:
	`00-course-guide -> 12 -> 13 -> 14 -> 14b -> docs/capstone-prep.md -> 16 -> 17 -> 18 -> 19 -> docs/annotation-queue-playbook.md`
- Senior developer path:
	`00-course-guide -> 01 -> 03 -> 04 -> 08 -> 09 -> 10 -> 11 -> 13 -> 14 -> 14b -> 15 -> 16 -> 17 -> 18 -> 19 -> 99`

For PM and delivery operations on human review, use
[`docs/annotation-queue-playbook.md`](docs/annotation-queue-playbook.md), then
practice it with [`docs/annotation-queue-workshop.md`](docs/annotation-queue-workshop.md).

### Phase 1: Foundation
*Getting visibility into the black box of LLM calls.*
- [`01-minimal-span`](01-minimal-span/): The smallest trace — a single timed span
- [`02-trace-openai-call`](02-trace-openai-call/): Trace an LLM call as a generation (tokens, latency, cost)
- [`03-context-propagation`](03-context-propagation/): Trace IDs, tags, user IDs, and session IDs across related turns
- [`04-basic-tracing`](04-basic-tracing/): Three tracing styles: manual SDK, `@observe` decorator, context manager
- [`05-llm-instrumentation`](05-llm-instrumentation/): Generation spans across providers: Azure OpenAI and Anthropic

### Phase 2: Prompt Operations
*Moving prompts out of code and managing them safely.*
- [`06-prompt-management`](06-prompt-management/): Store and fetch prompts from Langfuse instead of hardcoding them
- [`07-prompt-templates-labels`](07-prompt-templates-labels/): Template variables, prompt versions, and deployment labels

### Phase 3: Agent Instrumentation
*Tracing the complex workflows that make an LLM into an agent.*
- [`08-tool-calling`](08-tool-calling/): Tool spans, function-calling, retry/fallback with WARNING/ERROR levels
- [`09-langchain-integration`](09-langchain-integration/): LangChain LCEL + LangGraph tracing via `CallbackHandler`
- [`10-multi-agent-systems`](10-multi-agent-systems/): Supervisor pattern, parallel fan-out, adversarial debate
- [`11-hierarchical-guardrails`](11-hierarchical-guardrails/): Nested agent spans, guardrails, streaming (Python + TS)

### Phase 4: Quality & Production
*Evaluating outputs, managing costs, and safely running in production.*
- [`12-evaluations-scores`](12-evaluations-scores/): Attach quality scores to generations, including LLM-as-judge
- [`13-ci-validation-gating`](13-ci-validation-gating/): Gate a CI pipeline on Langfuse experiment results
- [`14-evaluation`](14-evaluation/): Inline judge, post-hoc human feedback, batch rule-based metrics
- [`14b-correlation-tags-metadata`](14b-correlation-tags-metadata/): Correlation, tags, and metadata design before production operations
- [`15-sessions-users-production`](15-sessions-users-production/): Session tracking, cost budgets, guardrail-triggered alerting
- [`docs/capstone-prep`](docs/capstone-prep.md): Bridge scores, gates, evaluation methods, and production metadata before the capstones
- [`16-user-feedback-loop`](16-user-feedback-loop/): Capstone 1 — feedback operating loop with React UI + FastAPI
- [`19-dashboard-widgets`](19-dashboard-widgets/): Reusable dashboard widgets for feedback, compliance, tools, sessions, latency, cost, and versions

### Phase 5: Advanced Scenarios (The Ticket Project)
*A separate, self-contained workshop focusing on dataset-driven evaluation and compliance.*
- [`99-ticket-project`](99-ticket-project/): Capstone 2 — advanced applied workshop covering dataset experimentation, PII masking, online async evaluation, cost gates, and prompt A/B testing on a support ticket processing agent.

---

## 0. Platform setup (first time only)

Start with the full platform checklist: [`00a-platform-setup`](00a-platform-setup/). It covers WSL2/Ubuntu, Linux, macOS, Python, Node, Docker, VS Code extensions, and IntelliSense.

The course baseline at the time of these changes is:

| Tool | Version baseline |
|---|---:|
| Python | 3.12 |
| Langfuse Python SDK | 4.14.0 |
| Langfuse JS SDK | 5.9.1 family for lesson 11 TypeScript |
| Local Langfuse app | Self-hosted v3 Docker images |
| Node.js | 20 LTS or newer |

Get Docker and git installed for your OS, then come back here.

| Platform | Instructions |
|---|---|
| **Windows 11** | WSL2 + Ubuntu + Docker Engine — [platform guide](00a-platform-setup/#windows-11-with-wsl2-and-ubuntu) |
| **macOS** | Homebrew + Docker Desktop or OrbStack — [platform guide](00a-platform-setup/#macos) |
| **Linux** | Docker Engine + Compose plugin — [platform guide](00a-platform-setup/#native-ubuntu-or-debian-linux) |

### Python tooling for lessons (`uv` + `uvx`)

All Python lessons in this repo use `uv` as the package/environment manager.
`uvx` is included with the same install and is useful for running one-off Python
tools without managing extra environments.

Use Python 3.12 for every Python lesson. Each `pyproject.toml` declares
`requires-python = ">=3.12"`, and the lockfiles pin the Langfuse Python SDK to
`4.14.0`.

Install once (Linux/macOS/WSL):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

If `uv` is not found after install, add it to your shell PATH:

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

Quick check:

```bash
uv --version
uvx --version
```

For each lesson folder, run from the folder that contains `pyproject.toml`.
Then use the command shown in that lesson's README. The common shapes are:

```bash
uv sync
uv run python main.py    # lessons 01-03 and 06-07, plus 12-13 and 14b
# or:
uv run python 01_simple_trace.py  # lesson 04, with similar numbered scripts in later lessons
```

Use `uv run ...` directly; you do not need `source .venv/bin/activate`.

## 1. Run Langfuse locally first

Every lesson sends traces to a local Langfuse at `http://localhost:3000`.
Start it with Docker Compose:

```bash
cd 00b-langfuse-local-setup
docker compose pull
docker compose up -d
```

Use `docker compose pull` before workshops or demos so the self-hosted Langfuse
v3 images are current when you run the course.

Then open <http://localhost:3000>, create a project, and copy its API keys.
Full guide: [`00b-langfuse-local-setup/README.md`](00b-langfuse-local-setup/README.md).

## 2. Configure a lesson

Each lesson reads credentials from its own `.env` file (copy from the folder's
`.env.example`):

```
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=http://localhost:3000
AZURE_OPENAI_API_KEY=...
AZURE_OPENAI_BASE_URL=https://<resource>.openai.azure.com/openai/v1
AZURE_OPENAI_MODEL=gpt-4o
```

**Full setup guide — where to get each key (Langfuse + Azure AI Foundry, with
screenshots): [`docs/env-setup.md`](docs/env-setup.md).**

> `.env` files are gitignored — never commit real keys.

### Credential and runtime matrix

| Lessons | Langfuse local keys | Azure OpenAI | Anthropic | Node.js |
|---|---|---|---|---|
| 01, 03, 04, 13, 14b | Required | Not required | Not required | Not required |
| 02, 05-12, 14-15 | Required | Required for live model/judge calls | Not required | Not required |
| 05 | Required | Required for OpenAI script | Required for Anthropic script | Not required |
| 11 Python | Required | Required | Not required | Not required |
| 11 TypeScript | Required | Required | Not required | Required |
| 16 rungs 1-4 | Required | Not required | Not required | Required for frontend |
| 16 judges/experiments | Required | Required | Not required | Required for frontend |
| 19 dashboard widgets | Required to create widgets | Not required | Not required | Not required |
| 99-ticket-project | Required | Required | Not required | Not required |

## 3. Lessons (in order)

If you wish to run them strictly sequentially, here is the full list. Each numbered folder is one lesson. Some lessons have a single `main.py`; others have progressive scripts that build on each other within the same concept. Lesson 16 is a capstone-style app that combines feedback, datasets, judges, experiments, sessions, and CI gates; it is easiest after lessons 12, 13, 14, 14b, and 15.

| # | Folder | Langfuse concept | Phase |
|---|--------|------------------|-------|
| Guide | [`00-course-guide`](00-course-guide/) | Interactive course ladder and concept map | Start here |
| Setup | [`00a-platform-setup`](00a-platform-setup/) | OS, Python, Node, Docker, VS Code, and WSL setup | Setup |
| Local | [`00b-langfuse-local-setup`](00b-langfuse-local-setup/) | Run the full Langfuse stack locally with Docker Compose | Setup |
| 01 | [`01-minimal-span`](01-minimal-span/) | The smallest trace — a single timed span | Phase 1: Foundation |
| 02 | [`02-trace-openai-call`](02-trace-openai-call/) | Trace an LLM call as a generation (tokens, latency, cost) | Phase 1: Foundation |
| 03 | [`03-context-propagation`](03-context-propagation/) | Trace IDs, tags, user IDs, and session IDs across related turns | Phase 1: Foundation |
| 04 | [`04-basic-tracing`](04-basic-tracing/) | Three tracing styles: manual SDK, `@observe` decorator, context manager | Phase 1: Foundation |
| 05 | [`05-llm-instrumentation`](05-llm-instrumentation/) | Generation spans across providers: Azure OpenAI and Anthropic | Phase 1: Foundation |
| 06 | [`06-prompt-management`](06-prompt-management/) | Store and fetch prompts from Langfuse instead of hardcoding them | Phase 2: Prompt Operations |
| 07 | [`07-prompt-templates-labels`](07-prompt-templates-labels/) | Template variables, prompt versions, and deployment labels | Phase 2: Prompt Operations |
| 08 | [`08-tool-calling`](08-tool-calling/) | Tool spans, function-calling, retry/fallback with WARNING/ERROR levels | Phase 3: Agent Instrumentation |
| 09 | [`09-langchain-integration`](09-langchain-integration/) | LangChain LCEL + LangGraph tracing via `CallbackHandler` | Phase 3: Agent Instrumentation |
| 10 | [`10-multi-agent-systems`](10-multi-agent-systems/) | Supervisor pattern, parallel fan-out, adversarial debate | Phase 3: Agent Instrumentation |
| 11 | [`11-hierarchical-guardrails`](11-hierarchical-guardrails/) | Nested agent spans, judge, guardrails, streaming (Python + TypeScript) | Phase 3: Agent Instrumentation |
| 12 | [`12-evaluations-scores`](12-evaluations-scores/) | What evals are, how they differ from tests, and how scores attach to generations | Phase 4: Quality & Production |
| 13 | [`13-ci-validation-gating`](13-ci-validation-gating/) | Bridge traditional CI tests and Langfuse experiment gates | Phase 4: Quality & Production |
| 14 | [`14-evaluation`](14-evaluation/) | Choose between tests, rules, humans, inline judges, post-hoc feedback, and batch metrics | Phase 4: Quality & Production |
| 14b | [`14b-correlation-tags-metadata`](14b-correlation-tags-metadata/) | Design correlation, tags, and metadata before production operations | Phase 4: Quality & Production |
| 15 | [`15-sessions-users-production`](15-sessions-users-production/) | Session tracking, cost budgets, guardrail-triggered alerting | Phase 4: Quality & Production |
| Prep | [`docs/capstone-prep`](docs/capstone-prep.md) | Bridge scores, CI gates, evaluation methods, and production metadata before capstones | Phase 4: Quality & Production |
| 16 | [`16-user-feedback-loop`](16-user-feedback-loop/) | Capstone feedback loop: React UI + FastAPI, scores, datasets, judges, experiments, sessions, CI gates | Phase 4: Quality & Production |
| 19 | [`19-dashboard-widgets`](19-dashboard-widgets/) | Reusable Langfuse dashboard widgets for feedback, compliance, tools, sessions, latency, cost, and versions | Phase 4: Quality & Production |
| 99 | [`99-ticket-project`](99-ticket-project/) | Advanced 10-step ladder (Datasets, PII Masking, A/B Testing, Online Evals) | Phase 5: Advanced Scenarios |

New to the tooling? See [Python tooling for lessons (`uv` + `uvx`)](#python-tooling-for-lessons-uv--uvx) first.

## 4. Run a lesson

**Single-file lessons** have a `main.py` entry point:

```bash
cd 0X-<folder>
uv sync                 # install deps
cp .env.example .env    # fill in your keys
uv run python main.py   # no .venv activation needed
```

**Progressive-script lessons** contain numbered files per lesson. Use each lesson's README for the exact file names:

```bash
cd 04-basic-tracing
uv sync
cp .env.example .env    # fill in your keys
uv run python 01_simple_trace.py      # start here
uv run python 02_decorator_tracing.py # then this
uv run python 03_context_manager.py   # then this
```

For example, lesson 14 starts with `uv run python 01_llm_as_judge.py`, lesson
14b uses `uv run python main.py`, and lesson 15 starts with
`uv run python 01_session_tracking.py`.

Lesson `11` ships both a Python and TypeScript version — see
[`11-hierarchical-guardrails/node-ex`](11-hierarchical-guardrails/node-ex/).

## 5. Reset Langfuse between runs

To start with a clean slate before a demo or a fresh learning session:

```bash
uv run --with requests python scripts/reset_project.py
```

This deletes all traces, scores, prompts, and datasets from the local project via
the Langfuse API. It also archives learner-created score configs while keeping
the core lesson score configs needed for the evaluation walkthrough. API keys and
project configuration are preserved — you do not need to re-create the project.

---

**Notice:**
All educational materials, course concepts, curriculum structures, and delivery formats are the intellectual property of Byron Thanopoulos.
