# 06 · Prompt Management

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../00a-platform-setup/).

## Concept introduced

Move prompts from code into Langfuse so they can be versioned and updated without redeploying.
Docs: [Prompt Management Get Started](https://langfuse.com/docs/prompt-management/get-started).

Keep your prompt in Langfuse instead of hard-coded in the app.

- Fetch a named prompt at runtime with `get_prompt`.
- Create it on first run with `create_prompt`.
- Edit the wording in the Langfuse UI — no code change or redeploy.

**Why it matters**
- Non-engineers can change prompts safely.
- You get version history for free.

**Run:** `uv run python main.py`.
No `source .venv/bin/activate` is required.

## What to look for in Langfuse

- Filter by the `06-prompt-management` tag.
- Open the generation and check that it links back to the managed prompt version.
- Compare the rendered prompt input with the prompt in Langfuse; the lesson is about making prompt changes visible and versioned instead of hidden in code.
- **Production debugging question:** "If the AI started giving wrong answers at 3:00 PM, did someone deploy code, or did someone edit the prompt block in Langfuse at 2:55 PM?"

## Done checklist

- You can fetch a managed prompt from Langfuse at runtime.
- You can identify prompt version linkage from the trace.
- You can explain why prompt updates can be shipped without redeploying app code.

## Environment setup

- Copy `.env.example` → `.env` and fill in your keys.
- Full guide: [`../docs/env-setup.md`](../docs/env-setup.md)

Where to get the Azure Foundry model URL + key:

![Foundry model URL and key](../docs/images/foundry-keys-location.png)
