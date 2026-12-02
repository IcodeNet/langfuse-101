"""Tool evaluation baseline for the Lesson 16 Northwind agent.

Run:
    uv run python tool_eval.py
    TOOL_EVAL_SCENARIO=fail uv run python tool_eval.py
"""

import os
import sys
from typing import Any

from dotenv import load_dotenv
from langfuse import Langfuse, propagate_attributes

load_dotenv()

SCENARIO = os.getenv("TOOL_EVAL_SCENARIO", "pass").strip().lower()
THRESHOLD_TOOL_SELECTION = float(os.getenv("THRESHOLD_TOOL_SELECTION", "1.0"))
THRESHOLD_TOOL_CALL = float(os.getenv("THRESHOLD_TOOL_CALL", "1.0"))
THRESHOLD_TOOL_OUTPUT = float(os.getenv("THRESHOLD_TOOL_OUTPUT", "1.0"))

TOOL_SCENARIOS = [
    {
        "name": "order-status",
        "question": "What is the status of my current orders?",
        "expected_tool": "get_customer_orders",
        "tool_output": {
            "total_order_value": "GBP 1,486.00",
            "fulfilment_note": "Items ship from three regional warehouses, so orders can arrive in separate parcels.",
        },
        "expected_answer_marker": "GBP 1,486.00",
    },
    {
        "name": "made-to-order-delivery",
        "question": "When will my made-to-order item ship?",
        "expected_tool": "get_next_delivery",
        "tool_output": {
            "next_delivery_date": "2026-09-18",
            "product": "Made-to-Order Expedition Tent",
        },
        "expected_answer_marker": "18 September 2026",
    },
    {
        "name": "returns-faq",
        "question": "What is the returns window for unused items at Northwind?",
        "expected_tool": "no_tool_needed",
        "tool_output": None,
        "expected_answer_marker": "30 days",
    },
]


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


langfuse = Langfuse(
    public_key=require_env("LANGFUSE_PUBLIC_KEY"),
    secret_key=require_env("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
)


def actual_tool_for(item: dict[str, Any]) -> str:
    if SCENARIO == "fail" and item["name"] == "order-status":
        return "no_tool_needed"
    return item["expected_tool"]


def final_answer_for(item: dict[str, Any], actual_tool: str) -> str:
    if SCENARIO == "fail" and item["name"] == "made-to-order-delivery":
        return "Your delivery details are available in the app."

    if actual_tool == "get_customer_orders":
        return (
            "You have three mocked orders worth GBP 1,486.00 in total: a Standard Delivery "
            "order, a pre-order, and a Made-to-Order item."
        )
    if actual_tool == "get_next_delivery":
        return "Your next mocked delivery is the Made-to-Order Expedition Tent on 18 September 2026."
    return "The Returns Promise covers unused items for 30 days from delivery, or 60 days for Trail Club members."


def verdict_score(verdict: str) -> float:
    return {"pass": 1.0, "warn": 0.5, "fail": 0.0}[verdict]


def evaluate_item(item: dict[str, Any]) -> dict[str, Any]:
    actual_tool = actual_tool_for(item)
    final_answer = final_answer_for(item, actual_tool)
    expected_tool = item["expected_tool"]

    tool_selection = 1.0 if actual_tool == expected_tool else 0.0
    if actual_tool != expected_tool:
        call_verdict = "fail"
        call_category = "wrong_tool"
        call_severity = "high"
        call_reason = f"Expected {expected_tool}, got {actual_tool}."
    elif actual_tool != "no_tool_needed" and not item["tool_output"]:
        call_verdict = "fail"
        call_category = "dependency_failure"
        call_severity = "high"
        call_reason = "Tool was selected but no output was available."
    else:
        call_verdict = "pass"
        call_category = "none"
        call_severity = "low"
        call_reason = "Tool route and input matched the expected Northwind workflow."

    output_utilization = 1.0 if item["expected_answer_marker"] in final_answer else 0.0
    return {
        "actual_tool": actual_tool,
        "final_answer": final_answer,
        "tool_selection": tool_selection,
        "tool_call_verdict": call_verdict,
        "tool_call_category": call_category,
        "tool_call_severity": call_severity,
        "tool_call_reason": call_reason,
        "tool_output_utilization": output_utilization,
    }


def create_trace_and_scores(item: dict[str, Any], result: dict[str, Any]) -> None:
    with propagate_attributes(tags=["16-user-feedback-loop", "tool-eval-baseline"]):
        agent = langfuse.start_observation(
            name="northwind-tool-eval-agent",
            as_type="agent",
            input={
                "question": item["question"],
                "expected_tool": item["expected_tool"],
            },
            metadata={"scenario": SCENARIO, "case": item["name"]},
        )

    if result["actual_tool"] != "no_tool_needed":
        tool = agent.start_observation(
            name=result["actual_tool"],
            as_type="tool",
            input={"client_id": "mock-client-1042"},
        )
        tool.update(output=item["tool_output"] or {})
        tool.end()

    agent.update(output={"reply": result["final_answer"]})
    agent.end()
    trace_id = agent.trace_id

    langfuse.create_score(
        trace_id=trace_id,
        name="tool_selection",
        value=result["tool_selection"],
        data_type="NUMERIC",
        comment=f"Expected {item['expected_tool']}, got {result['actual_tool']}.",
    )
    langfuse.create_score(
        trace_id=trace_id,
        name="tool_call_verdict",
        value=result["tool_call_verdict"],
        data_type="CATEGORICAL",
        comment=result["tool_call_reason"],
    )
    langfuse.create_score(
        trace_id=trace_id,
        name="tool_call_category",
        value=result["tool_call_category"],
        data_type="CATEGORICAL",
        comment="Which tool-call failure mode owns this trace.",
    )
    langfuse.create_score(
        trace_id=trace_id,
        name="tool_call_severity",
        value=result["tool_call_severity"],
        data_type="CATEGORICAL",
        comment="How urgently this tool trace should be reviewed.",
    )
    langfuse.create_score(
        trace_id=trace_id,
        name="tool_output_utilization",
        value=result["tool_output_utilization"],
        data_type="NUMERIC",
        comment="Final answer included the expected tool output marker.",
    )


def average(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def main() -> int:
    if SCENARIO not in {"pass", "fail"}:
        raise RuntimeError("TOOL_EVAL_SCENARIO must be 'pass' or 'fail'")

    rows = []
    for item in TOOL_SCENARIOS:
        result = evaluate_item(item)
        create_trace_and_scores(item, result)
        rows.append((item, result))

    langfuse.flush()

    avg_selection = average([result["tool_selection"] for _, result in rows])
    avg_call = average(
        [verdict_score(result["tool_call_verdict"]) for _, result in rows]
    )
    avg_output = average([result["tool_output_utilization"] for _, result in rows])

    print("TOOL EVALUATION BASELINE REPORT")
    print(f"Scenario: {SCENARIO}")
    for item, result in rows:
        print(
            f"- {item['name']}: expected={item['expected_tool']} actual={result['actual_tool']} "
            f"verdict={result['tool_call_verdict']} output_use={result['tool_output_utilization']:.1f}"
        )

    thresholds = {
        "tool_selection": (avg_selection, THRESHOLD_TOOL_SELECTION),
        "tool_call_verdict": (avg_call, THRESHOLD_TOOL_CALL),
        "tool_output_utilization": (avg_output, THRESHOLD_TOOL_OUTPUT),
    }
    failed = [
        name for name, (value, threshold) in thresholds.items() if value < threshold
    ]

    print()
    for name, (value, threshold) in thresholds.items():
        status = "PASS" if value >= threshold else "FAIL"
        print(f"{name}: {value:.2%} threshold={threshold:.2%} {status}")

    if failed:
        print(f"Tool evaluation gate FAILED on: {', '.join(failed)}")
        return 1

    print("Tool evaluation gate PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
