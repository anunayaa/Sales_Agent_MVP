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
  "summary": string                    // 1-2 sentence summary of the conversation so far
}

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
