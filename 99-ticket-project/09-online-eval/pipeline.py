"""Online evaluation — score traces after they're live.

Concepts taught:
  1. Fetch live traces from Langfuse API
  2. Score them post-hoc using same evaluator patterns
  3. Async evaluation loop — decouple generation from scoring

Docs: https://langfuse.com/docs/evaluation/evaluation-methods/scores-via-sdk
"""

from langfuse import Langfuse

from config import langfuse


def get_recent_traces(limit: int = 5):
    """Fetch recent traces from Langfuse API.

    Concept: The Langfuse API client allows querying existing traces.
    Docs: https://langfuse.com/docs/evaluation/evaluation-methods/scores-via-sdk
    """
    # Note: In production, use langfuse.client.get_traces() or similar
    # Here we demonstrate the pattern — actual API varies by SDK version
    print(f"[info]      Fetching {limit} recent traces from Langfuse...")
    # Placeholder: real implementation would call langfuse API
    return []


def score_trace_post_hoc(
    langfuse: Langfuse, trace_id: str, evaluator_name: str, score: float
):
    """Attach score to an existing trace.

    Concept: Score traces after they've completed and been stored.
    """
    langfuse.create_score(
        trace_id=trace_id,
        name=evaluator_name,
        value=score,
        data_type="NUMERIC",
        comment="Post-hoc online evaluation",
    )


def run_online_evaluation(langfuse: Langfuse):
    """Orchestrate online evaluation as an agent."""
    agent = langfuse.start_observation(
        name="online-evaluation",
        as_type="agent",
        input={"task": "score-recent-traces"},
        metadata={"lesson": "09-online-eval"},
    )

    try:
        # Fetch recent traces
        traces = get_recent_traces(limit=5)

        # For each trace, run evaluators
        for i, trace_id in enumerate(traces):
            # Simulated evaluation (in production, call real evaluators)
            score = 0.5 + (i * 0.1)
            score_trace_post_hoc(langfuse, trace_id, "online_relevance", score)

        agent.update(output={"traces_scored": len(traces)})
    finally:
        agent.end()
