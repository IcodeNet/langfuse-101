"""A single hardcoded support ticket — the pipeline's input fixture."""

# This is the one ticket we'll process in lesson 01.
# In lesson 02 we'll replace this with a Langfuse dataset of multiple tickets.
TICKET: dict = {
    "id": "TKT-20240712-001",
    "customer": "Sarah Mitchell",
    "subject": "Return received — refund not back in store credit balance",
    "body": (
        "Hi, Northwind's Leeds warehouse received my returned tent "
        "yesterday (11 July 2024) but the refund hasn't appeared in my Northwind "
        "store credit balance yet. The order was £450. "
        "I need to reorder a different size today to avoid missing the "
        "current sale. Please can you confirm when the refund will arrive "
        "and whether I'm still eligible for the 15% Trail Club discount?"
    ),
    "priority": "high",
    "channel": "email",
}
