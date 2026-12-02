# 19 · Dashboards & Widgets

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../00a-platform-setup/).

## Concept introduced

Dashboards turn the course's traces, sessions, scores, observations, and version metadata into operating questions. A widget is one reusable chart definition. A dashboard is the place where you arrange those widgets for a team workflow.

This lesson uses a small Python utility as an example of dashboard-as-code. It does not create traces itself. Instead, it expects data from earlier Python lessons:

- Lesson 15 creates session, user, cost, and guardrail production metadata.
- Lesson 16 creates `user_feedback`, `business-outcome`, `faithfulness`, compliance scores, tool scores, datasets, and experiment evidence.
- Lesson 17 and Lesson 18 add benchmark, release, prompt/model, and deployed-chat comparison signals.

## Why this belongs after the feedback loop

A dashboard is useful only when the underlying telemetry has stable names, consistent score configs, and a shared correlation/tag/metadata contract. Earlier lessons teach those ingredients one at a time, especially [14b · Correlation, Tags & Metadata](../14b-correlation-tags-metadata/). This lesson puts them into the questions a PM, delivery lead, support analyst, compliance reviewer, or senior engineer asks every week:

- Are users finding Flo's answers useful?
- Did helpful-looking answers produce the intended business outcome?
- Are compliance warnings or failures rising?
- Which sessions have repeated negative feedback?
- Are latency, token use, or model cost drifting?
- Did a prompt, model, or agent version change make quality worse?

## Run the example

First create traces and scores by running Lessons 15 and 16. Then preview the widget payloads:

```bash
uv run python scripts/langfuse/create_dashboard_widgets.py --dry-run
```

List available widgets:

```bash
uv run python scripts/langfuse/create_dashboard_widgets.py --list
```

Create all widgets in your configured Langfuse project:

```bash
uv run python scripts/langfuse/create_dashboard_widgets.py
```

Create only a few widgets:

```bash
uv run python scripts/langfuse/create_dashboard_widgets.py --only "Course Dashboards - Helpful rate|Course Dashboards - Compliance verdicts"
```

Scope widgets to one tracing environment when your traces include environment metadata:

```bash
uv run python scripts/langfuse/create_dashboard_widgets.py --environment local
```

Use `--environment all` when you want widgets without an environment filter.

## Environment setup

The dry run does not need secrets. Creating widgets requires Langfuse API keys:

```bash
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=http://localhost:3000
```

The script reads `.env` from the repo root or the current directory. It also accepts `LANGFUSE_BASEURL` or `--base-url` if your Langfuse URL is not the course-local default.

## Files

| File | Concept |
|---|---|
| `../scripts/langfuse/dashboard_widget_definitions.py` | Course-specific widget payloads for feedback, business outcome, compliance, tools, sessions, latency, tokens, cost, and versions |
| `../scripts/langfuse/create_dashboard_widgets.py` | Standard-library Python script that dry-runs or posts those widget definitions to Langfuse |

## How to read the definitions

Each widget has the same shape:

```text
view        -> which Langfuse table the widget queries, such as scores-numeric or observations
dimensions  -> how rows are grouped, such as sessionId, stringValue, name, or traceVersion
metrics     -> what is counted, averaged, summed, or percentiled
filters     -> which course signal the widget targets, such as user_feedback or compliance_verdict
chartType   -> how Langfuse renders the result
```

For example, helpful rate is an average over numeric score rows named `user_feedback`. Compliance verdicts are categorical counts over score rows named `compliance_verdict`, grouped by `stringValue`.

## What to look for in Langfuse

- Open Dashboards and create or select an operational dashboard.
- Add the reusable widgets created by the script.
- Filter or drill down by lesson tags such as `15-sessions-users-production`, `16-user-feedback-loop`, `17-financebench-evaluation`, and `18-librechat-langfuse-actions`.
- Open the trace behind a bad score and follow `score.traceId -> trace.id -> trace.sessionId`.
- Compare score widgets with observation widgets so quality, cost, latency, and trace shape are not interpreted in isolation.

## Done checklist

- You can explain the difference between a dashboard and a widget.
- You can identify which score or observation field each widget reads.
- You can run a dry run without Langfuse credentials.
- You can create reusable widgets with Langfuse API keys.
- You can place widgets on a Langfuse dashboard and use them to triage traces from Lessons 15 and 16.
- You can explain why stable names and score configs must exist before dashboard automation is useful.