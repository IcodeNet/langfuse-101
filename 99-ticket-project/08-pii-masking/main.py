"""PII masking demo."""

from config import langfuse
from pipeline import mask_pii, run_agent


def main() -> None:
    print("[info]      This demo runs without masking.")
    print("[info]      In production, pass mask_pii to Langfuse constructor.")
    print("[info]      See pipeline.py for mask_pii() function.")

    result = run_agent(langfuse)
    print(f"[trace_id]  {result['trace_id']}")
    print(f"[category]  {result['category']}")
    print(f"[pii]       {result['pii_scores']}")
    print(f"[queue]     {result['compliance_review_queue']}")

    # Example masking
    sample_text = "Contact john.doe@example.com, NI: AB 12 34 56 C"
    masked = mask_pii(sample_text)
    print(f"\n[before]    {sample_text}")
    print(f"[after]     {masked}")

    langfuse.flush()
    print("[done]      masking demo flushed.")


if __name__ == "__main__":
    main()
