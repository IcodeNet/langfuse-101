"""Course dashboard widget definitions for Langfuse.

These payloads target the public unstable Langfuse dashboard-widget API. They are
kept as plain dictionaries so learners can compare each widget directly with the
JSON sent to Langfuse.
"""

from __future__ import annotations

from typing import Any

WidgetDefinition = dict[str, Any]


def score_name_filter(name: str) -> dict[str, Any]:
    return {"column": "name", "operator": "=", "type": "string", "value": name}


def score_value_filter(value: float | int | str) -> dict[str, Any]:
    value_type = "number" if isinstance(value, int | float) else "string"
    return {"column": "value", "operator": "=", "type": value_type, "value": value}


def categorical_value_filter(value: str) -> dict[str, Any]:
    return {"column": "stringValue", "operator": "=", "type": "string", "value": value}


def number_chart() -> dict[str, Any]:
    return {"chartType": "NUMBER", "chartConfig": {"type": "NUMBER"}, "minVersion": 2}


def horizontal_bar(row_limit: int = 20) -> dict[str, Any]:
    return {
        "chartType": "HORIZONTAL_BAR",
        "chartConfig": {
            "type": "HORIZONTAL_BAR",
            "row_limit": row_limit,
            "show_value_labels": True,
        },
        "minVersion": 2,
    }


def pie_chart(row_limit: int = 10) -> dict[str, Any]:
    return {
        "chartType": "PIE",
        "chartConfig": {"type": "PIE", "row_limit": row_limit, "show_value_labels": True},
        "minVersion": 2,
    }


def pivot_table(row_limit: int = 50) -> dict[str, Any]:
    return {
        "chartType": "PIVOT_TABLE",
        "chartConfig": {"type": "PIVOT_TABLE", "row_limit": row_limit},
        "minVersion": 2,
    }


USER_FEEDBACK_FILTER = score_name_filter("user_feedback")
BUSINESS_OUTCOME_FILTER = score_name_filter("business-outcome")
FAITHFULNESS_FILTER = score_name_filter("faithfulness")
COMPLIANCE_VERDICT_FILTER = score_name_filter("compliance_verdict")
COMPLIANCE_CATEGORY_FILTER = score_name_filter("compliance_category")
COMPLIANCE_SEVERITY_FILTER = score_name_filter("compliance_severity")
TOOL_SELECTION_FILTER = score_name_filter("tool_selection")
TOOL_CALL_VERDICT_FILTER = score_name_filter("tool_call_verdict")
TOOL_OUTPUT_UTILIZATION_FILTER = score_name_filter("tool_output_utilization")


LANGFUSE_DASHBOARD_WIDGETS: list[WidgetDefinition] = [
    {
        "name": "Course Dashboards - Helpful rate",
        "description": "Average Lesson 16 user_feedback score. 1 means useful, 0 means not useful.",
        "view": "scores-numeric",
        "dimensions": [],
        "metrics": [{"measure": "value", "agg": "avg"}],
        "filters": [USER_FEEDBACK_FILTER],
        **number_chart(),
    },
    {
        "name": "Course Dashboards - Feedback volume",
        "description": "Count of Lesson 16 user_feedback scores submitted by learners or reviewers.",
        "view": "scores-numeric",
        "dimensions": [],
        "metrics": [{"measure": "value", "agg": "count"}],
        "filters": [USER_FEEDBACK_FILTER],
        **number_chart(),
    },
    {
        "name": "Course Dashboards - Negative feedback count",
        "description": "Count of user_feedback scores where value is 0.",
        "view": "scores-numeric",
        "dimensions": [],
        "metrics": [{"measure": "value", "agg": "count"}],
        "filters": [USER_FEEDBACK_FILTER, score_value_filter(0)],
        **number_chart(),
    },
    {
        "name": "Course Dashboards - Positive feedback count",
        "description": "Count of user_feedback scores where value is 1.",
        "view": "scores-numeric",
        "dimensions": [],
        "metrics": [{"measure": "value", "agg": "count"}],
        "filters": [USER_FEEDBACK_FILTER, score_value_filter(1)],
        **number_chart(),
    },
    {
        "name": "Course Dashboards - Negative feedback by session",
        "description": "Negative user_feedback scores grouped by sessionId for conversation triage.",
        "view": "scores-numeric",
        "dimensions": [{"field": "sessionId"}],
        "metrics": [{"measure": "value", "agg": "count"}],
        "filters": [USER_FEEDBACK_FILTER, score_value_filter(0)],
        **horizontal_bar(),
    },
    {
        "name": "Course Dashboards - Business outcome rate",
        "description": "Average business-outcome score from the Lesson 16 downstream action rung.",
        "view": "scores-numeric",
        "dimensions": [],
        "metrics": [{"measure": "value", "agg": "avg"}],
        "filters": [BUSINESS_OUTCOME_FILTER],
        **number_chart(),
    },
    {
        "name": "Course Dashboards - Business outcome volume",
        "description": "Count of business-outcome scores attached to traces.",
        "view": "scores-numeric",
        "dimensions": [],
        "metrics": [{"measure": "value", "agg": "count"}],
        "filters": [BUSINESS_OUTCOME_FILTER],
        **number_chart(),
    },
    {
        "name": "Course Dashboards - Faithfulness average",
        "description": "Average faithfulness score from Lesson 16 judge evaluation.",
        "view": "scores-numeric",
        "dimensions": [],
        "metrics": [{"measure": "value", "agg": "avg"}],
        "filters": [FAITHFULNESS_FILTER],
        **number_chart(),
    },
    {
        "name": "Course Dashboards - Compliance verdicts",
        "description": "Categorical compliance_verdict counts: pass, warn, and fail.",
        "view": "scores-categorical",
        "dimensions": [{"field": "stringValue"}],
        "metrics": [{"measure": "count", "agg": "count"}],
        "filters": [COMPLIANCE_VERDICT_FILTER],
        **pie_chart(),
    },
    {
        "name": "Course Dashboards - Compliance failures",
        "description": "Count of compliance_verdict scores with categorical value fail.",
        "view": "scores-categorical",
        "dimensions": [],
        "metrics": [{"measure": "count", "agg": "count"}],
        "filters": [COMPLIANCE_VERDICT_FILTER, categorical_value_filter("fail")],
        **number_chart(),
    },
    {
        "name": "Course Dashboards - Compliance severity",
        "description": "Categorical compliance_severity counts for review urgency.",
        "view": "scores-categorical",
        "dimensions": [{"field": "stringValue"}],
        "metrics": [{"measure": "count", "agg": "count"}],
        "filters": [COMPLIANCE_SEVERITY_FILTER],
        **pie_chart(),
    },
    {
        "name": "Course Dashboards - Compliance category",
        "description": "Categorical compliance_category counts for ownership and routing.",
        "view": "scores-categorical",
        "dimensions": [{"field": "stringValue"}],
        "metrics": [{"measure": "count", "agg": "count"}],
        "filters": [COMPLIANCE_CATEGORY_FILTER],
        **horizontal_bar(),
    },
    {
        "name": "Course Dashboards - Tool selection average",
        "description": "Average Lesson 16 tool_selection score from the tool evaluation script.",
        "view": "scores-numeric",
        "dimensions": [],
        "metrics": [{"measure": "value", "agg": "avg"}],
        "filters": [TOOL_SELECTION_FILTER],
        **number_chart(),
    },
    {
        "name": "Course Dashboards - Tool call verdicts",
        "description": "Categorical tool_call_verdict counts for tool-use review.",
        "view": "scores-categorical",
        "dimensions": [{"field": "stringValue"}],
        "metrics": [{"measure": "count", "agg": "count"}],
        "filters": [TOOL_CALL_VERDICT_FILTER],
        **pie_chart(),
    },
    {
        "name": "Course Dashboards - Tool output utilization average",
        "description": "Average tool_output_utilization score from the tool evaluation script.",
        "view": "scores-numeric",
        "dimensions": [],
        "metrics": [{"measure": "value", "agg": "avg"}],
        "filters": [TOOL_OUTPUT_UTILIZATION_FILTER],
        **number_chart(),
    },
    {
        "name": "Course Dashboards - Traces per session",
        "description": "Observation count grouped by sessionId as a proxy for conversation activity.",
        "view": "observations",
        "dimensions": [{"field": "sessionId"}],
        "metrics": [{"measure": "count", "agg": "count"}],
        "filters": [],
        **horizontal_bar(),
    },
    {
        "name": "Course Dashboards - Observation latency p50 p95",
        "description": "P50 and p95 observation latency grouped by stable observation name.",
        "view": "observations",
        "dimensions": [{"field": "name"}],
        "metrics": [{"measure": "latency", "agg": "p50"}, {"measure": "latency", "agg": "p95"}],
        "filters": [],
        **horizontal_bar(),
    },
    {
        "name": "Course Dashboards - Token usage by observation",
        "description": "Total input and output tokens grouped by observation name.",
        "view": "observations",
        "dimensions": [{"field": "name"}],
        "metrics": [
            {"measure": "inputTokens", "agg": "sum"},
            {"measure": "outputTokens", "agg": "sum"},
        ],
        "filters": [],
        **horizontal_bar(),
    },
    {
        "name": "Course Dashboards - Cost by model",
        "description": "Total observation cost grouped by provided model name when cost metadata is available.",
        "view": "observations",
        "dimensions": [{"field": "providedModelName"}],
        "metrics": [{"measure": "totalCost", "agg": "sum"}],
        "filters": [],
        **horizontal_bar(),
    },
    {
        "name": "Course Dashboards - Helpful rate by trace version",
        "description": "Average user_feedback grouped by Langfuse traceVersion for prompt or agent comparisons.",
        "view": "scores-numeric",
        "dimensions": [{"field": "traceVersion"}],
        "metrics": [{"measure": "value", "agg": "avg"}],
        "filters": [USER_FEEDBACK_FILTER],
        **horizontal_bar(),
    },
    {
        "name": "Course Dashboards - Latency p95 by trace version",
        "description": "P95 observation latency grouped by Langfuse traceVersion.",
        "view": "observations",
        "dimensions": [{"field": "traceVersion"}],
        "metrics": [{"measure": "latency", "agg": "p95"}],
        "filters": [],
        **horizontal_bar(),
    },
    {
        "name": "Course Dashboards - Risk review table",
        "description": "Trace and session rows for compliance failures that need human review.",
        "view": "scores-categorical",
        "dimensions": [{"field": "traceId"}, {"field": "sessionId"}, {"field": "stringValue"}],
        "metrics": [{"measure": "count", "agg": "count"}],
        "filters": [COMPLIANCE_VERDICT_FILTER, categorical_value_filter("fail")],
        **pivot_table(),
    },
]