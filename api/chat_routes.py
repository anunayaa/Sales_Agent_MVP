"""
Chat API — one endpoint that wires together RAG retrieval, CRM upsert, and
conversation intelligence (entity extraction + lead scoring + summarization).

The frontend is stateless between requests: it sends back whatever
customer_id/conversation_id it was given on the previous response, so this
route (not a server-side session) is the source of truth for "who is this
conversation with." That keeps it trivial to swap the frontend later (a
mobile app just needs to store the same two IDs).
"""
from __future__ import annotations

from flask import Blueprint, jsonify, request

from services import crm_service, rag_service, llm_service
from services.lead_service import LeadSignals, score_lead, save_lead_record, is_repeat_visitor
from services.conversation_intelligence_service import analyze_conversation

bp = Blueprint("chat_api", __name__)


@bp.route("/chat", methods=["POST"])
def send_message():
    data = request.get_json(silent=True) or {}

    phone = (data.get("phone") or "").strip()
    message = (data.get("message") or "").strip()
    if not phone:
        return jsonify({"error": "phone is required"}), 400
    if not message:
        return jsonify({"error": "message is required"}), 400

    name = (data.get("name") or "").strip() or None
    email = (data.get("email") or "").strip() or None
    budget = data.get("budget")
    budget = float(budget) if budget not in (None, "") else None
    conversation_id = data.get("conversation_id")

    customer_id = crm_service.upsert_customer(phone=phone, name=name, email=email, budget=budget)

    if not conversation_id:
        conversation_id = crm_service.start_conversation(customer_id)

    history = crm_service.get_messages(conversation_id)
    crm_service.add_message(conversation_id, "user", message)
    history.append({"role": "user", "content": message})

    try:
        result = rag_service.answer_customer_question(message, history)
    except (llm_service.LLMConfigError, llm_service.LLMRequestError) as e:
        return jsonify({"error": str(e)}), 502

    answer = result["answer"]
    crm_service.add_message(conversation_id, "assistant", answer)
    crm_service.log_enquiry(customer_id, None, message)
    history.append({"role": "assistant", "content": answer})

    # Best-effort: extract CRM fields / lead signals / summary from the
    # conversation. Never let a failure here break the chat reply itself.
    try:
        insights = analyze_conversation(history)
    except Exception:
        insights = None

    if insights:
        crm_service.upsert_customer(
            phone=phone, name=insights.name, email=insights.email,
            budget=insights.budget, interested_product=insights.interested_product,
            conversation_summary=insights.summary or None,
        )
        customer = crm_service.get_customer_by_id(customer_id)
        signals = LeadSignals(
            budget=customer.budget, urgency=insights.urgency,
            quotation_requested=insights.quotation_requested,
            repeat_visitor=is_repeat_visitor(customer_id),
        )
        lead_result = score_lead(signals)
        crm_service.update_lead_status(customer_id, lead_result.status, lead_result.score)
        save_lead_record(customer_id, lead_result)

    customer = crm_service.get_customer_by_id(customer_id)

    return jsonify({
        "answer": answer,
        "retrieved": [
            {"name": h["metadata"]["name"], "category": h["metadata"]["category"], "price": h["metadata"]["price"]}
            for h in result["retrieved"]
        ],
        "customer_id": customer_id,
        "conversation_id": conversation_id,
        "customer": customer.as_dict() if customer else None,
    })
