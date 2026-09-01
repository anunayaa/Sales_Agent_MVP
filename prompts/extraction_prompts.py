"""Prompt template for the combined conversation-intelligence extraction call."""

EXTRACTION_SYSTEM_PROMPT = """You analyze a sales conversation between a customer and a virtual
sales assistant. Read the conversation and extract structured information.

Respond with ONLY a JSON object (no markdown, no commentary) with exactly these keys:

{
  "name": string or null,              // customer's name, only if explicitly stated
  "email": string or null,             // only if explicitly stated
  "phone": string or null,             // only if explicitly stated in the message text
  "budget": number or null,            // numeric budget in rupees, only if explicitly stated
  "interested_product": string or null,// product name/category they seem interested in, or null
  "urgency": boolean,                  // true if customer expresses time pressure / needs it soon
  "quotation_requested": boolean,      // true if customer asked for a price/quote/quotation
  "purchase_intent": boolean,          // true if the customer is ready to buy — see below
  "summary": string                    // 1-2 sentence summary of the conversation so far
}

"purchase_intent" is a strong buying signal, distinct from just asking about price. Set it true
when the customer:
- explicitly says they want to buy / take / go ahead with a specific product ("I'll take it",
  "let's go with this one", "book it for me"), OR
- asks how to actually complete the purchase — checkout, payment, order steps, or how/when it
  can be delivered or installed ("how do I place the order", "when can this be delivered",
  "how do we proceed from here").
Just asking about price, specs, or comparing options is NOT purchase intent on its own — only
set this true when the customer has moved from evaluating to actually committing or asking for
next steps to close the sale.

Rules:
- Never invent values. If a field was not mentioned, use null (or false for booleans).
- "budget" must be a plain number (e.g. 50000), not a string, not a range.
- Keep "summary" factual and short.
"""

EXTRACTION_USER_TEMPLATE = """Conversation so far:
{conversation}
"""


def format_conversation(messages: list[dict]) -> str:
    lines = []
    for turn in messages:
        speaker = "Customer" if turn["role"] == "user" else "Assistant"
        lines.append(f"{speaker}: {turn['content']}")
    return "\n".join(lines) if lines else "(no messages yet)"
