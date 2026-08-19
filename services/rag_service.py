"""
RAG orchestration: Customer Question -> Retriever (keyword search) -> Relevant
Products -> LLM -> Final Response.

This module enforces the "never answer without retrieval" rule from the
spec — it is the single entry point the chat UI should call. Retrieval is
implemented in services/search_service.py; swap that module's implementation
(e.g. for a real vector store) without touching this file if the catalog
grows large enough to need it.
"""
from __future__ import annotations

from prompts.chat_prompts import (
    SYSTEM_PROMPT, RAG_ANSWER_TEMPLATE, build_context_block, format_known_details,
)
from services import llm_service
from services.search_service import search_products


def _format_history(chat_history: list[dict]) -> str:
    if not chat_history:
        return "(no previous messages)"
    lines = []
    for turn in chat_history[-6:]:  # keep recent context only
        speaker = "Customer" if turn["role"] == "user" else "Sales Assistant"
        lines.append(f"{speaker}: {turn['content']}")
    return "\n".join(lines)


def answer_customer_question(
    question: str,
    chat_history: list[dict] | None = None,
    top_k: int = 3,
    customer=None,
) -> dict:
    """Returns {'answer': str, 'retrieved': list[dict]} so the caller can log/display sources.

    customer: services.crm_service.Customer or None. Passing it lets the LLM
    see what's already known (so it stops asking for details it already has)
    and lets retrieval favor products within the customer's stated budget.
    """
    max_price = customer.budget if customer and customer.budget else None

    # Build contextual text from recent conversation turns & known customer interests
    context_parts = []
    if customer and customer.interested_product:
        context_parts.append(customer.interested_product)
    for turn in (chat_history or [])[-4:]:
        context_parts.append(turn.get("content", ""))
    context_text = " ".join(context_parts) if context_parts else None

    retrieved = search_products(
        question, top_k=top_k, max_price=max_price, context_text=context_text
    )
    context = build_context_block(retrieved)
    history_text = _format_history(chat_history or [])
    known_details = format_known_details(customer)

    user_prompt = RAG_ANSWER_TEMPLATE.format(
        known_details=known_details, context=context, history=history_text, question=question,
    )
    answer = llm_service.generate_simple(SYSTEM_PROMPT, user_prompt)

    return {"answer": answer, "retrieved": retrieved}