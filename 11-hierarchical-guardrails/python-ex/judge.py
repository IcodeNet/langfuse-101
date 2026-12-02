"""LLM-as-judge: score question/answer pairs and attach the score in Langfuse."""

import json

from langfuse.api import ScoreDataType

from config import client, model_name
from utils import usage_dict


SCORE_NAME = "answer_quality"

JUDGE_SYSTEM_PROMPT = (
    "You are a strict but fair evaluator of an AI assistant's answers. "
    "Given a question and the assistant's answer, judge how correct, relevant "
    "and helpful the answer is. If retrieved context is provided, treat it as "
    "the ground truth: judge whether the answer is faithful to and supported by "
    "that context, and do NOT penalize the answer for lacking external "
    "citations or independent verification. Respond ONLY with a JSON object of "
    'the form {"score": <float between 0 and 1>, "reason": "<short '
    'justification>"}.'
)


def _parse_verdict(raw: str) -> tuple[float, str]:
    try:
        data = json.loads(raw)
        score = float(data.get("score", 0.0))
        reason = str(data.get("reason", "")).strip()
    except (json.JSONDecodeError, ValueError, TypeError):
        return 0.0, f"Could not parse judge output: {raw[:200]}"
    # Clamp to the valid [0, 1] range.
    score = max(0.0, min(1.0, score))
    return score, reason


def judge_answer(
    reasoning_span,
    target_generation,
    judge_name: str,
    question: str,
    answer: str,
    context: str | None = None,
) -> tuple[float, str]:
    """Run a judge LLM call, trace it, and score the evaluated generation.

    The judge call is recorded as its own nested generation under the same
    reasoning span, and the resulting numeric score is attached to the
    generation being evaluated (`target_generation`). When `context` is given,
    the judge grades faithfulness to that source instead of guessing.
    """
    user_content = f"Question:\n{question}\n\nAnswer:\n{answer}"
    if context:
        user_content += (
            f"\n\nRetrieved context the answer should be grounded in:\n{context}"
        )
    messages = [
        {"role": "system", "content": JUDGE_SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]

    response = client.chat.completions.create(
        model=model_name,
        messages=messages,
        response_format={"type": "json_object"},
    )
    raw = response.choices[0].message.content or "{}"
    score, reason = _parse_verdict(raw)

    judge_gen = reasoning_span.start_observation(
        name=judge_name,
        as_type="generation",
        model=model_name,
        input=messages,
    )
    judge_gen.update(output=raw, usage_details=usage_dict(response))
    judge_gen.end()

    target_generation.score(
        name=SCORE_NAME,
        value=score,
        data_type=ScoreDataType.NUMERIC,
        comment=reason,
        metadata={"question": question, "answer": answer},
    )

    print(f"[judge] {judge_name}: {score} — {reason}")
    return score, reason
