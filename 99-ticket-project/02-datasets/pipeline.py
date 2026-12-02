"""Experiment pipeline with dataset-driven evaluation.

Concepts taught:
  1. Agent orchestration — root as_type="agent" wraps the experiment
  2. Dataset-driven tasks — task function processes each dataset item
  3. Evaluators — separate functions that score each output
  4. Automatic linking — run_experiment links traces to dataset items
  
Docs: 
  - https://langfuse.com/docs/datasets/python-cookbook
  - https://langfuse.com/docs/evaluation/overview
"""

from openai.types.chat import ChatCompletionMessageParam
from langfuse import Langfuse, Evaluation

from config import openai_client, MODEL, usage_dict
from prompts import CLASSIFY_SYSTEM, SUMMARIZE_SYSTEM
from quality import quality_check


def _call_llm(system: str, user: str) -> tuple[str, dict]:
    """Helper: LLM call with usage tracking.
    
    Docs: https://langfuse.com/docs/model-usage-and-cost
    """
    messages: list[ChatCompletionMessageParam] = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    response = openai_client.chat.completions.create(model=MODEL, messages=messages)
    text = (response.choices[0].message.content or "").strip()
    return text, usage_dict(response)


def ticket_task(*, item, **kwargs) -> dict:
    """Task function: process one ticket from the dataset.
    
    Concept: Signature is (*, item, **kwargs) → dict output.
    The item comes from the dataset. The output dict is scored by evaluators.
    Docs: https://langfuse.com/docs/datasets/python-cookbook#running-experiments
    """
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
    """Evaluator: Check if category matches ground truth.
    
    Concept: Evaluator signature is (...) → Evaluation.
    Each Evaluation is a scored result attached to the trace.
    Docs: https://langfuse.com/docs/evaluation/evaluation-methods/scores-via-sdk
    """
    correct = output["category"].lower() == expected_output["category"].lower()
    return Evaluation(
        name="category_accuracy",
        value=float(correct),
        data_type="BOOLEAN",
        comment=f"expected={expected_output['category']}, got={output['category']}",
    )


def quality_evaluator(*, output, **kwargs) -> Evaluation:
    """Evaluator: Deterministic quality check result."""
    return Evaluation(
        name="summary_quality",
        value=float(output["quality_passed"]),
        data_type="BOOLEAN",
        comment=output["quality_reason"],
    )


def run_experiment_agent(langfuse: Langfuse, dataset, dataset_name: str, run_name: str):
    """Run the experiment as an agent.
    
    Concept: Wrap run_experiment inside an agent root for hierarchical UI.
    """
    agent = langfuse.start_observation(
        name="experiment-orchestration",
        as_type="agent",
        input={"dataset_name": dataset_name, "run_name": run_name},
        metadata={"dataset_size": len(dataset.items)},
    )
    
    try:
        # run_experiment returns a result object
        result = langfuse.run_experiment(
            name=dataset_name,
            run_name=run_name,
            data=dataset.items,
            task=ticket_task,
            evaluators=[accuracy_evaluator, quality_evaluator],
        )
        
        agent.update(output={"status": "complete", "run_name": run_name})
        return result
    finally:
        agent.end()
