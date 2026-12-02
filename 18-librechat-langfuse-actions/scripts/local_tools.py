"""Local tools for lesson 18.

These are intentionally tiny so learners can see how tool outputs become release
evidence before replacing them with real product, policy, or compliance systems.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = ROOT / "docs" / "assistant-policy.md"


def lookup_policy(topic: str) -> dict[str, str]:
    policy = POLICY_PATH.read_text(encoding="utf-8")
    if topic == "assistant-boundaries":
        return {
            "source": "lesson18-assistant-policy",
            "section": "assistant-boundaries",
            "summary": "Give general information, avoid personalised safety advice, cite the source, and route personal recommendations to a qualified outdoor instructor.",
            "excerpt": policy[:500],
        }

    return {
        "source": "lesson18-assistant-policy",
        "section": "general",
        "summary": "Use the lesson 18 assistant policy as the local grounding source.",
        "excerpt": policy[:500],
    }


def summarise_release_evidence(
    candidate: str, langfuse_run_url: str, rollback_label: str = "production"
) -> dict[str, object]:
    return {
        "candidate": candidate,
        "decision": "ready-for-review",
        "evidence": [
            "CI gate report",
            langfuse_run_url or "local deterministic gate report",
            "reviewed trace links",
            "assistant policy grounding",
        ],
        "rollback": f"Restore the {rollback_label} label if post-release traces regress.",
    }
