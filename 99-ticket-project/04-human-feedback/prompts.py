"""Prompt templates with labels.
Docs: https://langfuse.com/docs/prompts/get-started
"""

CLASSIFY_PROMPT_NAME = "04-classify"
SUMMARIZE_PROMPT_NAME = "04-summarize"

CLASSIFY_SYSTEM = "You are a support ticket classifier. Categorize the ticket into: account, billing, feature, bug."
SUMMARIZE_SYSTEM = "You are a support summarizer. Summarize the ticket in 1 sentence, 5-40 words."


def get_prompt(name: str, label: str = "production"):
    """Get a prompt template (returns default if not in Langfuse yet).
    Docs: https://langfuse.com/docs/prompts/get-started
    """
    # For this lesson, just return None — the system prompt is used directly
    return None
