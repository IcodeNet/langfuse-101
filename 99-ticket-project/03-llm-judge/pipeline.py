"""LLM-as-judge evaluation with conditional scoring.

Concepts taught:
  1. Two-layer evaluation — deterministic gate + semantic judge
  2. Conditional evaluation — judge runs only if quality gate passes
  3. NUMERIC scores — 0.0–1.0 semantic clarity score from LLM
  4. Agent orchestration — root agent wraps the experiment
  
Docs: 
  - https://langfuse.com/docs/evaluation/overview
  - https://langfuse.com/docs/model-usage-and-cost
"""

from openai.types.chat import ChatCompletionMessageParam
from langfuse import Langfuse, Evaluation

from config import openai_client, MODEL, usage_dict
from prompts import CLASSIFY_SYSTEM, SUMMARIZE_SYSTEM
from quality import quality_check


def _call_llm(system: str, user: str) -> tuple[str, dict]:
    """Helper: LLM call with usage tracking."""
    messages: list[ChatCompletionMessageParam] = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    response = openai_client.chat.completions.create(model=MODEL, messages=messages)
    text = (response.choices[0].message.content or "").strip()
    return text, usage_dict(response)


def ticket_task(*, item, **kwargs) -> dict:
    """Process one ticket."""
    category, _ = _call_llm(CLASSIFY_SYSTEM, item.input["body"])
    summary, _ = _call_llm(SUMMARIZE_SYSTEM, item.input["body"])
    
    quality_passed, quality_reason = quality_check(summary)
    
    return {
        "category": category,
        "summary": summary,
        "quality_passed": quality_passed,
        "quality_reason": quality_reason,
    }


def accuracy_evaluator(*, output, expected_output, **kwargs) -> Evaluation:
    """Check category accuracy."""
    correct = output["category"].lower() == expected_output["category"].lower()
    return Evaluation(
        name="category_accuracy",
        value=float(correct),
        data_type="BOOLEAN",
        comment=f"expected={expected_output['category']}, got={output['category']}",
    )


def quality_evaluator(*, output, **kwargs) -> Evaluation:
    """Deterministic quality gate."""
    return Evaluation(
        name="summary_quality",
        value=float(output["quality_passed"]),
        data_type="BOOLEAN",
        comment=output["quality_reason"],
    )


def judge_evaluator(*, output, **kwargs) -> Evaluation:
    """LLM judge: semantic clarity of the summary.
    
    Concept: Conditional evaluation.
    If deterministic quality gate failed (quality_passed=False),
    skip the judge to avoid wasted LLM calls.
    Docs: https://langfuse.com/docs/evaluation/evaluation-methods/scores-via-sdk
    """
    if not output["quality_passed"]:
        # Skip judge if quality gate failed
        return None
    
    # LLM-as-judge prompt: evaluate semantic clarity
    judge_prompt = f"""Rate the semantic clarity of this support summary on a scale 0.0–1.0.
Consider: Is it concise? Does it capture the issue? Is it actionable?

Summary: {output['summary']}

Respond with ONLY a number between 0.0 and 1.0."""
    
    messages: list[ChatCompletionMessageParam] = [
        {"role": "system", "content": "You are a quality evaluator. Be consistent and fair."},
        {"role": "user", "content": judge_prompt},
    ]
    
    response = openai_client.chat.completions.create(
        model=MODEL, messages=messages, temperature=0
    )
    score_str = (response.choices[0].message.content or "0.5").strip()
    
    try:
        score = float(score_str)
        score = max(0.0, min(1.0, score))  # Clamp to [0, 1]
    except ValueError:
        score = 0.5
    
    return Evaluation(
        name="summary_clarity",
        value=score,
        data_type="NUMERIC",
        comment=f"LLM judge score (temperature=0)",
    )


def run_experiment_agent(langfuse: Langfuse, dataset, dataset_name: str, run_name: str):
    """Run the experiment as an agent."""
    agent = langfuse.start_observation(
        name="llm-judge-experiment",
        as_type="agent",
        input={"dataset_name": dataset_name, "run_name": run_name},
        metadata={"dataset_size": len(dataset.items), "evaluator_count": 3},
    )
    
    try:
        result = langfuse.run_experiment(
            name=dataset_name,
            run_name=run_name,
            data=dataset.items,
            task=ticket_task,
            evaluators=[accuracy_evaluator, quality_evaluator, judge_evaluator],
        )
        
        agent.update(output={"status": "complete", "run_name": run_name})
        return result
    finally:
        agent.end()
