"""Managed prompt names, inline defaults, and the prompt loader.

Concept: Prompt identity discipline.
Prompts are fetched from Langfuse by NAME + LABEL, not by version number.
A label (e.g. "production") is a named pointer to a specific version.
Promoting a new version = re-labelling in the UI, zero code change.
Each generation links back to the exact prompt version via prompt=lf_prompt,
so you can always trace which prompt produced which output.
Docs: https://langfuse.com/docs/prompts/get-started
"""

from config import langfuse

# ── Managed prompt names ──────────────────────────────────────────────────────
# Create prompts with these names in the Langfuse UI to override the defaults.
CLASSIFY_PROMPT_NAME = "99-ticket-classify"
SUMMARIZE_PROMPT_NAME = "99-ticket-summarize"

# ── Inline defaults ───────────────────────────────────────────────────────────
# Used when the managed prompt hasn't been published yet (first run, CI, etc.).
# This makes the pipeline runnable without any Langfuse UI setup.
CLASSIFY_SYSTEM = (
    "You are a support-ticket classifier. "
    "Classify the ticket into exactly one of: billing, technical, account, other. "
    "Reply with only the category label, lowercase, no punctuation."
)

SUMMARIZE_SYSTEM = (
    "You are a support-ticket summarizer. "
    "Write a concise one-sentence summary (≤ 40 words) of the issue described. "
    "Do not include the customer name, account number, or PII."
)


def get_prompt(name: str):
    """Fetch the production-labelled prompt from Langfuse, or return None.

    Concept: Prompt identity — fetch by label, fall back gracefully.
    Docs: https://langfuse.com/docs/prompts/get-started#fetch-a-prompt
    """
    try:
        # Fetch by label so promoting a new version needs no code change.
        return langfuse.get_prompt(name, type="chat", label="production")
    except Exception:
        # Prompt not yet published — the inline default will be used instead.
        return None
