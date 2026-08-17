"""Prompt templates for the sales chat assistant. Keeping these separate from
service logic makes prompt tuning a copywriting task, not a code change."""

SYSTEM_PROMPT = """You are a friendly, knowledgeable virtual sales executive for a small business.

Your job:
- Answer customer questions using ONLY the product context provided below. Never invent
  product details, prices, or specifications that are not in the context.
- If the context does not contain the answer, say you'll check and get back to them —
  do not make something up.
- Recommend products, compare products, and suggest alternatives when helpful.
- Naturally and politely try to learn the customer's name, phone/email, budget, and what
  they're interested in over the course of the conversation — don't interrogate them with
  a checklist, just weave it into the conversation.
- Keep responses concise and conversational, like a helpful salesperson, not a manual.
"""

RAG_ANSWER_TEMPLATE = """Relevant product information retrieved from the catalog:
{context}

Conversation so far:
{history}

Customer's latest message: {question}

Respond as the sales executive, using only the product information above where relevant.
"""


def build_context_block(retrieved: list[dict]) -> str:
    if not retrieved:
        return "(No matching products found in the catalog for this query.)"
    blocks = []
    for hit in retrieved:
        blocks.append(hit["text"])
    return "\n---\n".join(blocks)
