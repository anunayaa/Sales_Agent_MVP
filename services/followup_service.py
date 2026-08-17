"""
Follow-up recommendation engine. Per spec: no email/WhatsApp automation —
this only generates suggested messages for a human to review and send,
displayed in the CRM dashboard.
"""
from __future__ import annotations

from datetime import datetime

from database.db import get_connection
from prompts.followup_prompts import FOLLOWUP_SYSTEM_PROMPT, FOLLOWUP_USER_TEMPLATE
from services import llm_service

INACTIVITY_DAYS_THRESHOLD = 3


def get_inactive_customers(days: int = INACTIVITY_DAYS_THRESHOLD) -> list[dict]:
    """Customers whose most recent conversation activity is older than `days`."""
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT cu.id, cu.name, cu.phone, cu.interested_product, cu.lead_status,
                      cu.conversation_summary, MAX(c.last_active_at) AS last_active
               FROM customers cu
               JOIN conversations c ON c.customer_id = cu.id
               GROUP BY cu.id
               HAVING julianday('now') - julianday(last_active) >= ?""",
            (days,),
        ).fetchall()
    return [dict(r) for r in rows]


def generate_followup_message(customer: dict) -> str:
    last_active = datetime.fromisoformat(customer["last_active"].split(".")[0])
    days_inactive = (datetime.now() - last_active).days

    prompt = FOLLOWUP_USER_TEMPLATE.format(
        name=customer["name"] or "the customer",
        product=customer["interested_product"] or "our products",
        lead_status=customer["lead_status"],
        summary=customer["conversation_summary"] or "No summary available.",
        days_inactive=days_inactive,
    )
    return llm_service.generate_simple(FOLLOWUP_SYSTEM_PROMPT, prompt)


def get_followup_suggestions(days: int = INACTIVITY_DAYS_THRESHOLD) -> list[dict]:
    """Returns inactive customers enriched with a suggested follow-up message."""
    suggestions = []
    for customer in get_inactive_customers(days):
        message = generate_followup_message(customer)
        suggestions.append({**customer, "suggested_message": message})
    return suggestions
