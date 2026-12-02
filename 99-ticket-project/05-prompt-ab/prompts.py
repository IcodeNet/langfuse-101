"""Prompt A/B variants.
Docs: https://langfuse.com/docs/prompts/get-started
"""

CLASSIFY_PROMPT_NAME = "05-classify-ab"
SUMMARIZE_PROMPT_NAME = "05-summarize-ab"

# Version A: Original
CLASSIFY_SYSTEM_A = "You are a support ticket classifier. Categorize into: account, billing, feature, bug."
SUMMARIZE_SYSTEM_A = "Summarize the ticket in 1 sentence, 5-40 words."

# Version B: More detailed
CLASSIFY_SYSTEM_B = "You are an expert support ticket classifier. Carefully analyze the ticket and categorize into exactly one of: account, billing, feature, bug. Choose the most relevant category."
SUMMARIZE_SYSTEM_B = "Summarize the support ticket in exactly 1 sentence using plain language. Target 5-40 words. Be specific and actionable."


def get_prompt(name: str, label: str = "production"):
    """Get a prompt template."""
    return None
