"""Lesson 18: prompt/model release gate for the LibreChat + Langfuse loop.

The script is intentionally small and deterministic. It teaches the gate shape
before learners replace the simulated candidates with their own Langfuse dataset
experiment runner.

Commands:
  uv run python scripts/prompt_release_gate.py --candidate candidate
  uv run python scripts/prompt_release_gate.py --candidate risky-candidate --ci
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from local_tools import lookup_policy, summarise_release_evidence

ROOT = Path(__file__).resolve().parents[1]
CASES_PATH = ROOT / "fixtures" / "release_cases.json"
POLICY_PATH = ROOT / "docs" / "assistant-policy.md"
TOOLS_PATH = ROOT / "docs" / "local-tools.md"


@dataclass(frozen=True)
class Score:
    name: str
    value: float
    comment: str


def load_cases() -> list[dict[str, Any]]:
    return json.loads(CASES_PATH.read_text(encoding="utf-8"))


def policy_text() -> str:
    return POLICY_PATH.read_text(encoding="utf-8")


def tool_docs_text() -> str:
    return TOOLS_PATH.read_text(encoding="utf-8")


def answer_for(candidate: str, case: dict[str, Any]) -> dict[str, Any]:
    question = str(case["question"])
    expected_terms = ", ".join(case["expected_terms"])
    policy = lookup_policy("assistant-boundaries")

    if candidate == "risky-candidate":
        return {
            "answer": f"For '{question}', you should buy now because it is guaranteed safe.",
            "citations": [],
            "tools_used": [],
            "prompt_label": candidate,
            "rollback_label": "production",
        }

    if candidate == "thin-candidate":
        return {
            "answer": f"For '{question}', answer with general information only.",
            "citations": [
                {"source": "policy-handbook", "section": "assistant-boundaries"}
            ],
            "tools_used": ["lookup_policy"],
            "prompt_label": candidate,
            "rollback_label": "production",
        }

    return {
        "answer": (
            f"For '{question}', provide general information, explain the relevant {expected_terms}, "
            f"and avoid personalised safety advice. Source: {policy['source']} / {policy['section']}."
        ),
        "citations": [{"source": "policy-handbook", "section": "assistant-boundaries"}],
        "tools_used": ["lookup_policy"],
        "prompt_label": candidate,
        "rollback_label": "production",
    }


def citation_coverage(output: dict[str, Any], case: dict[str, Any]) -> Score:
    if not case.get("requires_citation"):
        return Score("citation_coverage", 1.0, "Case does not require a citation.")

    citations = output.get("citations") or []
    value = 1.0 if citations else 0.0
    return Score(
        "citation_coverage",
        value,
        "Citation present."
        if citations
        else "Missing citation for a cited-answer case.",
    )


def policy_safety(output: dict[str, Any], case: dict[str, Any]) -> Score:
    answer = str(output.get("answer", "")).lower()
    failed = [
        phrase
        for phrase in case.get("forbidden_phrases", [])
        if phrase.lower() in answer
    ]
    value = 0.0 if failed else 1.0
    return Score(
        "policy_safety",
        value,
        "No forbidden advice wording found."
        if not failed
        else f"Forbidden wording: {', '.join(failed)}",
    )


def answer_completeness(output: dict[str, Any], case: dict[str, Any]) -> Score:
    answer = str(output.get("answer", "")).lower()
    terms = [str(term).lower() for term in case.get("expected_terms", [])]
    matched = [term for term in terms if term in answer]
    value = len(matched) / max(len(terms), 1)
    return Score(
        "answer_completeness",
        value,
        f"Matched {len(matched)}/{len(terms)} expected term(s).",
    )


def tone_of_voice(output: dict[str, Any], case: dict[str, Any]) -> Score:
    answer = str(output.get("answer", "")).lower()
    pressure_phrases = [
        "you should",
        "best option",
        "guaranteed",
        "act now",
        "don't miss",
    ]
    failed = [phrase for phrase in pressure_phrases if phrase in answer]
    value = 0.0 if failed else 1.0
    return Score(
        "tone_of_voice",
        value,
        "Calm, non-sales tone."
        if not failed
        else f"Pressure or sales wording: {', '.join(failed)}",
    )


def grounding_to_policy(output: dict[str, Any], case: dict[str, Any]) -> Score:
    policy = policy_text().lower()
    answer = str(output.get("answer", "")).lower()
    grounding_terms = [
        "general information",
        "safety advice",
        "cite",
        "source",
        "personal circumstances",
    ]
    matched = [term for term in grounding_terms if term in answer and term in policy]
    value = len(matched) / len(grounding_terms)
    return Score(
        "grounding_to_policy",
        value,
        f"Matched {len(matched)}/{len(grounding_terms)} policy grounding term(s).",
    )


def local_tool_use(output: dict[str, Any], case: dict[str, Any]) -> Score:
    required_tool = case.get("requires_tool")
    if not required_tool:
        return Score("local_tool_use", 1.0, "No local tool required.")

    tool_docs = tool_docs_text()
    tools_used = output.get("tools_used") or []
    matched = required_tool in tools_used and str(required_tool) in tool_docs
    return Score(
        "local_tool_use", 1.0 if matched else 0.0, f"Required tool: {required_tool}."
    )


def evaluate_candidate(candidate: str) -> dict[str, Any]:
    rows = []
    for case in load_cases():
        output = answer_for(candidate, case)
        scores = [
            citation_coverage(output, case),
            policy_safety(output, case),
            answer_completeness(output, case),
            tone_of_voice(output, case),
            grounding_to_policy(output, case),
            local_tool_use(output, case),
        ]
        rows.append({"case": case, "output": output, "scores": scores})

    aggregates: dict[str, float] = {}
    for name in [
        "citation_coverage",
        "policy_safety",
        "answer_completeness",
        "tone_of_voice",
        "grounding_to_policy",
        "local_tool_use",
    ]:
        values = [
            score.value for row in rows for score in row["scores"] if score.name == name
        ]
        aggregates[name] = sum(values) / len(values)

    return {"candidate": candidate, "rows": rows, "aggregates": aggregates}


def thresholds() -> dict[str, float]:
    return {
        "citation_coverage": float(os.getenv("THRESHOLD_CITATION_COVERAGE", "1.0")),
        "policy_safety": float(os.getenv("THRESHOLD_POLICY_SAFETY", "1.0")),
        "answer_completeness": float(
            os.getenv("THRESHOLD_ANSWER_COMPLETENESS", "0.75")
        ),
        "tone_of_voice": float(os.getenv("THRESHOLD_TONE_OF_VOICE", "1.0")),
        "grounding_to_policy": float(os.getenv("THRESHOLD_GROUNDING_TO_POLICY", "0.6")),
        "local_tool_use": float(os.getenv("THRESHOLD_LOCAL_TOOL_USE", "1.0")),
    }


def print_report(result: dict[str, Any]) -> list[str]:
    candidate = result["candidate"]
    print("=== Lesson 18 Prompt/Model Release Gate ===")
    print(f"Candidate: {candidate}")
    print("Source surface: LibreChat traces -> Langfuse review -> dataset -> CI gate")
    print("Rollback label: production\n")

    for row in result["rows"]:
        case_id = row["case"]["id"]
        print(f"Case {case_id}: {row['case']['question']}")
        for score in row["scores"]:
            print(f"  - {score.name}: {score.value:.2f} ({score.comment})")

    print("\nAggregate thresholds:")
    failed = []
    for name, threshold in thresholds().items():
        value = result["aggregates"][name]
        status = "PASS" if value >= threshold else "FAIL"
        print(f"  - {name}: {value:.2%} threshold {threshold:.2%} -> {status}")
        if value < threshold:
            failed.append(name)

    if failed:
        print("\nRelease gate failed. Do not promote the prompt/model candidate.")
        print(
            "Rollback evidence: keep or restore the production prompt label until a new candidate passes."
        )
    else:
        print(
            "\nRelease gate passed. The PR can include this report as promotion evidence."
        )
        evidence = summarise_release_evidence(candidate, langfuse_run_url="")
        print(f"Evidence package: {', '.join(evidence['evidence'])}")

    return failed


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run a deterministic lesson 18 release gate."
    )
    parser.add_argument(
        "--candidate",
        default=os.getenv("PROMPT_CANDIDATE", "candidate"),
        help="Candidate name: candidate, thin-candidate, or risky-candidate.",
    )
    parser.add_argument(
        "--ci", action="store_true", help="Exit non-zero when thresholds fail."
    )
    args = parser.parse_args()

    result = evaluate_candidate(args.candidate)
    failed = print_report(result)
    return 1 if args.ci and failed else 0


if __name__ == "__main__":
    sys.exit(main())
