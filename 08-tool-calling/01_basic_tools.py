"""01_basic_tools.py — Tracing tool calls as dedicated observations.

Scenario
--------
The Northwind Outfitters support agent has three tools:
  - search_northwind_products()   — look up delivery options for an order
  - get_delivery_price()          — fetch the current delivery price
  - check_returns_window()        — check whether an item can still be returned

We instrument each tool so its name, inputs, outputs, and timing are
recorded in Langfuse as tool-type observations.

Concept: as_type="tool"
------------------------
A tool span is a named sub-observation for a discrete, callable action
the agent took.  Using as_type="tool" (rather than "span") signals to
Langfuse that this step was a deterministic function call, not an LLM
inference.  In the UI, tool spans get a wrench icon and are displayed
separately from generation spans in the trace tree.

Concept: @observe with as_type
--------------------------------
The @observe(as_type="tool") decorator is the most concise way to
instrument a function as a tool — no manual span management required.
The function arguments become the tool's input; the return value becomes
its output.

Run
---
    uv sync
    cp .env.example .env  # only needs LANGFUSE_* keys
    uv run python 01_basic_tools.py
"""

import time
from typing import Any

from dotenv import load_dotenv
from langfuse import get_client, observe, propagate_attributes

load_dotenv()

langfuse = get_client()

# ---------------------------------------------------------------------------
# Simulated Northwind Outfitters data (in production these would be API calls).
# ---------------------------------------------------------------------------
NORTHWIND_PRODUCTS = [
    {"name": "Standard Delivery", "min_order": 0, "lead_days": 5},
    {"name": "Next-Day Delivery", "min_order": 0, "lead_days": 1},
    {"name": "Click & Collect", "min_order": 0, "lead_days": 3},
    {"name": "Pre-order 30", "min_order": 0, "lead_days": 30},
    {"name": "Pre-order 90", "min_order": 0, "lead_days": 90},
    {
        "name": "Made-to-Order",
        "min_order": 150,
        "lead_days": 56,
    },  # Made-to-Order items start at £150
]

DELIVERY_PRICES: dict[str, float] = {
    "Standard Delivery": 3.95,
    "Next-Day Delivery": 5.95,
    "Click & Collect": 0.00,
    "Pre-order 30": 3.95,
    "Pre-order 90": 3.95,
    "Made-to-Order": 0.00,
}

FREE_DELIVERY_THRESHOLD = 50  # GBP: Standard Delivery is free above this order value
RETURNS_WINDOW_DAYS = 30  # days from delivery for unused items
TRAIL_CLUB_RETURNS_WINDOW_DAYS = 60  # Trail Club members get longer


# ---------------------------------------------------------------------------
# Tool 1: search for delivery options matching a filter.
#
# @observe(as_type="tool") wraps the function in a tool span.
# The function args are captured as input; the return value as output.
# ---------------------------------------------------------------------------
@observe(as_type="tool")
def search_northwind_products(
    order_value: float = 0,
    max_lead_days: int | None = None,
) -> list[dict[str, Any]]:
    """Return Northwind delivery options matching the caller's constraints."""
    time.sleep(0.05)  # Simulate API latency
    results = []
    for product in NORTHWIND_PRODUCTS:
        if product["min_order"] > order_value:
            continue
        if max_lead_days is not None and product["lead_days"] > max_lead_days:
            continue
        results.append(product)
    return results


# ---------------------------------------------------------------------------
# Tool 2: fetch the current delivery price for a named option.
# ---------------------------------------------------------------------------
@observe(as_type="tool")
def get_delivery_price(option_name: str, order_value: float) -> dict[str, Any]:
    """Return the current delivery price for a Northwind delivery option."""
    time.sleep(0.03)
    price = DELIVERY_PRICES.get(option_name)
    if price is None:
        return {"error": f"Unknown delivery option: {option_name}"}
    if option_name == "Standard Delivery" and order_value >= FREE_DELIVERY_THRESHOLD:
        price = 0.00
    return {"option": option_name, "price_gbp": price}


# ---------------------------------------------------------------------------
# Tool 3: check whether an earlier order is still inside the returns window.
# ---------------------------------------------------------------------------
@observe(as_type="tool")
def check_returns_window(days_since_delivery: int, trail_club_member: bool) -> dict[str, Any]:
    """Return Returns Promise details for an item delivered N days ago."""
    time.sleep(0.02)
    window = TRAIL_CLUB_RETURNS_WINDOW_DAYS if trail_club_member else RETURNS_WINDOW_DAYS
    return {
        "days_since_delivery": days_since_delivery,
        "window_days": window,
        "days_left": max(window - days_since_delivery, 0),
        "can_return_unused": days_since_delivery <= window,
    }


# ---------------------------------------------------------------------------
# Agent function that calls all three tools and records the overall query.
# ---------------------------------------------------------------------------
@observe(as_type="agent")
def answer_order_query(
    customer_id: str,
    order_value: float,
    max_lead_days: int,
    days_since_last_delivery: int,
    trail_club_member: bool = False,
) -> dict[str, Any]:
    """Answer: 'How can I get this order, and can I still return my last one?'

    Trace tree (all tool calls are auto-nested under this agent span):
        [agent] answer-order-query
          └── [tool] search_northwind_products
          └── [tool] get_delivery_price  (one per matching option)
          └── [tool] check_returns_window
    """
    # User and lesson tags belong on the trace, not on individual tool calls;
    # propagation keeps every auto-created child span grouped for filtering.
    with propagate_attributes(user_id=customer_id, tags=["08-tool-calling"]):
        # Find delivery options that fit the order value and how soon the customer needs it.
        options = search_northwind_products(
            order_value=order_value,
            max_lead_days=max_lead_days,
        )

        # Fetch the current price for each matching option.
        prices = []
        for option in options:
            price_data = get_delivery_price(option["name"], order_value)
            if "error" not in price_data:
                prices.append(price_data)

        # Check whether the last delivered order can still be returned.
        returns = check_returns_window(days_since_last_delivery, trail_club_member)

    cheapest = min(prices, key=lambda p: p["price_gbp"], default=None)
    answer = {
        "matching_options": [p["option"] for p in prices],
        "cheapest_option": cheapest,
        "returns_window": returns,
    }

    print(f"Customer: {customer_id}  order value: £{order_value:,.2f}")
    print(f"Matching delivery options: {answer['matching_options']}")
    if cheapest:
        print(f"Cheapest: {cheapest['option']} at £{cheapest['price_gbp']:.2f}")
    print(
        f"Returns: {returns['days_left']} day(s) left, can return unused items: {returns['can_return_unused']}"
    )
    return answer


def main() -> None:
    print("--- Example 1: Customer who needs gear this week ---\n")
    answer_order_query(
        customer_id="cust-00555",
        order_value=120,
        max_lead_days=5,
        days_since_last_delivery=12,
    )

    print("\n--- Example 2: Trail Club member happy to pre-order ---\n")
    answer_order_query(
        customer_id="cust-00666",
        order_value=400,
        max_lead_days=90,
        days_since_last_delivery=45,
        trail_club_member=True,
    )

    # Decorator-created observations are buffered too, so short teaching scripts
    # should flush before exiting.
    langfuse.flush()
    print("\nAll traces sent.")
    print("In Langfuse, expand the agent span to see each tool call.")
    print("Notice that tool spans show execution time and input/output.")


if __name__ == "__main__":
    main()
