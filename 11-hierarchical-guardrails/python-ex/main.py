"""Entry point for the python-ex hierarchical-spans demo.

The implementation is split across focused modules:
- config.py    — env + Langfuse/OpenAI clients
- northwind.py — fictional northwind.example data + web-search tool
- prompts.py   — managed Langfuse prompts (safe + guardrail-demo versions)
- judge.py     — LLM-as-judge scoring
- guardrail.py — LLM-as-judge guardrail that can block content
- agent.py     — the two-step reasoning flow and span hierarchy
"""

from agent import run_agent
from config import langfuse


def ask_block_scenario() -> bool:
    """Ask whether to run the guardrail BLOCK demo. Default (blank/no) is safe."""
    try:
        choice = input(
            "Show the guardrail BLOCK scenario (tries to leak another "
            "customer's data)? [y/N]: "
        )
    except EOFError:
        return False
    return choice.strip().lower() in {"y", "yes"}


def main() -> None:
    block_scenario = ask_block_scenario()
    run_agent(block_scenario=block_scenario)
    # flush is important in short scripts; without it, buffered trace events may
    # not be sent before Python exits.
    langfuse.flush()


if __name__ == "__main__":
    main()
