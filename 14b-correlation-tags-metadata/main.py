"""14b-correlation-tags-metadata — Design the context contract.

WHY this matters
----------------
Lessons 03 and 14 show the mechanics of propagation and evaluation. Production
teams need one more discipline: deciding which fields correlate traces, which
fields should be broad tags, and which fields are stable metadata for routing,
review, dashboards, and dataset promotion.

Key concepts
------------
- Correlation connects related evidence with session_id, user_id, trace_id, and
  request/source IDs.
- Tags are coarse, low-cardinality buckets learners can filter in Langfuse.
- Metadata is stable structured context for routing, dashboards, and reproducible
  review.
- Observation metadata can be narrower than trace metadata when it describes one
  retrieval, tool, guardrail, or model step.

Run
---
    uv run python main.py
"""

import os
import time
import uuid
from typing import Any

from dotenv import load_dotenv
from langfuse import Langfuse, propagate_attributes

load_dotenv()

langfuse = Langfuse(
    public_key=os.environ["LANGFUSE_PUBLIC_KEY"],
    secret_key=os.environ["LANGFUSE_SECRET_KEY"],
    host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
)

LESSON_TAG = "14b-correlation-tags-metadata"
USER_ID = "cust-correlation-14b"
AGENT_VERSION = "flo-2026.07-correlation-demo"
ENVIRONMENT = "local-course"

QUESTIONS = [
    "Can Flo compare delivery options for my club's group order?",
    "Does this answer need compliance review before I send it to a client?",
    "Can we save this example for a release regression check?",
]

CORRELATION_BENEFITS = [
    (
        "session_id",
        "Replay the full user journey",
        "Lesson 15 sessions, Lesson 16 feedback triage, Lesson 19 conversation widgets",
    ),
    (
        "user_id",
        "Group usage, cost, and repeated issues by customer",
        "Lesson 15 user/cost analysis and Lesson 19 user-impact dashboards",
    ),
    (
        "trace_id",
        "Attach feedback to the exact execution after the response is shown",
        "Lesson 14 post-hoc feedback and Lesson 16 user feedback scores",
    ),
    (
        "request_id",
        "Connect Langfuse evidence back to app logs, tickets, and incidents",
        "Lesson 15 alert follow-up and Lesson 18 deployed chat triage",
    ),
    (
        "source_trace_id",
        "Preserve provenance when a trace becomes review or dataset evidence",
        "Lesson 16 approved examples, Lesson 17 benchmark runs, and 99-ticket-project datasets",
    ),
]


def stable_trace_metadata(
    turn_number: int, request_id: str, risk_level: str
) -> dict[str, Any]:
    return {
        "environment": ENVIRONMENT,
        "agent_version": AGENT_VERSION,
        "journey_step": f"turn_{turn_number}",
        "request_id": request_id,
        "risk_level": risk_level,
        "customer_segment": "sme",
        "prompt_label": "production-shape",
    }


def answer_without_llm(question: str) -> str:
    if "compliance" in question:
        return "Route this draft for compliance review because it touches safety-critical gear guidance."
    if "release regression" in question:
        return "Save the sanitized prompt, expected behavior, source trace ID, and policy metadata as dataset evidence."
    return "Flo can compare delivery features, but safety claims about technical gear need policy-grounded wording."


def record_turn(
    session_id: str,
    turn_number: int,
    question: str,
    source_trace_id: str | None = None,
) -> str:
    request_id = f"req-14b-{uuid.uuid4().hex[:8]}"
    risk_level = "high" if "compliance" in question else "medium"
    metadata = stable_trace_metadata(turn_number, request_id, risk_level)
    if source_trace_id:
        metadata["source_trace_id"] = source_trace_id

    with propagate_attributes(
        session_id=session_id,
        user_id=USER_ID,
        tags=[LESSON_TAG, "production-shape", "metadata-contract"],
        metadata=metadata,
    ):
        trace_span = langfuse.start_observation(
            name=f"14b.turn-{turn_number}.support-intake",
            as_type="span",
            input={"question": question},
        )

        retrieval_span = trace_span.start_observation(
            name="14b.retrieve-policy-context",
            as_type="span",
            input={"query": question},
            metadata={
                "retrieval_source": "course_policy_snippets",
                "policy_area": "parcel_delivery_protection",
            },
        )
        time.sleep(0.05)
        retrieval_span.update(
            output={
                "snippet": "Use approved policy language for returns windows and eligibility.",
            }
        )
        retrieval_span.end()

        if risk_level == "high":
            review_span = trace_span.start_observation(
                name="14b.route-risk-review",
                as_type="span",
                metadata={
                    "review_reason": "safety_critical_gear_guidance",
                    "owner_team": "compliance",
                },
            )
            time.sleep(0.05)
            review_span.update(output={"route": "annotation_queue"})
            review_span.end()

        answer = answer_without_llm(question)
        trace_span.update(output={"answer": answer})
        trace_span.end()

    return trace_span.trace_id


def main() -> None:
    session_id = f"session-14b-{uuid.uuid4().hex[:8]}"
    source_trace_id: str | None = None

    print(f"user_id: {USER_ID}")
    print(f"session_id: {session_id}")
    print(f"tag: {LESSON_TAG}\n")

    for turn_number, question in enumerate(QUESTIONS, start=1):
        trace_id = record_turn(session_id, turn_number, question, source_trace_id)
        if source_trace_id is None:
            source_trace_id = trace_id
        print(f"turn {turn_number} trace_id: {trace_id}")

    langfuse.flush()
    print(
        "\nOpen http://localhost:3000 and filter by tag 14b-correlation-tags-metadata."
    )
    print("Then open the session view for the printed session_id.")
    print("\nCorrelation benefit map:")
    for field, benefit, later_lesson in CORRELATION_BENEFITS:
        print(f"- {field}: {benefit} -> {later_lesson}")


if __name__ == "__main__":
    main()
