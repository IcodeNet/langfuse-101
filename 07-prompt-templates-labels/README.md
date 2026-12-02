# 07 · Prompt Templates & Labels

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../00a-platform-setup/).

## Concept introduced

Use prompt variables, versions, and labels to control prompt deployments safely across environments.
Docs: [Prompt Management Get Started](https://langfuse.com/docs/prompt-management/get-started), [Prompt Version Control](https://langfuse.com/docs/prompt-management/features/prompt-version-control).

Prompts with variables, versions and deployment labels.

- `{{variables}}` are filled at runtime with `compile(...)`.
- Every saved change is a new **version**.
- **Labels** (production / staging / canary) point to a chosen version.

**Why it matters**
- Promote a prompt by moving a label — not by editing code.
- Roll back instantly by re-pointing the label.

**Run:** `uv run python main.py`.
No `source .venv/bin/activate` is required.

## What to look for in Langfuse

- Filter by the `07-prompt-templates-labels` tag.
- Inspect the prompt label and metadata recorded on the trace.
- Notice how the same logical prompt can be promoted through labels without changing application code.
- **Production debugging question:** "We updated the prompt template to version 4 in production. Is version 4 actually what was compiled and passed to the LLM for this request?"

## Done checklist

- You can explain how template variables are compiled at runtime.
- You can identify prompt version and deployment label behavior.
- You can describe a safe rollback by moving labels instead of editing code.

## Environment setup

- Copy `.env.example` → `.env` and fill in your keys.
- Full guide: [`../docs/env-setup.md`](../docs/env-setup.md)

Where to get the Azure Foundry model URL + key:

![Foundry model URL and key](../docs/images/foundry-keys-location.png)
