"""Entry point — run the agent pipeline and flush telemetry."""

from config import langfuse
from pipeline import run_pipeline


def main() -> None:
    result = run_pipeline()
    print(f"[result]    {result}")
    langfuse.flush()
    print("[done]      telemetry flushed.")


if __name__ == "__main__":
    main()
