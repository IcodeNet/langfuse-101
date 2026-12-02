"""Run both prompt variants and compare.

Concept: In a real A/B test, you'd run experiment()
with multiple task variants. Here, we show the basic idea.
"""

from config import langfuse
from pipeline import run_agent_with_variant


def main() -> None:
    print("\n=== Variant A (Original) ===")
    result_a = run_agent_with_variant(langfuse, "A")
    print(f"[category]  {result_a['category']}")
    print(f"[summary]   {result_a['summary']}")
    
    print("\n=== Variant B (Detailed) ===")
    result_b = run_agent_with_variant(langfuse, "B")
    print(f"[category]  {result_b['category']}")
    print(f"[summary]   {result_b['summary']}")
    
    print("\n[info]      In Langfuse UI, both traces appear under the same experiment")
    print("[info]      Look at 'prompt_variant' metadata to compare side-by-side")
    
    langfuse.flush()
    print("[done]      A/B test complete & flushed.")


if __name__ == "__main__":
    main()
