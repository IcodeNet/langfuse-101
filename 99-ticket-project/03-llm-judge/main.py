"""Run LLM-judge experiment with agent orchestration."""

from datetime import datetime
from config import langfuse
from dataset import get_or_seed_dataset
from pipeline import run_experiment_agent

DATASET_NAME = "support-tickets-v1"


def main() -> None:
    dataset = get_or_seed_dataset(langfuse)
    run_name = f"run-judge-{datetime.now().isoformat()}"
    
    print(f"[dataset]   {len(dataset.items)} items")
    print(f"[run_name]  {run_name}")
    print(f"[evaluators] category_accuracy, summary_quality, summary_clarity")
    
    result = run_experiment_agent(langfuse, dataset, DATASET_NAME, run_name)
    
    print(f"[status]    LLM-judge experiment complete")
    print(f"[info]      Check Langfuse UI at http://localhost:3000")
    
    langfuse.flush()
    print("[done]      experiment flushed.")


if __name__ == "__main__":
    main()
