"""CI gate — block merges on score regression.

Concepts taught:
  1. Fetch baseline scores from previous runs
  2. Compare current run against baseline
  3. Exit with error if regression detected
  4. Integration point for CI/CD pipelines
  
Docs: https://langfuse.com/docs/evaluation/overview
"""

import sys
from langfuse import Langfuse


def get_baseline_score(langfuse: Langfuse, metric_name: str) -> float:
    """Fetch average score for a metric from previous runs.
    
    Concept: Query Langfuse API to get historical performance.
    Docs: https://langfuse.com/docs/evaluation/overview
    """
    # Placeholder: in production, use langfuse.client.get_runs()
    # to fetch experiment results and compute baseline
    print(f"[info]      Fetching baseline for {metric_name}...")
    return 0.80  # Example baseline


def run_current_evaluation(langfuse: Langfuse) -> dict:
    """Run current evaluation (e.g., from lesson 02 or 03)."""
    agent = langfuse.start_observation(
        name="ci-gated-experiment",
        as_type="agent",
        input={"task": "ci-gate-check"},
        metadata={"lesson": "10-ci-gate"},
    )
    
    try:
        # Simulated results from current run
        current_scores = {
            "category_accuracy": 0.75,
            "summary_quality": 0.90,
        }
        
        agent.update(output=current_scores)
        return current_scores
    finally:
        agent.end()


def check_regression(baseline: dict, current: dict, threshold: float = 0.05) -> tuple[bool, str]:
    """Check if any metric regressed beyond threshold.
    
    Concept: Compare current metrics to baseline.
    Regression = (baseline - current) / baseline > threshold
    """
    regressions = []
    for metric, current_val in current.items():
        baseline_val = baseline.get(metric, current_val)
        if baseline_val > 0:
            regression_pct = (baseline_val - current_val) / baseline_val
            if regression_pct > threshold:
                regressions.append(f"{metric}: {baseline_val:.3f} → {current_val:.3f} ({regression_pct*100:.1f}% drop)")
    
    if regressions:
        return False, "\n".join(regressions)
    return True, "No regression detected"


def run_ci_gate(langfuse: Langfuse) -> int:
    """Run full CI gate check. Return exit code."""
    print("[info]      Running CI gate check...")
    
    # Get baseline
    baselines = {
        "category_accuracy": get_baseline_score(langfuse, "category_accuracy"),
        "summary_quality": get_baseline_score(langfuse, "summary_quality"),
    }
    print(f"[baseline]  {baselines}")
    
    # Run current evaluation
    current = run_current_evaluation(langfuse)
    print(f"[current]   {current}")
    
    # Check for regression
    passed, msg = check_regression(baselines, current, threshold=0.05)
    print(f"[gate]      {msg}")
    
    if not passed:
        print("[error]     Regression detected! Blocking merge.")
        return 1
    
    print("[success]   All checks passed. PR safe to merge.")
    return 0
