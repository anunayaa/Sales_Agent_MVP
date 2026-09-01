"""
Conversation intelligence: a single LLM call per exchange that extracts CRM
fields (name/email/phone/budget/interested product), infers lead-qualification
signals (urgency, quotation requested), and produces a running summary.

Combining these into one JSON-mode call (instead of three separate LLM calls)
keeps latency and API cost down while still giving the chat page everything
it needs to keep the CRM record and lead score current automatically.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from prompts.extraction_prompts import (
    EXTRACTION_SYSTEM_PROMPT,
    EXTRACTION_USER_TEMPLATE,
    format_conversation,
)
from services import llm_service


@dataclass
class ConversationInsights:
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    budget: float | None = None
    interested_product: str | None = None
    urgency: bool = False
    quotation_requested: bool = False
    purchase_intent: bool = False
    summary: str = ""


def _safe_float(value) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def analyze_conversation(messages: list[dict]) -> ConversationInsights:
    """Returns best-effort insights. On any LLM/parsing failure, returns empty
    insights rather than raising — this call should never break the chat flow."""
    if not messages:
        return ConversationInsights()

    user_prompt = EXTRACTION_USER_TEMPLATE.format(conversation=format_conversation(messages))

    try:
        raw = llm_service.generate_json(EXTRACTION_SYSTEM_PROMPT, user_prompt)
        data = json.loads(raw)
    except Exception:
        # Missing API key, malformed JSON, network error, etc. — degrade gracefully.
        return ConversationInsights()

    return ConversationInsights(
        name=data.get("name") or None,
        email=data.get("email") or None,
        phone=data.get("phone") or None,
        budget=_safe_float(data.get("budget")),
        interested_product=data.get("interested_product") or None,
        urgency=bool(data.get("urgency", False)),
        quotation_requested=bool(data.get("quotation_requested", False)),
        purchase_intent=bool(data.get("purchase_intent", False)),
        summary=data.get("summary") or "",
    )
