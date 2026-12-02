"""Shared configuration for lesson 04."""

import os
from langfuse import Langfuse
from openai import AzureOpenAI

langfuse = Langfuse(
    public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
    secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
)

openai_client = AzureOpenAI(
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-08-01-preview"),
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT", "https://example.openai.azure.com/"),
)

MODEL = "gpt-4o-mini"


def usage_dict(response):
    """Extract usage stats from OpenAI response.
    Docs: https://langfuse.com/docs/model-usage-and-cost
    """
    if hasattr(response, "usage") and response.usage:
        return {
            "input": response.usage.prompt_tokens,
            "output": response.usage.completion_tokens,
        }
    return {}
