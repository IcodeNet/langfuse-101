"""Deterministic quality rule applied to the generated summary.

Concept: Deterministic rule evaluation.
A deterministic rule has no randomness, no network call, and no LLM.
Given the same input it always returns the same result — making it safe
for CI gating and immune to model drift.
Use deterministic rules as the first, cheapest quality gate.
Reach for an LLM judge (lesson 03) only when rules cannot capture the signal.
Docs: https://langfuse.com/docs/evaluation/overview
"""

_MIN_WORDS = 5
_MAX_WORDS = 40


def quality_check(summary: str) -> tuple[bool, str]:
    """Return (passed, reason) based on a word-count boundary rule."""
    word_count = len(summary.split())
    if word_count < _MIN_WORDS:
        return False, f"summary too short ({word_count} words, min {_MIN_WORDS})"
    if word_count > _MAX_WORDS:
        return False, f"summary too long ({word_count} words, max {_MAX_WORDS})"
    return True, f"word count OK ({word_count} words)"
