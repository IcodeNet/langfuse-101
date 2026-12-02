"""CI gate integration."""
import sys
from config import langfuse
from pipeline import run_ci_gate

def main() -> None:
    print("\n=== CI GATE CHECK ===\n")
    exit_code = run_ci_gate(langfuse)
    
    langfuse.flush()
    
    if exit_code == 0:
        print("\n[✓] All checks passed")
    else:
        print("\n[✗] Checks failed — blocking merge")
    
    sys.exit(exit_code)

if __name__ == "__main__":
    main()
