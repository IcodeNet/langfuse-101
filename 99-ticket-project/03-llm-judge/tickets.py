"""Multiple Northwind Outfitters support tickets with expected outputs — the dataset seed data.

In lesson 01 we had one hardcoded ticket.  Now we have several, covering
different Northwind support categories so the dataset exercises the classifier
across realistic cases.  Each ticket carries an expected_category used by
evaluators in lesson 03+.
"""

TICKETS: list[dict] = [
    {
        "id": "TKT-001",
        "subject": "Return received — refund not in store credit balance",
        "body": (
            "Hi, Northwind's Leeds warehouse confirmed my returned tent three days ago "
            "but the £280 refund has not appeared in my Northwind store credit balance yet. "
            "I need to reorder before the current sale price ends. "
            "Could you confirm when the refund will arrive?"
        ),
        "priority": "high",
        "channel": "email",
        "expected_category": "account",
    },
    {
        "id": "TKT-002",
        "subject": "Northwind dashboard showing incorrect order total",
        "body": (
            "The dashboard is showing my open orders as £950 but I placed a further "
            "£200 pre-order for a sleeping bag yesterday. The new order does not appear "
            "in the summary or the individual order view. Is this a display bug?"
        ),
        "priority": "medium",
        "channel": "chat",
        "expected_category": "technical",
    },
    {
        "id": "TKT-003",
        "subject": "Pre-order not dispatched after 90 days",
        "body": (
            "I placed a 90-day pre-order for a winter jacket on 11 April. "
            "Today is 14 July — that is 94 days — but the order still shows as awaiting stock. "
            "Please confirm the exact dispatch date and whether there is a delay."
        ),
        "priority": "high",
        "channel": "email",
        "expected_category": "account",
    },
    {
        "id": "TKT-004",
        "subject": "Query about a delivery charge on a Standard Delivery order",
        "body": (
            "I was charged £4.95 delivery on my Standard Delivery order last week but the site "
            "says delivery is free over £50 and my basket was £62. Is the £4.95 a separate "
            "parcel fee? Could you explain how this deduction works and confirm the amount is correct?"
        ),
        "priority": "low",
        "channel": "email",
        "expected_category": "billing",
    },
    {
        "id": "TKT-005",
        "subject": "Trail Club points transfer not reflected after two weeks",
        "body": (
            "I merged my old Trail Club account into my new one two weeks ago. "
            "The transfer reference is TC-TR-20240702. The 2,000 points have not appeared in "
            "my Northwind Trail Club account. Support confirmed the merge was sent. "
            "Please investigate urgently as some of the points expire at the end of the month."
        ),
        "priority": "medium",
        "channel": "email",
        "expected_category": "account",
    },
]
