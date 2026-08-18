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
from services.search_service import NAME_MATCH_BONUS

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

    # Fetched before the RAG call (not just at the end) so the prompt can see
    # what's already known about this customer — this is what stops the LLM
    # from re-asking for a name/email/budget already captured via the sidebar,
    # and lets retrieval favor products within their stated budget.
    customer = crm_service.get_customer_by_id(customer_id)

    try:
        result = rag_service.answer_customer_question(message, history, customer=customer)
    except (llm_service.LLMConfigError, llm_service.LLMRequestError) as e:
        return jsonify({"error": str(e)}), 502

    answer = result["answer"]
    crm_service.add_message(conversation_id, "assistant", answer)

    # Tie the enquiry to whichever product retrieval considered most relevant
    # to this message (if any) — this is what powers the dashboard's
    # "Popular Products" chart. Without a product_id here, that chart's
    # query (which INNER JOINs enquiries to products) has nothing to match
    # and stays empty no matter how many questions get asked.
    top_product_id = result["retrieved"][0]["metadata"]["product_id"] if result["retrieved"] else None
    crm_service.log_enquiry(customer_id, top_product_id, message)
    history.append({"role": "assistant", "content": answer})

    # Only surface a product as a suggestion card the first time it comes up
    # in this conversation. The LLM still gets the full retrieved context
    # above to answer follow-up questions about it accurately — we're only
    # trimming which products get re-attached as a "suggestion" card, so the
    # UI stops repeating the same recommendation on every reply.
    #
    # Exception: if the customer explicitly names the product again (score
    # includes the name-match bonus), show the card anyway — that's a
    # deliberate re-mention, not an incidental keyword match, and suppressing
    # it would make the app look unresponsive to a direct request.
    already_shown = crm_service.get_shown_product_ids(conversation_id)
    new_hits = [
        h for h in result["retrieved"]
        if h["metadata"]["product_id"] not in already_shown or h["score"] >= NAME_MATCH_BONUS
    ]
    if new_hits:
        crm_service.mark_products_shown(conversation_id, [h["metadata"]["product_id"] for h in new_hits])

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
            for h in new_hits
        ],
        "customer_id": customer_id,
        "conversation_id": conversation_id,
        "customer": customer.as_dict() if customer else None,
    })