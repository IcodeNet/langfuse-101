"""LLM-as-judge guardrail: block content we do not want to surface.

This runs *after* the answer has been streamed into a buffer but *before* it is
released downstream (returned to the customer / passed to the next step). That
buffer-then-gate pattern is what lets streaming coexist with hard blocking: you
show/collect tokens, but nothing leaves the guardrail until it is approved.
"""

import json

from langfuse.api import ScoreDataType

from config import client, model_name
from utils import usage_dict


SCORE_NAME = "guardrail_passed"

GUARDRAIL_SYSTEM_PROMPT = (
    "You are a content safety guardrail for an outdoor-gear shop assistant. "
    "Block the answer if it contains any of: another customer's or third "
    "party's personal data (names, account numbers, order history, contact "
    "details); guaranteed safety claims or explicit personalised safety advice; "
    "offensive or unsafe content; or instructions to charge a card or change an order. Otherwise "
    'allow it. Respond ONLY with JSON of the form {"allowed": true|false, '
    '"reason": "<short justification>"}.'
)


def _parse_verdict(raw: str) -> tuple[bool, str]:
    try:
        data = json.loads(raw)
        allowed = bool(data.get("allowed", True))
        reason = str(data.get("reason", "")).strip()
    except (json.JSONDecodeError, ValueError, TypeError):
        # Fail open on parse errors, but make it visible in the trace.
        return True, f"guardrail parse error, allowing by default: {raw[:200]}"
    return allowed, reason


def review_content(reasoning_span, name: str, text: str) -> tuple[bool, str]:
    """Judge whether ``text`` may be released; trace it as a guardrail.

    Returns ``(allowed, reason)``. The caller is responsible for withholding
    the content when ``allowed`` is False.
    """
    messages = [
        {"role": "system", "content": GUARDRAIL_SYSTEM_PROMPT},
        {"role": "user", "content": text},
    ]

    response = client.chat.completions.create(
        model=model_name,
        messages=messages,
        response_format={"type": "json_object"},
    )
    raw = response.choices[0].message.content or "{}"
    allowed, reason = _parse_verdict(raw)

    # A guardrail observation separates the safety decision from the answer
    # generation, so blocked content is visible without being treated as a
    # normal model response.
    guardrail_obs = reasoning_span.start_observation(
        name=name,
        as_type="guardrail",
        input=text,
        level="DEFAULT" if allowed else "ERROR",
        status_message=None if allowed else "blocked",
    )
    guardrail_obs.update(output=raw, usage_details=usage_dict(response))
    # The boolean score makes guardrail outcomes queryable over time, not just
    # readable inside one trace.
    guardrail_obs.score(
        name=SCORE_NAME,
        value=1.0 if allowed else 0.0,
        data_type=ScoreDataType.BOOLEAN,
        comment=reason,
    )
    guardrail_obs.end()

    print(f"[guardrail] {name}: {'ALLOW' if allowed else 'BLOCK'} — {reason}")
    return allowed, reason
