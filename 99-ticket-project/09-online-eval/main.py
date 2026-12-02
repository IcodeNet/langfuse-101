"""Online evaluation demo."""
from config import langfuse
from pipeline import run_online_evaluation

def main() -> None:
    print("[info]      Online evaluation: score live traces asynchronously")
    print("[info]      1. Generate traces (from lesson 01–05)")
    print("[info]      2. Later: fetch and score them")
    print("[info]      3. Scores appear in Langfuse UI")
    
    run_online_evaluation(langfuse)
    
    print("[info]      In production, this runs on a schedule (e.g., every hour)")
    print("[info]      Decouples fast generation from slow LLM-judge evaluation")
    
    langfuse.flush()
    print("[done]      online evaluation flushed.")

if __name__ == "__main__":
    main()
