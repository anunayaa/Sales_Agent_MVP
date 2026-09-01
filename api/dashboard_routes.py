"""
Dashboard API — read-only aggregate stats plus the follow-up-suggestion action.
All routes are pure JSON; the frontend renders them into cards/charts.
"""
from __future__ import annotations

from flask import Blueprint, jsonify

from database.db import get_connection
from services import crm_service, followup_service, llm_service

bp = Blueprint("dashboard_api", __name__)


def _scalar(query: str) -> int:
    with get_connection() as conn:
        return conn.execute(query).fetchone()[0]


@bp.route("/stats", methods=["GET"])
def stats():
    customers = crm_service.get_all_customers()
    hot = sum(1 for c in customers if c.lead_status == "Hot")
    warm = sum(1 for c in customers if c.lead_status == "Warm")
    cold = sum(1 for c in customers if c.lead_status == "Cold")
    converted = sum(1 for c in customers if c.lead_status == "Converted")
    return jsonify({
        "total_customers": len(customers),
        "total_enquiries": _scalar("SELECT COUNT(*) FROM enquiries"),
        "hot_leads": hot,
        "warm_leads": warm,
        "cold_leads": cold,
        "converted_leads": converted,
    })


@bp.route("/popular-products", methods=["GET"])
def popular_products():
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT p.name, COUNT(*) AS enquiry_count
               FROM enquiries e JOIN products p ON p.id = e.product_id
               GROUP BY p.name ORDER BY enquiry_count DESC LIMIT 10"""
        ).fetchall()
    return jsonify([dict(r) for r in rows])


@bp.route("/recent-conversations", methods=["GET"])
def recent_conversations():
    return jsonify(crm_service.get_recent_conversations(limit=10))


@bp.route("/followups", methods=["POST"])
def generate_followups():
    """Generates AI-drafted follow-up messages for inactive customers.
    This is a POST (not GET) because it triggers LLM calls — a deliberate
    action, not a free read."""
    try:
        suggestions = followup_service.get_followup_suggestions()
    except (llm_service.LLMConfigError, llm_service.LLMRequestError) as e:
        return jsonify({"error": str(e)}), 502
    return jsonify(suggestions)