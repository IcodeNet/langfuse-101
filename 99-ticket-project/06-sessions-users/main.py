"""Sessions, users, tags demo."""
from config import langfuse
from pipeline import run_agent

def main() -> None:
    print("=== Session 1: User alice ===")
    run_agent(langfuse, session_id="session-001", user_id="alice", tags=["support", "premium"])
    
    print("=== Session 2: User bob ===")
    run_agent(langfuse, session_id="session-002", user_id="bob", tags=["support", "free"])
    
    print("\n[info]      In Langfuse UI:")
    print("[info]      - Sessions view: group by session-001, session-002")
    print("[info]      - Users view: see alice and bob's trace activity")
    print("[info]      - Filter by tags: 'premium' or 'free'")
    
    langfuse.flush()
    print("[done]      context flushed.")

if __name__ == "__main__":
    main()
