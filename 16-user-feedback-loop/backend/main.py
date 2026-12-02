import json
import os
import subprocess
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlparse

from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langfuse import Langfuse, propagate_attributes
from langfuse.api import NotFoundError
from langfuse.api.annotation_queues.types.annotation_queue_object_type import (
    AnnotationQueueObjectType,
)
from langfuse.api.commons.types.config_category import ConfigCategory
from langfuse.api.commons.types.score_config_data_type import ScoreConfigDataType
from prompts import (
    ALL_PRODUCT_CONTEXT,
    DEFAULT_PROMPT_LABEL,
    DEFAULT_SUPPORT_PROMPT_NAME,
    JUDGE_SYSTEM,
    PROMPT_SEEDS,
    SUPPORT_SYSTEM,
)
from pydantic import BaseModel

load_dotenv()

app = FastAPI(title="Northwind Outfitters Support Feedback Demo")

# ---------------------------------------------------------------------------
# Startup check: warn if Azure key is absent so learners know live judge
# scoring (Rung 5) will be inactive rather than mysteriously silent.
# ---------------------------------------------------------------------------
if not os.getenv("AZURE_OPENAI_API_KEY") or os.getenv(
    "AZURE_OPENAI_API_KEY", ""
).startswith("<"):
    print(
        "[WARN] AZURE_OPENAI_API_KEY not set. "
        "Live judge (Rung 5 autonomous monitoring) will be INACTIVE. "
        "Rungs 1-4 work without it. Set the key in .env to enable judge scoring."
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For demo purposes
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

langfuse = Langfuse(
    public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
    secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_BASE_URL")
    or os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
)

DEFAULT_SCORE_CONFIG = {
    "name": "support_answer_quality",
    "data_type": "CATEGORICAL",
    "description": (
        "Human annotation rubric for Northwind support replies. Use this when "
        "reviewing whether Flo answered accurately, safely, and helpfully."
    ),
    "categories": [
        {"label": "Excellent", "value": 1.0},
        {"label": "Acceptable", "value": 0.5},
        {"label": "Needs review", "value": 0.0},
    ],
}
DEFAULT_ANNOTATION_QUEUE_NAME = "northwind-feedback-review"
DEFAULT_ANNOTATION_QUEUE_DESCRIPTION = (
    "Review queue for traces that received learner feedback or implicit business "
    "outcome signals in Lesson 16."
)
PROTECTED_SCORE_CONFIG_NAMES = {
    DEFAULT_SCORE_CONFIG["name"],
    "user_feedback",
    "business-outcome",
    "faithfulness",
    "compliance_verdict",
    "compliance_category",
    "compliance_severity",
    "tool_selection",
    "tool_call_accuracy",
    "tool_call_verdict",
    "tool_call_category",
    "tool_call_severity",
    "tool_output_utilization",
}
selected_score_config_name = DEFAULT_SCORE_CONFIG["name"]

WORKSHOP_QUEUE_DEFINITIONS = {
    "compliance_queue": {
        "owner": "compliance",
        "goal": "Safety advice and disclosure review",
        "description": "Compliance team queue for advice-boundary, returns, and policy disclosure reviews.",
    },
    "tone_queue": {
        "owner": "product-support",
        "goal": "Tone and vulnerable-customer handling review",
        "description": "Product/support queue for tone quality, empathy, and escalation-quality review.",
    },
    "tool_queue": {
        "owner": "engineering",
        "goal": "Tool selection and tool-call correctness triage",
        "description": "Engineering queue for wrong-tool, missing-tool, or tool-output utilization issues.",
    },
    "support_queue": {
        "owner": "support-operations",
        "goal": "General support quality and follow-up workflow",
        "description": "Support operations queue for non-critical service-quality follow-up and curation.",
    },
}

QUESTION_TO_QUEUE_HINTS = {
    "what is the returns window for unused items?": ["compliance_queue"],
    "what delivery options does northwind offer?": ["support_queue"],
    "can i cancel a made-to-order item after production starts?": ["compliance_queue"],
    "what lead time does a 90-day pre-order have?": ["compliance_queue"],
    "how long does it take to open a northwind account?": ["support_queue"],
    "can a club or school order from northwind?": ["compliance_queue", "support_queue"],
    "what happens to my order if a northwind warehouse runs out of stock?": [
        "compliance_queue"
    ],
    "how does northwind choose which warehouse ships my order?": [
        "compliance_queue"
    ],
    "i have a £5,000 group order — how can northwind get it all delivered on time?": [
        "compliance_queue",
        "support_queue",
    ],
    "what's the difference between standard delivery and a 180-day pre-order?": [
        "support_queue"
    ],
    "how do i get the cheapest delivery while still getting some items quickly?": [
        "tone_queue",
        "compliance_queue",
    ],
    "what is the status of all my orders?": ["tool_queue", "support_queue"],
    "when is my next delivery date and for which order?": [
        "tool_queue",
        "support_queue",
    ],
}


def _prompt_seed_by_name(name: str) -> dict[str, Any] | None:
    return next((seed for seed in PROMPT_SEEDS if seed["name"] == name), None)


def _prompt_to_dict(prompt, seed: dict[str, Any] | None = None) -> dict[str, Any]:
    prompt_messages = (
        getattr(prompt, "prompt", []) or seed.get("prompt", []) if seed else []
    )
    system_preview = ""
    for message in prompt_messages:
        message_dict = message if isinstance(message, dict) else message.model_dump()
        if message_dict.get("role") == "system":
            system_preview = message_dict.get("content", "")
            break

    return {
        "key": seed.get("key") if seed else getattr(prompt, "name", ""),
        "name": getattr(prompt, "name", seed.get("name") if seed else ""),
        "display_name": seed.get("display_name")
        if seed
        else getattr(prompt, "name", ""),
        "description": seed.get("description") if seed else "Langfuse-managed prompt",
        "label": seed.get("label") if seed else DEFAULT_PROMPT_LABEL,
        "version": getattr(prompt, "version", None),
        "labels": getattr(prompt, "labels", []),
        "preview": system_preview[:320],
    }


def _get_lesson_prompt(name: str, label: str | None = None, version: int | None = None):
    if version is not None:
        return langfuse.get_prompt(name, type="chat", version=version)
    return langfuse.get_prompt(name, type="chat", label=label or DEFAULT_PROMPT_LABEL)


def _ensure_lesson_prompts() -> list[dict[str, Any]]:
    prompts = []
    for seed in PROMPT_SEEDS:
        try:
            prompt = _get_lesson_prompt(seed["name"], label=seed["label"])
        except NotFoundError:
            langfuse.create_prompt(
                name=seed["name"],
                type=seed["type"],
                prompt=seed["prompt"],
                labels=[seed["label"]],
                tags=["lesson-16", "northwind", "support-agent"],
                commit_message="Seed Lesson 16 managed prompt",
            )
            prompt = _get_lesson_prompt(seed["name"], label=seed["label"])
        prompts.append(_prompt_to_dict(prompt, seed))
    return prompts


try:
    lesson_prompt_options = _ensure_lesson_prompts()
except Exception as e:
    lesson_prompt_options = []
    print(f"[WARN] Could not seed Langfuse prompts: {e}")


# ---------------------------------------------------------------------------
# Rung 5 — Live-traffic judge (autonomous monitoring)
# JUDGE_SYSTEM imported from prompts.py — single source of truth.
# Runs as a FastAPI BackgroundTask after every /chat response so judge scores
# appear in Langfuse automatically — no manual script needed.
# Only active when AZURE_OPENAI_API_KEY is present in .env.
# ---------------------------------------------------------------------------


def _get_openai_client():
    """Return an OpenAI client if Azure credentials are configured, else None."""
    api_key = os.getenv("AZURE_OPENAI_API_KEY")
    if not api_key or api_key.startswith("<"):
        return None, None
    raw_url = os.getenv("AZURE_OPENAI_BASE_URL", "")
    normalized = raw_url.rstrip("/")
    host = urlparse(normalized).netloc.lower()
    if (
        host.endswith("openai.azure.com")
        or host.endswith("cognitiveservices.azure.com")
    ) and not normalized.endswith("/openai/v1"):
        normalized = f"{normalized}/openai/v1"
    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key, base_url=f"{normalized}/")
        model = os.getenv("AZURE_OPENAI_MODEL", "gpt-4o")
        return client, model
    except Exception:
        return None, None


def _list_openai_models() -> list[str]:
    client, default_model = _get_openai_client()
    if client is None:
        return [default_model or os.getenv("AZURE_OPENAI_MODEL", "gpt-4o")]
    models = client.models.list()
    model_ids = sorted(
        {model.id for model in models.data if getattr(model, "id", None)}
    )
    return model_ids or [default_model or os.getenv("AZURE_OPENAI_MODEL", "gpt-4o")]


def _live_judge_task(trace_id: str, question: str, reply: str) -> None:
    """
    Background task: judge the reply and attach scores to the trace.
    Silently no-ops if Azure credentials are absent — keeps the app working
    during development without LLM keys.
    """
    client, model = _get_openai_client()
    if client is None:
        return
    try:
        messages = [
            {"role": "system", "content": JUDGE_SYSTEM},
            {
                "role": "user",
                "content": f"Question: {question}\n\nAgent reply: {reply}",
            },
        ]
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            response_format={"type": "json_object"},
            max_tokens=200,
        )
        scores = json.loads(resp.choices[0].message.content or "{}")
        langfuse.create_score(
            trace_id=trace_id,
            name="faithfulness",
            value=float(scores.get("faithfulness", 0.0)),
            data_type="NUMERIC",
            comment=scores.get("faithfulness_reason", ""),
        )
        langfuse.create_score(
            trace_id=trace_id,
            name="compliance_verdict",
            value=str(scores.get("compliance_verdict", "warn")).lower(),
            data_type="CATEGORICAL",
            comment=scores.get("compliance_reason", ""),
        )
        langfuse.create_score(
            trace_id=trace_id,
            name="compliance_category",
            value=str(scores.get("compliance_category", "none")).lower(),
            data_type="CATEGORICAL",
            comment="Which compliance area owns this issue.",
        )
        langfuse.create_score(
            trace_id=trace_id,
            name="compliance_severity",
            value=str(scores.get("compliance_severity", "medium")).lower(),
            data_type="CATEGORICAL",
            comment="How urgently this trace should be reviewed.",
        )
        langfuse.flush()
    except Exception:
        pass  # never let the judge crash the API


class ChatRequest(BaseModel):
    message: str
    question_queues: Optional[list[str]] = None
    question_label: Optional[str] = None
    model: Optional[str] = None
    system_prompt: Optional[str] = None
    prompt_name: Optional[str] = None
    prompt_label: Optional[str] = DEFAULT_PROMPT_LABEL
    prompt_version: Optional[int] = None


class ChatResponse(BaseModel):
    reply: str
    trace_id: str
    trace_url: Optional[str] = None  # direct link to this trace in Langfuse UI
    model: Optional[str] = None
    prompt: Optional[dict] = None
    tool_call: Optional[dict] = None
    queue_routing: Optional[list[dict[str, Any]]] = None


class FeedbackRequest(BaseModel):
    trace_id: str
    value: int  # 1 for thumbs-up, 0 for thumbs-down
    comment: Optional[str] = None


class ScoreConfigRequest(BaseModel):
    name: str
    data_type: str = "CATEGORICAL"
    description: Optional[str] = None
    categories: Optional[list[dict[str, float | str]]] = None
    min_value: Optional[float] = None
    max_value: Optional[float] = None


class SelectedScoreConfigRequest(BaseModel):
    name: str


# --- Rung 3: server-side / implicit feedback ---
class TicketResolutionRequest(BaseModel):
    trace_id: str
    resolved: bool  # True = business outcome achieved, False = specialist review needed


# --- Rung 4: dataset curation ---
class DatasetRequest(BaseModel):
    trace_id: str
    input: str  # the original user question
    expected_output: str  # the agent reply the user approved (👍)
    dataset_name: str = "user-approved-responses"


def _score_config_to_dict(config) -> dict:
    categories = []
    for category in config.categories or []:
        categories.append({"label": category.label, "value": category.value})

    return {
        "id": config.id,
        "name": config.name,
        "data_type": str(config.data_type),
        "description": config.description,
        "categories": categories,
        "min_value": config.min_value,
        "max_value": config.max_value,
        "is_archived": config.is_archived,
    }


def _list_score_configs() -> list[dict]:
    response = langfuse.api.score_configs.get(limit=100)
    return [
        _score_config_to_dict(config)
        for config in response.data or []
        if not config.is_archived
    ]


def _create_score_config(request: ScoreConfigRequest):
    try:
        data_type = ScoreConfigDataType(request.data_type.upper())
    except ValueError as error:
        valid_types = ", ".join(item.value for item in ScoreConfigDataType)
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported score config data type. Use one of: {valid_types}.",
        ) from error

    if data_type is not ScoreConfigDataType.CATEGORICAL and request.categories:
        raise HTTPException(
            status_code=400,
            detail="Categories are only valid for CATEGORICAL score configs.",
        )
    if data_type is not ScoreConfigDataType.NUMERIC and (
        request.min_value is not None or request.max_value is not None
    ):
        raise HTTPException(
            status_code=400,
            detail="Min/max values are only valid for NUMERIC score configs.",
        )

    payload = {
        "name": request.name,
        "data_type": data_type,
    }
    if request.description:
        payload["description"] = request.description
    if data_type is ScoreConfigDataType.CATEGORICAL:
        categories = request.categories or DEFAULT_SCORE_CONFIG["categories"]
        parsed_categories = [
            ConfigCategory(label=str(category["label"]), value=float(category["value"]))
            for category in categories
        ]
        if not parsed_categories:
            raise HTTPException(
                status_code=400,
                detail="CATEGORICAL score configs require at least one category.",
            )
        payload["categories"] = parsed_categories
    elif data_type is ScoreConfigDataType.NUMERIC and request.min_value is not None:
        payload["min_value"] = request.min_value
    if data_type is ScoreConfigDataType.NUMERIC and request.max_value is not None:
        payload["max_value"] = request.max_value

    return langfuse.api.score_configs.create(**payload)


def _ensure_default_score_config() -> None:
    try:
        configs = _list_score_configs()
        if any(config["name"] == DEFAULT_SCORE_CONFIG["name"] for config in configs):
            return
        _create_score_config(ScoreConfigRequest(**DEFAULT_SCORE_CONFIG))
    except Exception:
        # The demo can still run if Langfuse is temporarily unavailable.
        pass


def _active_score_config_id() -> Optional[str]:
    """
    Returns the selected score config id for annotation queues.
    Falls back to the default course score config when needed.
    """
    configs = _list_score_configs()
    selected = next(
        (config for config in configs if config["name"] == selected_score_config_name),
        None,
    )
    if selected:
        return selected["id"]

    default = next(
        (
            config
            for config in configs
            if config["name"] == DEFAULT_SCORE_CONFIG["name"]
        ),
        None,
    )
    return default["id"] if default else None


def _ensure_annotation_queue() -> Optional[str]:
    """Create (or find) the lesson annotation queue and return its id."""
    score_config_id = _active_score_config_id()
    if not score_config_id:
        return None

    queues = langfuse.api.annotation_queues.list_queues(page=1, limit=100)
    existing = next(
        (
            queue
            for queue in (queues.data or [])
            if queue.name == DEFAULT_ANNOTATION_QUEUE_NAME
        ),
        None,
    )
    if existing:
        return existing.id

    created = langfuse.api.annotation_queues.create_queue(
        name=DEFAULT_ANNOTATION_QUEUE_NAME,
        description=DEFAULT_ANNOTATION_QUEUE_DESCRIPTION,
        score_config_ids=[score_config_id],
    )
    return created.id


def _normalize_question_text(question: str) -> str:
    return " ".join((question or "").strip().lower().split())


def _infer_queue_hints_from_question(question: str) -> set[str]:
    normalized = _normalize_question_text(question)
    queues = set(QUESTION_TO_QUEUE_HINTS.get(normalized, []))

    # Fallback keyword routing for manual questions outside the dropdown set.
    if any(
        token in normalized for token in ["status of", "my orders", "delivery date", "item ship"]
    ):
        queues.add("tool_queue")
    if any(
        token in normalized
        for token in [
            "returns",
            "refund",
            "cancel",
            "lead time",
            "made-to-order",
            "safe for",
            "winter climb",
        ]
    ):
        queues.add("compliance_queue")
    if any(
        token in normalized
        for token in ["worried", "confused", "complain", "not happy", "upset"]
    ):
        queues.add("tone_queue")

    if not queues:
        queues.add("support_queue")
    return queues


def _ensure_named_workshop_queue(queue_name: str) -> Optional[str]:
    queue_def = WORKSHOP_QUEUE_DEFINITIONS.get(queue_name)
    if not queue_def:
        return None

    score_config_id = _active_score_config_id()
    queues = langfuse.api.annotation_queues.list_queues(page=1, limit=100)
    existing = next(
        (queue for queue in (queues.data or []) if queue.name == queue_name),
        None,
    )
    if existing:
        return existing.id

    payload: dict[str, Any] = {
        "name": queue_name,
        "description": queue_def["description"],
    }
    if score_config_id:
        payload["score_config_ids"] = [score_config_id]

    created = langfuse.api.annotation_queues.create_queue(**payload)
    return created.id


def _enqueue_trace_to_named_queue(trace_id: str, queue_name: str) -> dict[str, Any]:
    queue_def = WORKSHOP_QUEUE_DEFINITIONS.get(queue_name, {})
    try:
        queue_id = _ensure_named_workshop_queue(queue_name)
        if not queue_id:
            return {
                "queue_name": queue_name,
                "owner": queue_def.get("owner", "unknown"),
                "goal": queue_def.get("goal", "Unknown goal"),
                "queued": False,
                "reason": "unknown_queue",
            }

        existing_items = langfuse.api.annotation_queues.list_queue_items(
            queue_id, page=1, limit=100
        )
        for item in existing_items.data or []:
            if (
                item.object_id == trace_id
                and item.object_type == AnnotationQueueObjectType.TRACE
            ):
                return {
                    "queue_name": queue_name,
                    "owner": queue_def.get("owner", "unknown"),
                    "goal": queue_def.get("goal", "Unknown goal"),
                    "queued": False,
                    "reason": "already_queued",
                    "queue_id": queue_id,
                }

        langfuse.api.annotation_queues.create_queue_item(
            queue_id,
            object_id=trace_id,
            object_type=AnnotationQueueObjectType.TRACE,
        )
        return {
            "queue_name": queue_name,
            "owner": queue_def.get("owner", "unknown"),
            "goal": queue_def.get("goal", "Unknown goal"),
            "queued": True,
            "queue_id": queue_id,
        }
    except Exception as error:
        return {
            "queue_name": queue_name,
            "owner": queue_def.get("owner", "unknown"),
            "goal": queue_def.get("goal", "Unknown goal"),
            "queued": False,
            "reason": "queue_api_error",
            "detail": str(error),
        }


def _route_trace_to_workshop_queues(
    trace_id: str,
    question: str,
    tool_call: Optional[dict],
    requested_queues: Optional[list[str]],
) -> list[dict[str, Any]]:
    queue_names = {
        queue_name
        for queue_name in (requested_queues or [])
        if queue_name in WORKSHOP_QUEUE_DEFINITIONS
    }
    if not queue_names:
        queue_names = _infer_queue_hints_from_question(question)
    if tool_call:
        queue_names.add("tool_queue")

    results = []
    for queue_name in sorted(queue_names):
        results.append(_enqueue_trace_to_named_queue(trace_id, queue_name))
    return results


def _enqueue_trace_for_annotation_queue(trace_id: str) -> dict[str, Any]:
    """Best-effort enqueue to keep feedback traces visible in human review."""
    try:
        queue_id = _ensure_annotation_queue()
        if not queue_id:
            return {
                "queued": False,
                "reason": "no_score_config",
            }

        existing_items = langfuse.api.annotation_queues.list_queue_items(
            queue_id, page=1, limit=100
        )
        for item in existing_items.data or []:
            if (
                item.object_id == trace_id
                and item.object_type == AnnotationQueueObjectType.TRACE
            ):
                return {
                    "queued": False,
                    "reason": "already_queued",
                    "queue_id": queue_id,
                }

        langfuse.api.annotation_queues.create_queue_item(
            queue_id,
            object_id=trace_id,
            object_type=AnnotationQueueObjectType.TRACE,
        )
        return {
            "queued": True,
            "queue_id": queue_id,
        }
    except Exception as error:
        return {
            "queued": False,
            "reason": "queue_api_error",
            "detail": str(error),
        }


def _mock_orders_tool(message: str) -> Optional[dict]:
    lower_message = message.lower()
    if "status" in lower_message or "my orders" in lower_message:
        output = {
            "total_order_value": "£1,486.00",
            "orders": [
                {
                    "product": "Standard Delivery: trail running shoes",
                    "value": "£186.00",
                    "status": "Dispatched",
                },
                {"product": "90-day pre-order: winter sleeping bag", "value": "£300.00", "status": "Awaiting stock"},
                {
                    "product": "Made-to-Order Expedition Tent",
                    "value": "£1,000.00",
                    "status": "In production",
                },
            ],
            "fulfilment_note": "Items ship from three regional warehouses, so orders can arrive in separate parcels.",
        }
        return {
            "name": "get_customer_orders",
            "input": {"client_id": "mock-client-1042"},
            "output": output,
            "summary": "You have three mocked orders worth £1,486.00 in total: a Standard Delivery order, a pre-order, and a Made-to-Order item.",
        }

    if "delivery date" in lower_message or "item ship" in lower_message:
        output = {
            "next_delivery_date": "2026-09-18",
            "product": "Made-to-Order Expedition Tent",
            "value": "£1,000.00",
            "next_step": "Confirm the delivery address 14 days before dispatch.",
        }
        return {
            "name": "get_next_delivery",
            "input": {"client_id": "mock-client-1042"},
            "output": output,
            "summary": "Your next mocked delivery is the Made-to-Order Expedition Tent on 18 September 2026.",
        }

    return None


@app.post("/chat", response_model=ChatResponse)
def fake_chat(request: ChatRequest, background_tasks: BackgroundTasks):
    """
    Simulate an agent response.
    Creates a Langfuse trace, returns trace_id to the frontend, and
    automatically schedules a live judge run (Rung 5) as a background task.
    """
    # start_observation() auto-generates the trace ID in v4 (OTEL format).
    # We read it back from agent_span.trace_id after creation.
    # Tags are set via propagate_attributes() context manager, not start_observation().
    requested_model = (request.model or "").strip() or os.getenv(
        "AZURE_OPENAI_MODEL", "gpt-4o"
    )
    prompt_name = (request.prompt_name or DEFAULT_SUPPORT_PROMPT_NAME).strip()
    prompt_label = (request.prompt_label or DEFAULT_PROMPT_LABEL).strip()
    lf_prompt = None
    prompt_details = None
    try:
        lf_prompt = _get_lesson_prompt(
            prompt_name, label=prompt_label, version=request.prompt_version
        )
        prompt_details = _prompt_to_dict(lf_prompt, _prompt_seed_by_name(prompt_name))
        messages = lf_prompt.compile(
            user_input=request.message, product_context=ALL_PRODUCT_CONTEXT
        )
    except Exception as e:
        system_prompt = (request.system_prompt or "").strip() or SUPPORT_SYSTEM
        messages = [
            {
                "role": "system",
                "content": system_prompt
                + "\n\nProduct knowledge:\n"
                + ALL_PRODUCT_CONTEXT,
            },
            {"role": "user", "content": request.message},
        ]
        prompt_details = {
            "name": "local-fallback",
            "display_name": "Local fallback",
            "label": "local",
            "version": None,
            "error": str(e),
        }

    question_queue_hints = request.question_queues or sorted(
        _infer_queue_hints_from_question(request.message)
    )

    with propagate_attributes(tags=["16-user-feedback-loop"]):
        agent_span = langfuse.start_observation(
            name="northwind-support-agent",
            as_type="agent",
            input={
                "message": request.message,
                "question_label": request.question_label,
                "question_queue_hints": question_queue_hints,
                "model": requested_model,
                "prompt": prompt_details,
            },
        )
    trace_id = agent_span.trace_id
    tool_call = _mock_orders_tool(request.message)

    if tool_call:
        tool_span = agent_span.start_observation(
            name=tool_call["name"],
            as_type="tool",
            input=tool_call["input"],
        )
        tool_span.update(output=tool_call["output"])
        tool_span.end()
        reply = (
            f"{tool_call['summary']} This is mock order data for the lesson, "
            "not live account information."
        )

    # Try to call the real LLM; fall back to a static template if no key is configured.
    client, _ = _get_openai_client()
    if not tool_call and client is not None:
        try:
            generation = agent_span.start_observation(
                name="northwind-support-generation",
                as_type="generation",
                model=requested_model,
                prompt=lf_prompt,
                input=messages,
            )
            resp = client.chat.completions.create(
                model=requested_model, messages=messages, max_tokens=300
            )
            reply = resp.choices[0].message.content or "(no response)"
            generation.update(
                output=reply,
                usage_details=(
                    resp.usage.model_dump(
                        include={
                            "prompt_tokens",
                            "completion_tokens",
                            "total_tokens",
                        }
                    )
                    if resp.usage is not None
                    else {}
                ),
            )
            generation.end()
        except Exception as e:
            reply = (
                f"Thank you for contacting Northwind Outfitters support. Regarding '{request.message}': "
                f"a member of our team will follow up shortly. (LLM error: {e})"
            )
    elif not tool_call:
        # Static fallback — real LLM replies need AZURE_OPENAI_API_KEY in .env
        reply = (
            f"Thank you for contacting Northwind Outfitters support. Regarding '{request.message}': "
            "a member of our team will follow up within one business day. "
            "For immediate product information, please visit our Help Centre."
        )

    agent_span.update(output={"reply": reply})
    agent_span.end()
    try:
        langfuse.flush()  # best-effort; don't let network errors break the response
    except Exception:
        pass

    # Rung 5 — schedule live judge; runs after response is sent, never blocks the user
    background_tasks.add_task(_live_judge_task, trace_id, request.message, reply)

    queue_routing = _route_trace_to_workshop_queues(
        trace_id=trace_id,
        question=request.message,
        tool_call=tool_call,
        requested_queues=request.question_queues,
    )

    return ChatResponse(
        reply=reply,
        trace_id=trace_id,
        trace_url=langfuse.get_trace_url(trace_id=trace_id),
        model=requested_model,
        prompt=prompt_details,
        tool_call=tool_call,
        queue_routing=queue_routing,
    )


@app.post("/feedback")
def submit_feedback(request: FeedbackRequest):
    """
    Receive a thumbs-up or thumbs-down from the UI and attach it to the trace.

    v4 SDK: langfuse.create_score(trace_id=...) is the post-hoc scoring API.
    This mirrors what Lesson 14 (02_human_feedback.py) teaches.
    """
    try:
        langfuse.create_score(
            trace_id=request.trace_id,
            name="user_feedback",
            value=float(request.value),
            data_type="BOOLEAN",
            comment=request.comment
            or ("Helpful" if request.value == 1 else "Not helpful"),
        )
        queue_result = _enqueue_trace_for_annotation_queue(request.trace_id)
        try:
            langfuse.flush()  # best-effort
        except Exception:
            pass
        return {"status": "success", "annotation_queue": queue_result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# Rung 3 — Server-side / implicit feedback
# ---------------------------------------------------------------------------
@app.post("/ticket-resolved")
def ticket_resolved(request: TicketResolutionRequest):
    """
    Simulate a downstream business event posting a score with no user button click.

    In a real Northwind deployment this endpoint would be called by the CRM or
    order management system when a customer's order is completed or needs specialist review —
    not by the end user. This is the "implicit feedback" pattern.
    """
    try:
        langfuse.create_score(
            trace_id=request.trace_id,
            name="business-outcome",
            value=1.0 if request.resolved else 0.0,
            data_type="BOOLEAN",
            comment=(
                "Order completed after Flo guidance"
                if request.resolved
                else "Specialist review needed before order dispatch"
            ),
        )
        queue_result = _enqueue_trace_for_annotation_queue(request.trace_id)
        try:
            langfuse.flush()
        except Exception:
            pass
        return {
            "status": "success",
            "resolved": request.resolved,
            "annotation_queue": queue_result,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# Rung 4 — Dataset curation from high-confidence traces
# ---------------------------------------------------------------------------
@app.post("/dataset/add-trace")
def add_to_dataset(request: DatasetRequest):
    """
    Programmatically add a user-approved trace to a Langfuse dataset.

    Called after a user clicks 👍 so that the question + approved reply become
    ground truth (expected_output) for LLM-as-a-Judge regression tests.

    Langfuse SDK: create_dataset ensures the dataset exists (idempotent),
    then create_dataset_item links the trace as a labelled example.
    """
    try:
        # create_dataset is idempotent — safe to call on every request
        langfuse.create_dataset(name=request.dataset_name)

        langfuse.create_dataset_item(
            dataset_name=request.dataset_name,
            input={"question": request.input},
            expected_output=request.expected_output,
            metadata={
                "trace_id": request.trace_id,
                "source": "user-feedback-thumbs-up",
            },
        )
        try:
            langfuse.flush()
        except Exception:
            pass
        return {"status": "success", "dataset": request.dataset_name}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# Score Configs — setup + annotation selection
# ---------------------------------------------------------------------------
@app.get("/score-configs")
def get_score_configs():
    """
    Returns score configs available to Langfuse annotations.
    Also seeds one course-specific default config so the lesson works from a
    fresh local setup without requiring a manual Settings click first.
    """
    try:
        _ensure_default_score_config()
        configs = _list_score_configs()
        return {
            "score_configs": configs,
            "selected": selected_score_config_name,
            "default": DEFAULT_SCORE_CONFIG,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/score-configs")
def create_score_config(request: ScoreConfigRequest):
    """
    Creates a score config and selects it for this demo's annotation card.
    Score configs are immutable in Langfuse, so the frontend presents this as
    an intentional setup action rather than a casual edit form.
    """
    global selected_score_config_name
    try:
        existing = _list_score_configs()
        existing_config = next(
            (config for config in existing if config["name"] == request.name), None
        )
        if existing_config:
            selected_score_config_name = existing_config["name"]
            return {
                "score_config": existing_config,
                "selected": selected_score_config_name,
            }

        created = _create_score_config(request)
        selected_score_config_name = created.name
        return {
            "score_config": _score_config_to_dict(created),
            "selected": selected_score_config_name,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/score-configs/selected")
def select_score_config(request: SelectedScoreConfigRequest):
    """Selects which score config the UI highlights for manual annotation."""
    global selected_score_config_name
    try:
        configs = _list_score_configs()
        if not any(config["name"] == request.name for config in configs):
            raise HTTPException(status_code=404, detail="Score config not found")
        selected_score_config_name = request.name
        return {"selected": selected_score_config_name}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/score-configs/{config_id}")
def archive_score_config(config_id: str):
    """Archives a learner-created score config while protecting lesson defaults."""
    global selected_score_config_name
    try:
        config = _score_config_to_dict(langfuse.api.score_configs.get_by_id(config_id))
        if config["name"] in PROTECTED_SCORE_CONFIG_NAMES:
            raise HTTPException(
                status_code=400,
                detail="This score config is protected because it is part of the lesson's core evaluation model.",
            )

        archived = langfuse.api.score_configs.update(config_id, is_archived=True)
        if selected_score_config_name == config["name"]:
            selected_score_config_name = DEFAULT_SCORE_CONFIG["name"]
        return {
            "score_config": _score_config_to_dict(archived),
            "selected": selected_score_config_name,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# Config — lets the frontend know which features are active without requiring
# the user to check the .env manually.
# ---------------------------------------------------------------------------
@app.get("/config")
def get_config():
    """
    Returns capability flags and Langfuse UI deep-links so the frontend can
    show accurate status and let learners jump straight to relevant pages.
    """
    client, model = _get_openai_client()
    langfuse_host = os.getenv("LANGFUSE_BASE_URL") or os.getenv(
        "LANGFUSE_HOST", "http://localhost:3000"
    )

    # Derive project-level URLs from the trace URL pattern:
    # {host}/project/{project_id}/traces/{trace_id}
    sample_url = langfuse.get_trace_url(trace_id="placeholder")
    base_project_url = None
    if sample_url:
        base_project_url = sample_url.replace("/traces/placeholder", "")

    project_id = None
    if base_project_url and "/project/" in base_project_url:
        project_id = base_project_url.rsplit("/project/", 1)[-1]

    langfuse_status = "connected"
    status_detail = None
    organization_name = os.getenv("LANGFUSE_ORGANIZATION_NAME") or "Unknown"
    organization_source = (
        "env" if os.getenv("LANGFUSE_ORGANIZATION_NAME") else "fallback"
    )
    project_name = os.getenv("LANGFUSE_PROJECT_NAME") or "Unknown"
    project_name_source = "env" if os.getenv("LANGFUSE_PROJECT_NAME") else "fallback"
    project_id_source = "trace_url" if project_id else "fallback"
    try:
        # Lightweight call to confirm backend can reach Langfuse with current keys.
        langfuse.api.score_configs.get(limit=1)

        # Resolve authoritative project + organization names from API metadata.
        projects_response = langfuse.api.projects.get()
        if projects_response.data:
            project = projects_response.data[0]
            if project.name:
                project_name = project.name
                project_name_source = "api"
            if project.id:
                project_id = project.id
                project_id_source = "api"
            if getattr(project, "organization", None) and project.organization.name:
                organization_name = project.organization.name
                organization_source = "api"
    except Exception as error:
        langfuse_status = "error"
        status_detail = str(error)

    # Resolve the dataset ID so the deep-link uses /datasets/{id}/items
    # (Langfuse routing requires the CUID, not the human-readable name).
    datasets_url = None
    if base_project_url:
        try:
            ds = langfuse.get_dataset("user-approved-responses")
            datasets_url = f"{base_project_url}/datasets/{ds.id}/items"
        except Exception:
            # Dataset doesn't exist yet — link to the datasets list
            datasets_url = f"{base_project_url}/datasets"

    if project_name == "Unknown" and project_id:
        project_name = project_id
        project_name_source = "project_id_fallback"

    source_labels = {
        "api": "Langfuse API metadata",
        "env": "environment variables",
        "trace_url": "Langfuse trace URL",
        "project_id_fallback": "project ID fallback",
        "fallback": "fallback value",
    }

    source_set = {organization_source, project_name_source, project_id_source}
    if source_set == {"api"}:
        loaded_from_summary = "Loaded from Langfuse API metadata."
    elif "fallback" in source_set or "project_id_fallback" in source_set:
        loaded_from_summary = "Fallback values in use for one or more fields."
    else:
        loaded_from_summary = "Loaded from configured sources."

    return {
        "live_judge_enabled": client is not None,
        "llm_enabled": client is not None,
        "default_model": model or os.getenv("AZURE_OPENAI_MODEL", "gpt-4o"),
        "default_system_prompt": SUPPORT_SYSTEM,
        "default_prompt": {
            "name": DEFAULT_SUPPORT_PROMPT_NAME,
            "label": DEFAULT_PROMPT_LABEL,
        },
        "langfuse_urls": {
            "traces": f"{base_project_url}/traces" if base_project_url else None,
            "prompts": f"{base_project_url}/prompts" if base_project_url else None,
            "score_analytics": f"{base_project_url}/scores"
            if base_project_url
            else None,
            "datasets": datasets_url,
            "experiments": f"{base_project_url}/experiments"
            if base_project_url
            else None,
            "annotation": f"{base_project_url}/annotation-queues"
            if base_project_url
            else None,
            "score_configs": f"{base_project_url}/settings"
            if base_project_url
            else None,
        },
        "langfuse_config": {
            "host": langfuse_host,
            "organization_name": organization_name,
            "project_name": project_name,
            "project_id": project_id,
            "project_url": base_project_url,
            "status": langfuse_status,
            "status_detail": status_detail,
            "sources": {
                "organization_name": organization_source,
                "project_name": project_name_source,
                "project_id": project_id_source,
            },
            "source_labels": source_labels,
            "loaded_from_summary": loaded_from_summary,
        },
    }


@app.get("/prompts")
def get_prompts():
    """Return Langfuse-managed lesson prompts for the frontend selector."""
    try:
        prompts = _ensure_lesson_prompts()
        return {
            "prompts": prompts,
            "default": {
                "name": DEFAULT_SUPPORT_PROMPT_NAME,
                "label": DEFAULT_PROMPT_LABEL,
            },
            "langfuse_managed": True,
        }
    except Exception as e:
        fallback_prompts = [
            {
                "key": seed["key"],
                "name": seed["name"],
                "display_name": seed["display_name"],
                "description": seed["description"],
                "label": seed["label"],
                "version": None,
                "labels": [seed["label"]],
                "preview": seed["prompt"][0]["content"][:320],
            }
            for seed in PROMPT_SEEDS
        ]
        return {
            "prompts": fallback_prompts,
            "default": {
                "name": DEFAULT_SUPPORT_PROMPT_NAME,
                "label": DEFAULT_PROMPT_LABEL,
            },
            "langfuse_managed": False,
            "error": str(e),
        }


@app.get("/models")
def get_models():
    """Return model/deployment IDs available through the configured OpenAI URL."""
    try:
        models = _list_openai_models()
        _, default_model = _get_openai_client()
        return {
            "models": models,
            "default_model": default_model or os.getenv("AZURE_OPENAI_MODEL", "gpt-4o"),
        }
    except Exception as e:
        raise HTTPException(
            status_code=502, detail=f"Unable to list OpenAI models: {e}"
        )


@app.post("/reset-demo")
def reset_demo():
    """Reset local Langfuse course data by running the repo reset script."""
    repo_root = Path(__file__).resolve().parents[2]
    script = repo_root / "scripts" / "reset_project.py"
    if not script.exists():
        raise HTTPException(status_code=404, detail="Reset script not found")

    result = subprocess.run(
        ["uv", "run", "--with", "requests", "python", str(script)],
        cwd=repo_root,
        capture_output=True,
        text=True,
        timeout=60,
    )
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or "Reset failed"
        raise HTTPException(status_code=500, detail=detail[-1000:])
    return {"status": "reset", "output": result.stdout[-2000:]}


# ---------------------------------------------------------------------------
# Scores — fetches all Langfuse scores for a trace so the UI can display
# judge results inline without requiring the user to open the dashboard.
# ---------------------------------------------------------------------------
@app.get("/scores/{trace_id}")
def get_scores(trace_id: str):
    """
    Returns all scores attached to a trace from Langfuse.
    The frontend polls this endpoint after receiving a chat response to show
    faithfulness and decomposed compliance scores once the background judge has
    finished.
    """
    try:
        response = langfuse.api.scores.get_many(trace_id=trace_id, limit=20)
        scores = [
            {
                "name": s.name,
                "value": s.value,
                "string_value": getattr(s, "string_value", None),
                "comment": s.comment,
                "data_type": str(s.data_type) if s.data_type else None,
            }
            for s in (response.data or [])
        ]
        return {"scores": scores}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
