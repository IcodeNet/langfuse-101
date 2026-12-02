"""PII masking in observations.

Concepts taught:
  1. Regex-based masking — redact sensitive data
  2. Before telemetry — masking happens before data is sent to Langfuse
    3. Decomposed PII scores — verdict/category/severity explain review urgency
    4. Compliance review queue — route high-risk traces to human review
    5. Security by design — prevent leaking PII

Docs: https://langfuse.com/docs/observability/masking
"""

import os
import re

from config import MODEL, openai_client
from langfuse import Langfuse
from langfuse.api.annotation_queues.types.annotation_queue_object_type import (
    AnnotationQueueObjectType,
)
from langfuse.api.score_configs.types.create_score_config_request import (
    ConfigCategory,
    ScoreConfigDataType,
)
from openai.types.chat import ChatCompletionMessageParam

# Sample ticket with PII
TICKET = {
    "id": "t001",
    "body": (
        "Customer Sarah Mitchell (sarah.mitchell@example.com, NI: AB 12 34 56 C) "
        "reports her Made-to-Order tent refund has not reached her store credit balance."
    ),
}

CLASSIFY_SYSTEM = "Classify: account, billing, feature, bug."
SUMMARIZE_SYSTEM = "Summarize in 1 sentence."
COMPLIANCE_REVIEW_QUEUE_NAME = "ticket-pii-compliance-review"
COMPLIANCE_REVIEW_QUEUE_DESCRIPTION = (
    "Lesson 08 traces where decomposed PII scores require compliance review."
)

PII_PATTERNS = {
    "email": re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"),
    "national_id": re.compile(
        r"\b[A-CEGHJ-PR-TW-Z]{2}\s?\d{2}\s?\d{2}\s?\d{2}\s?[A-D]\b",
        flags=re.IGNORECASE,
    ),
    "payment_card": re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"),
}

PII_SCORE_CONFIGS = [
    {
        "name": "pii_verdict",
        "description": "Whether PII handling passed or requires privacy review.",
        "categories": [
            {"label": "pass", "value": 1.0},
            {"label": "fail", "value": 0.0},
        ],
    },
    {
        "name": "pii_category",
        "description": "Primary PII category detected in the ticket payload.",
        "categories": [
            {"label": "none", "value": 1.0},
            {"label": "email", "value": 0.7},
            {"label": "national_id", "value": 0.3},
            {"label": "payment_card", "value": 0.0},
        ],
    },
    {
        "name": "pii_severity",
        "description": "Compliance review urgency for the PII finding.",
        "categories": [
            {"label": "low", "value": 1.0},
            {"label": "medium", "value": 0.66},
            {"label": "high", "value": 0.33},
            {"label": "critical", "value": 0.0},
        ],
    },
]


def mask_pii(text: str) -> str:
    """Mask common PII patterns with [REDACTED].

    Concept: This function is passed to Langfuse constructor
    to mask data before sending to telemetry backend.
    Docs: https://langfuse.com/docs/observability/masking
    """
    text = PII_PATTERNS["email"].sub("[EMAIL]", text)
    text = PII_PATTERNS["national_id"].sub("[NI_NUMBER]", text)
    text = PII_PATTERNS["payment_card"].sub("[CARD]", text)

    return text


def classify_pii_scores(text: str) -> dict:
    """Return decomposed privacy scores for routing and review."""
    categories = [
        name for name, pattern in PII_PATTERNS.items() if pattern.search(text)
    ]
    if not categories:
        return {
            "pii_verdict": "pass",
            "pii_category": "none",
            "pii_severity": "low",
            "pii_output_categories": [],
        }

    severity = "critical" if "payment_card" in categories else "high"
    return {
        "pii_verdict": "fail",
        "pii_category": categories[0],
        "pii_severity": severity,
        "pii_output_categories": categories,
    }


def _ensure_pii_score_configs(langfuse: Langfuse) -> list[str]:
    """Create or find the PII score configs used by the review queue."""
    existing_response = langfuse.api.score_configs.get(limit=100)
    existing = {
        config.name: config
        for config in existing_response.data or []
        if not config.is_archived
    }
    score_config_ids = []
    for definition in PII_SCORE_CONFIGS:
        current = existing.get(definition["name"])
        if current:
            score_config_ids.append(current.id)
            continue

        created = langfuse.api.score_configs.create(
            name=definition["name"],
            data_type=ScoreConfigDataType.CATEGORICAL,
            description=definition["description"],
            categories=[
                ConfigCategory(label=category["label"], value=category["value"])
                for category in definition["categories"]
            ],
        )
        score_config_ids.append(created.id)
    return score_config_ids


def _ensure_compliance_review_queue(langfuse: Langfuse) -> str:
    """Create or find the local compliance review annotation queue."""
    score_config_ids = _ensure_pii_score_configs(langfuse)
    queues = langfuse.api.annotation_queues.list_queues(page=1, limit=100)
    existing = next(
        (
            queue
            for queue in queues.data or []
            if queue.name == COMPLIANCE_REVIEW_QUEUE_NAME
        ),
        None,
    )
    if existing:
        return existing.id

    created = langfuse.api.annotation_queues.create_queue(
        name=COMPLIANCE_REVIEW_QUEUE_NAME,
        description=COMPLIANCE_REVIEW_QUEUE_DESCRIPTION,
        score_config_ids=score_config_ids,
    )
    return created.id


def _write_pii_scores(langfuse: Langfuse, trace_id: str, pii_scores: dict) -> None:
    """Attach decomposed privacy scores to the trace."""
    langfuse.create_score(
        trace_id=trace_id,
        name="pii_verdict",
        value=pii_scores["pii_verdict"],
        data_type="CATEGORICAL",
        comment="Did PII handling pass before telemetry review?",
    )
    langfuse.create_score(
        trace_id=trace_id,
        name="pii_category",
        value=pii_scores["pii_category"],
        data_type="CATEGORICAL",
        comment="Primary detected PII category.",
    )
    langfuse.create_score(
        trace_id=trace_id,
        name="pii_severity",
        value=pii_scores["pii_severity"],
        data_type="CATEGORICAL",
        comment="Compliance review urgency.",
    )


def _enqueue_for_compliance_review(
    langfuse: Langfuse, trace_id: str, pii_scores: dict
) -> dict:
    """Best-effort route high-risk PII traces to a human review queue."""
    if pii_scores["pii_verdict"] != "fail" or pii_scores["pii_severity"] not in {
        "high",
        "critical",
    }:
        return {"queued": False, "reason": "below_review_threshold"}

    try:
        queue_id = _ensure_compliance_review_queue(langfuse)
        existing_items = langfuse.api.annotation_queues.list_queue_items(
            queue_id, page=1, limit=100
        )
        for item in existing_items.data or []:
            if (
                item.object_id == trace_id
                and item.object_type == AnnotationQueueObjectType.TRACE
            ):
                return {
                    "queued": False,
                    "reason": "already_queued",
                    "queue_id": queue_id,
                }

        langfuse.api.annotation_queues.create_queue_item(
            queue_id,
            object_id=trace_id,
            object_type=AnnotationQueueObjectType.TRACE,
        )
        return {"queued": True, "queue_id": queue_id}
    except Exception as error:
        return {"queued": False, "reason": "queue_api_error", "detail": str(error)}


def run_agent(langfuse: Langfuse) -> dict:
    """Process ticket with PII masking."""
    agent = langfuse.start_observation(
        name="ticket-with-masking",
        as_type="agent",
        input=TICKET,
        metadata={"lesson": "08-pii-masking"},
    )

    try:
        trace_id = agent.trace_id
        messages: list[ChatCompletionMessageParam] = [
            {"role": "system", "content": CLASSIFY_SYSTEM},
            {"role": "user", "content": TICKET["body"]},
        ]
        response = openai_client.chat.completions.create(model=MODEL, messages=messages)
        category = (response.choices[0].message.content or "").strip().lower()

        messages = [
            {"role": "system", "content": SUMMARIZE_SYSTEM},
            {"role": "user", "content": TICKET["body"]},
        ]
        response = openai_client.chat.completions.create(model=MODEL, messages=messages)
        summary = (response.choices[0].message.content or "").strip()

        pii_scores = classify_pii_scores(TICKET["body"])
        _write_pii_scores(langfuse, trace_id, pii_scores)
        queue_result = _enqueue_for_compliance_review(langfuse, trace_id, pii_scores)
        agent.update(
            output={
                "category": category,
                "summary": summary,
                "pii_scores": pii_scores,
                "compliance_review_queue": queue_result,
            }
        )

        return {
            "trace_id": trace_id,
            "category": category,
            "summary": summary,
            "pii_scores": pii_scores,
            "compliance_review_queue": queue_result,
        }
    finally:
        agent.end()
