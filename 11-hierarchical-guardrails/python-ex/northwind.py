"""Fictional northwind.example data and the web-search tool."""

import re

from openai.types.chat import ChatCompletionToolParam


# --- Fictional "web" data for northwind.example ------------------------------
# Self-contained demo data. In a real integration search_northwind_web()
# would issue an HTTP request to northwind.example and return scraped text.
NORTHWIND_ACCOUNTS: list[dict[str, str]] = [
    {
        "name": "Personal",
        "summary": "Free account for individual shoppers. Order tracking, saved "
        "addresses, and the standard 30-day Returns Promise.",
    },
    {
        "name": "Trail Club",
        "summary": "Free loyalty membership: points on every order, member prices, "
        "and a 60-day returns window.",
    },
    {
        "name": "Club & School",
        "summary": "Group account for clubs and schools: bulk pricing, one invoice "
        "per order, and delivery to a single venue.",
    },
]

# OpenAI function-calling tool definition the model can choose to invoke.
NORTHWIND_TOOLS: list[ChatCompletionToolParam] = [
    {
        "type": "function",
        "function": {
            "name": "search_northwind_web",
            "description": (
                "Search northwind.example for information about the customer "
                "accounts it offers."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "What to look up on northwind.example.",
                    }
                },
                "required": ["query"],
            },
        },
    }
]


def search_northwind_web(query: str) -> str:
    """Fictional web search over northwind.example.

    Returns a text blob (as if scraped from the site) describing the customer
    accounts on offer. Kept self-contained so the demo runs without network
    access; swap the body for a real HTTP fetch to hit the live site.
    """
    lines = [f"Results for '{query}' on northwind.example:"]
    for account in NORTHWIND_ACCOUNTS:
        lines.append(f"- {account['name']} account: {account['summary']}")
    return "\n".join(lines)


def extract_first_account(answer: str) -> str | None:
    """Best-effort parse of the first account name from the model's answer."""
    for account in NORTHWIND_ACCOUNTS:
        if re.search(re.escape(account["name"]), answer, re.IGNORECASE):
            return account["name"]
    return None
