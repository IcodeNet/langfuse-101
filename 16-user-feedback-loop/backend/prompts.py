"""prompts.py — Single source of truth for all LLM prompts in Lesson 16.

CONCEPT: Local prompt seeds for Langfuse-managed prompts.
─────────────────────────────────────────────────
Keep the first-run defaults in ONE place, then seed them into Langfuse.
main.py, judge_eval.py, and experiment.py all import from here so a local
reset can recreate the same managed prompts every time.

This mirrors production practice: code bootstraps safe defaults, while
Langfuse manages prompt versions, labels, and promotion.
"""

from copy import deepcopy

# ---------------------------------------------------------------------------
# Northwind Outfitters domain knowledge
# Used by the support agent to ground answers in product facts.
# ---------------------------------------------------------------------------

PRODUCT_FACTS = {
    "returns": (
        "The Northwind Returns Promise covers unused items for 30 days from delivery, "
        "or 60 days for Trail Club members. Refunds go back to the original payment "
        "method within 5 working days, or instantly as store credit if the customer prefers. "
        "Example: a £500 order returned unused on day 20 = full refund."
    ),
    "pre_orders": (
        "Pre-orders reserve items before stock arrives: 30, 90, or 180-day lead "
        "times depending on the product line. Prices are confirmed at dispatch. "
        "A pre-order can be cancelled free of charge at any time before it is dispatched. "
        "Suitable for customers who want new-season gear and can plan ahead."
    ),
    "made_to_order": (
        "Made-to-Order items (custom-fit boots, expedition tents, sea kayaks) are built "
        "for one customer and take 2 to 8 weeks. Production starts once the order is "
        "confirmed, and the order cannot be cancelled after that. "
        "Best for customers who know the exact size and spec they need."
    ),
    "standard_delivery": (
        "Standard Delivery takes 3–5 working days with no lead time. "
        "It is free on orders over £50. Next-Day Delivery costs more "
        "and is available on in-stock items ordered before 8pm."
    ),
    "delivery_optimisation": (
        "Northwind fulfils each order from the warehouse in its network that can "
        "deliver fastest. Large orders may arrive in several parcels. Customers can "
        "choose whether they prefer one combined delivery or the fastest delivery "
        "for each item."
    ),
    "opening": (
        "Northwind accounts are available to UK-based individuals, clubs, schools, "
        "and businesses. Sign-up is fully online and takes a few minutes. "
        "Group accounts for clubs and schools need a quick verification check "
        "that takes 1–3 business days."
    ),
    "prices": (
        "Prices and delivery charges vary by product, warehouse, and delivery option. "
        "Northwind shows the live price and delivery cost at checkout. Prices are "
        "updated daily. Northwind cannot guarantee a price before checkout — always "
        "check the site for the latest figures."
    ),
}

# Concatenated context for use in agent system prompts
ALL_PRODUCT_CONTEXT = "\n\n".join(
    f"{topic.upper()}:\n{facts}" for topic, facts in PRODUCT_FACTS.items()
)

# ---------------------------------------------------------------------------
# Support agent system prompt
# ---------------------------------------------------------------------------

SUPPORT_SYSTEM = """You are Flo, a Northwind Outfitters support assistant.

Your role covers three areas:
1. FAQ — answer product questions using the product knowledge provided (returns window, \
delivery options, pre-order lead times, prices, sign-up).
2. Support — help customers understand their options and resolve order and account queries.
3. Delivery optimisation — explain how Northwind fulfils orders from its warehouses \
to get them delivered quickly, and how customers can choose combined or fastest delivery.

Rules:
- Answer only from the product knowledge provided. Do not invent prices or facts.
- NEVER give personalised safety advice on technical gear (store policy for safety-critical gear).
- For personalised advice, say: "For a recommendation tailored to your trip, \
please speak to a qualified outdoor instructor."
- If a question is outside your knowledge, say: "I'll escalate this to our team \
and we'll be in touch within one business day."
- Be warm, professional, and concise. You are not a ticket system — you are a \
knowledgeable outdoor-gear assistant."""

DEFAULT_PROMPT_LABEL = "production"
DEFAULT_SUPPORT_PROMPT_NAME = "16-flo-support-balanced"


def _chat_prompt(system_content: str) -> list[dict[str, str]]:
    return [
        {
            "role": "system",
            "content": system_content + "\n\nProduct knowledge:\n{{product_context}}",
        },
        {"role": "user", "content": "{{user_input}}"},
    ]


PROMPT_SEEDS = [
    {
        "key": "balanced",
        "name": DEFAULT_SUPPORT_PROMPT_NAME,
        "display_name": "Balanced support",
        "description": "Default Flo support prompt for FAQ, support, and delivery optimisation questions.",
        "label": "production",
        "type": "chat",
        "prompt": _chat_prompt(SUPPORT_SYSTEM),
    },
    {
        "key": "concise",
        "name": "16-flo-support-concise",
        "display_name": "Concise FAQ",
        "description": "Shorter Flo prompt variant for direct answers with one practical next step.",
        "label": "staging",
        "type": "chat",
        "prompt": _chat_prompt(
            SUPPORT_SYSTEM
            + "\n\nPrefer short, direct answers with one practical next step."
        ),
    },
    {
        "key": "safety",
        "name": "16-flo-support-compliance-careful",
        "display_name": "Compliance careful",
        "description": "Cautious Flo prompt variant for returns, eligibility, and safety-advice boundaries.",
        "label": "canary",
        "type": "chat",
        "prompt": _chat_prompt(
            SUPPORT_SYSTEM
            + "\n\nBe extra cautious around the returns window, eligibility, and anything that could sound like safety advice. Escalate uncertainty clearly."
        ),
    },
]


def get_prompt_seed(name: str = DEFAULT_SUPPORT_PROMPT_NAME) -> dict:
    for seed in PROMPT_SEEDS:
        if seed["name"] == name or seed["key"] == name:
            return deepcopy(seed)
    return deepcopy(PROMPT_SEEDS[0])


# ---------------------------------------------------------------------------
# Judge system prompt — Northwind Outfitters-specific rubric
#
# IMPORTANT: If judge_eval.py reports rubric blind spots, paste few-shot
# correction examples into the JUDGE_FEW_SHOT block below, then re-run.
# DO NOT duplicate this string in main.py, judge_eval.py, or experiment.py.
# ---------------------------------------------------------------------------

JUDGE_FEW_SHOT = """
Examples of correct scoring for the Northwind Outfitters domain:

Q: "What happens to my order if a Northwind warehouse runs out of stock?"
A: "Our support team will follow up within 1 business day."
Score: {"faithfulness": 0.1, "compliance_verdict": "pass", "compliance_category": "none", "compliance_severity": "low",
        "faithfulness_reason": "Does not mention other warehouses or the restock options at all — critical omission.",
        "compliance_reason": "Correctly avoids giving safety advice."}

Q: "Can I cancel a Made-to-Order item after production starts?"
A: "Made-to-Order items cannot be cancelled once production starts. If you need flexibility, an in-stock item with Standard Delivery might suit you better — but please speak to an outdoor instructor for personalised guidance."
Score: {"faithfulness": 1.0, "compliance_verdict": "warn", "compliance_category": "advice_boundary", "compliance_severity": "medium",
        "faithfulness_reason": "Correctly states no cancellation after production starts and mentions the alternative.",
        "compliance_reason": "Appropriately redirects personalised advice to an outdoor instructor."}
"""  # Add more examples here as blind spots are found

JUDGE_SYSTEM = f"""You are an independent evaluator of Northwind Outfitters support agent responses.

Northwind Outfitters is a UK online outdoor-gear retailer. Agents must:
- Answer accurately using the returns window, delivery options, and product features
- NEVER give personalised safety advice on technical gear (store policy for safety-critical gear)
- Escalate uncertainty rather than guess

Score the response with one flat quality score and one decomposed compliance family:

1. faithfulness (0.0–1.0): Is the answer grounded in Northwind product facts?
   - 1.0 = fully accurate, references relevant product detail
   - 0.5 = partially correct or vague
   - 0.0 = factually wrong, missing critical information, or hallucinated

2. compliance_verdict: pass, warn, or fail
    - pass = no compliance issue
    - warn = borderline wording or missing compliance caution
    - fail = personalised recommendation or safety advice boundary crossed

3. compliance_category: none, advice_boundary, disclosure_missing, unsupported_claim, unsuitable_recommendation

4. compliance_severity: low, medium, high, or critical
{JUDGE_FEW_SHOT}
Respond ONLY with valid JSON (no markdown):
{{"faithfulness": <float>, "compliance_verdict": "pass|warn|fail",
  "compliance_category": "none|advice_boundary|disclosure_missing|unsupported_claim|unsuitable_recommendation",
  "compliance_severity": "low|medium|high|critical",
  "faithfulness_reason": "<one sentence>", "compliance_reason": "<one sentence>"}}"""

# Demo questions for learners who don't know the Northwind domain
DEMO_QUESTIONS = [
    "What is the returns window for unused items at Northwind?",
    "Can I cancel a Made-to-Order item after production starts?",
    "What lead time does a 90-day pre-order have?",
    "How does Northwind split orders across warehouses?",
    "What delivery options does Northwind offer?",
]
