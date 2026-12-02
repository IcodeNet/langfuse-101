"""Entry point — process ticket, then attach human feedback.

Concept: Demonstrate post-hoc scoring with idempotency.
After the trace is complete, a human (or automated) review
scores it using score_id to prevent duplicates.
"""

from config import langfuse
from pipeline import run_agent, score_with_idempotency


def main() -> None:
    # Generate the trace
    result = run_agent(langfuse)
    
    print(f"[trace_id]  {result['trace_id']}")
    print(f"[category]  {result['category']}")
    print(f"[summary]   {result['summary']}")
    print(f"[quality]   {result['quality_passed']} ({result['quality_reason']})")
    
    # Simulate human feedback (in a real system, this happens later)
    # Concept: score_id allows safe re-scoring if human changes their mind
    score_with_idempotency(langfuse, result["trace_id"], "Clear and actionable", 0.9)
    
    # Calling again with same score_id updates the score
    score_with_idempotency(langfuse, result["trace_id"], "Updated: Very clear", 0.95)
    
    langfuse.flush()
    print("[done]      feedback scored & flushed.")


if __name__ == "__main__":
    main()
