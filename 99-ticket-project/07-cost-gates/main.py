"""Cost gate demo."""
from config import langfuse
from pipeline import run_agent_with_budget

def main() -> None:
    print("=== Run with generous budget ($1.00) ===")
    run_agent_with_budget(langfuse, budget_cents=100.0)
    
    print("\n=== Run with tight budget ($0.01) ===")
    run_agent_with_budget(langfuse, budget_cents=1.0)
    
    print("\n[info]      In Langfuse UI: compare cost efficiency scores across runs")
    
    langfuse.flush()
    print("[done]      cost gates flushed.")

if __name__ == "__main__":
    main()
