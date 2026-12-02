"""LLM-as-judge: score the summary's clarity after the deterministic gate.

Concept: LLM-as-judge (second evaluation layer).
A deterministic rule (lesson 01) is fast and cheap but can only check
structural properties (word count, keyword presence).  An LLM judge can
assess semantic quality — clarity, helpfulness, faithfulness — at the cost
of an extra LLM call per evaluation.

Two-layer pattern:
  1. Deterministic gate first (cheap, fast, CI-safe).
  2. LLM judge only if the gate passes (expensive, but signal-rich).

The judge's score is a NUMERIC value 0.0–1.0, stored as a separate
named score so it can be tracked, trended, and compared independently.
Docs: https://langfuse.com/docs/evaluation/evaluation-methods/scores-via-sdk
"""

from openai.types.chat import ChatCompletionMessageParam
from config import openai_client, MODEL

# ── Judge prompt ──────────────────────────────────────────────────────────────
# The judge is given: the original ticket body + the generated summary.
# It grades faithfulness (does the summary accurately reflect the ticket?)
# and clarity (is it easy to understand?).
_JUDGE_SYSTEM = (
    "You are an expert evaluator of support ticket summaries. "
    "Score the summary on a scale from 0.0 to 1.0 where:\n"
    "  1.0 = perfectly faithful to the ticket and crystal-clear\n"
    "  0.7 = mostly accurate with minor omissions or awkward phrasing\n"
    "  0.4 = partially accurate or unclear\n"
    "  0.0 = inaccurate or incomprehensible\n"
    "Reply with ONLY a float between 0.0 and 1.0. Nothing else."
)


def judge_summary(ticket_body: str, summary: str, trace) -> float:
    """Call the LLM judge and attach a NUMERIC score to the trace.

    Concept: LLM-as-judge scored as a generation.
    The judge call is itself traced as a generation so you can:
    - See how long the judge takes (latency) vs the main pipeline.
    - Track judge token usage separately from the task generations.
    - Drill into the exact judge prompt that produced each verdict.
    Docs: https://langfuse.com/docs/evaluation/evaluation-methods/llm-as-judge
    """
    messages: list[ChatCompletionMessageParam] = [
        {"role": "system", "content": _JUDGE_SYSTEM},
        {
            "role": "user",
            "content": (
                f"TICKET:\n{ticket_body}\n\nSUMMARY:\n{summary}\n\nScore (0.0–1.0):"
            ),
        },
    ]

    # ── Judge span ────────────────────────────────────────────────────────────
    # Concept: Judge is a sibling span at the root level, not inside classify
    # or summarize.  This keeps the hierarchy clean:
    #   root → classify-ticket
    #   root → summarize-ticket
    #   root → llm-judge          ← here
    judge_span = trace.start_observation(
        name="llm-judge",
        as_type="span",
        input={"ticket_body": ticket_body, "summary": summary},
    )

    # ── Judge generation ──────────────────────────────────────────────────────
    gen = judge_span.start_observation(
        name="judge-verdict",  # stable identity
        as_type="generation",
        model=MODEL,
        input=messages,
    )

    response = openai_client.chat.completions.create(
        model=MODEL,
        messages=messages,
        max_tokens=5,  # we only need a float; limit tokens aggressively
        temperature=0.0,  # deterministic verdict
    )
    raw = (response.choices[0].message.content or "0.0").strip()

    try:
        score = max(0.0, min(1.0, float(raw)))
    except ValueError:
        score = 0.0  # unparseable verdict → conservative fail

    gen.update(
        output=raw,
        usage_details={
            "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
            "completion_tokens": response.usage.completion_tokens
            if response.usage
            else 0,
            "total_tokens": response.usage.total_tokens if response.usage else 0,
        },
        metadata={"parsed_score": score},
    )
    gen.end()
    judge_span.update(output={"score": score})
    judge_span.end()

    # ── Attach judge score to the root trace ──────────────────────────────────
    # Concept: NUMERIC score — value is a float (not boolean).
    # Numeric scores can be averaged across a dataset run to produce an
    # aggregate quality metric visible in the Datasets > Runs comparison UI.
    # Docs: https://langfuse.com/docs/evaluation/evaluation-methods/scores-via-sdk
    trace.score(
        name="summary_clarity",  # separate score name from the deterministic one
        value=score,
        data_type="NUMERIC",  # explicitly NUMERIC so Langfuse can average it
        comment=f"LLM judge raw output: {raw!r}",
    )

    return score
