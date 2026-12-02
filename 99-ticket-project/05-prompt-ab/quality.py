"""Deterministic quality checks.
Docs: https://langfuse.com/docs/evaluation/evaluation-methods/scores-via-sdk
"""


def quality_check(summary: str) -> tuple[bool, str]:
    """Deterministic quality gate: word count 5-40 words."""
    words = len(summary.split())
    if 5 <= words <= 40:
        return True, f"word count OK ({words} words)"
    return False, f"word count FAIL ({words} words, expected 5-40)"
