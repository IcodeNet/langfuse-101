"""Shared clients: Langfuse and OpenAI.

Concept taught: Client initialisation and environment discipline.
Every Langfuse project needs exactly one Langfuse client and one LLM client,
both configured from environment variables so secrets never live in code.
Docs: https://langfuse.com/docs/sdk/python/low-level-sdk#client-setup
"""

import os
from pathlib import Path
from urllib.parse import urlparse

from langfuse import Langfuse
from openai import OpenAI


# ── .env loader ──────────────────────────────────────────────────────────────
# Reads a local .env file so this lesson runs without any shell export magic.
# Does NOT overwrite variables already set in the environment (CI-safe).


def _load_dotenv() -> None:
    env_path = Path(__file__).with_name(".env")
    if not env_path.exists():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv()


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def _azure_base_url() -> str:
    """Normalise an Azure OpenAI endpoint to the path the SDK expects."""
    raw = os.getenv("AZURE_OPENAI_BASE_URL") or os.getenv("AZURE_OPENAI_ENDPOINT")
    if not raw:
        raise RuntimeError(
            "Missing required environment variable: "
            "AZURE_OPENAI_BASE_URL or AZURE_OPENAI_ENDPOINT"
        )
    url = raw.rstrip("/")
    host = urlparse(url).netloc.lower()
    if host.endswith("services.ai.azure.com"):
        raise RuntimeError(
            "AZURE_OPENAI_BASE_URL points to an Azure AI Foundry project endpoint. "
            "Use the Azure OpenAI resource endpoint instead."
        )
    if (
        host.endswith("openai.azure.com")
        or host.endswith("cognitiveservices.azure.com")
    ) and not url.endswith("/openai/v1"):
        url = f"{url}/openai/v1"
    return f"{url}/"


def usage_dict(response) -> dict:
    """Extract token counts from an OpenAI response for cost tracking.

    Concept: Cost & latency interpretation.
    Passing usage_details to a generation lets Langfuse show per-call token
    counts and infer USD cost using its built-in model price table.
    Docs: https://langfuse.com/docs/model-usage-and-cost
    """
    if response.usage is None:
        return {}
    return response.usage.model_dump(
        include={"prompt_tokens", "completion_tokens", "total_tokens"}
    )


# ── Langfuse client ───────────────────────────────────────────────────────────
# Concept: Langfuse client.
# The client is a singleton — one per process.  It owns the internal queue that
# buffers events before shipping them to the Langfuse server.
# Docs: https://langfuse.com/docs/sdk/python/low-level-sdk#client-setup
langfuse = Langfuse(
    public_key=require_env("LANGFUSE_PUBLIC_KEY"),
    secret_key=require_env("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
)

# ── OpenAI client ─────────────────────────────────────────────────────────────
openai_client = OpenAI(
    api_key=require_env("AZURE_OPENAI_API_KEY"),
    base_url=_azure_base_url(),
)

MODEL = os.getenv("AZURE_OPENAI_MODEL", "gpt-4o")
