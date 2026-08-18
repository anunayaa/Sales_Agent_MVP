"""
Rule-based lead scoring — deliberately NOT machine learning, per the project spec.
Score inputs are simple booleans/values the caller supplies; the rules and weights
live in one place so they're easy to tune without touching CRM or UI code.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from config import settings
from database.db import get_connection


@dataclass
class LeadSignals:
    budget: float | None = None
    urgency: bool = False              # customer expressed urgency ("need it this week" etc.)
    quotation_requested: bool = False
    repeat_visitor: bool = False       # customer has prior conversations


@dataclass
class LeadResult:
    score: int
    status: str  # Hot / Warm / Cold
    reasons: list[str] = field(default_factory=list)


BUDGET_THRESHOLD = 20000  # ₹20,000 per spec example


def score_lead(signals: LeadSignals) -> LeadResult:
    score = 0
    reasons = []

    if signals.budget is not None and signals.budget > BUDGET_THRESHOLD:
        score += 30
        reasons.append(f"Budget > {settings.currency_symbol}{BUDGET_THRESHOLD:,.0f} (+30)")

    if signals.urgency:
        score += 40
        reasons.append("Expressed urgency (+40)")

    if signals.quotation_requested:
        score += 20
        reasons.append("Requested a quotation (+20)")

    if signals.repeat_visitor:
        score += 10
        reasons.append("Repeat visitor (+10)")

    if score >= settings.lead_hot_threshold:
        status = "Hot"
    elif score >= settings.lead_warm_threshold:
        status = "Warm"
    else:
        status = "Cold"

    return LeadResult(score=score, status=status, reasons=reasons)


def is_repeat_visitor(customer_id: int) -> bool:
    with get_connection() as conn:
        count = conn.execute(
            "SELECT COUNT(*) AS c FROM conversations WHERE customer_id = ?", (customer_id,)
        ).fetchone()["c"]
    return count > 1


def save_lead_record(customer_id: int, result: LeadResult) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO leads (customer_id, score, status, reason) VALUES (?, ?, ?, ?)",
            (customer_id, result.score, result.status, "; ".join(result.reasons)),
        )
