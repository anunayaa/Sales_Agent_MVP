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
from services.search_service import NAME_MATCH_BONUS, has_suggestion_intent
from services.validation import normalize_phone, PhoneValidationError

bp = Blueprint("chat_api", __name__)


@bp.route("/chat", methods=["POST"])
def send_message():
    data = request.get_json(silent=True) or {}

    message = (data.get("message") or "").strip()
    if not message:
        return jsonify({"error": "message is required"}), 400

    try:
        phone = normalize_phone(data.get("phone") or "")
    except PhoneValidationError as e:
        return jsonify({"error": str(e)}), 400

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

    # Product cards: driven ONLY by what the customer asked for — never by
    # scanning the assistant's answer text for product names. Previously a
    # card was attached whenever any product name literally appeared in the
    # LLM's reply, which was true for almost every response (routine detail
    # answers mention the product name naturally) and meant clicking a card
    # to "tell me more" re-attached that exact same card to its own answer.
    # Now:
    #   - a browsing/recommendation ask ("show me your options", "what do
    #     you have") shows whatever was retrieved for it, and
    #   - a message that explicitly names a specific product only gets a
    #     card if that product hasn't already been shown in this
    #     conversation — so asking follow-up questions about something
    #     already on screen (including the "tell me more" message a card
    #     click itself sends) doesn't redundantly re-show its card.
    # Anything else (routine follow-ups with no browsing intent and no new
    # product named) gets no cards at all.
    already_shown = crm_service.get_shown_product_ids(conversation_id)
    explicit_hits = [h for h in result["retrieved"] if h["score"] >= NAME_MATCH_BONUS]
    is_suggestion = has_suggestion_intent(message)

    candidate_cards: list[dict] = []
    seen_ids = set()

    def _add_card(pid, name, category, price):
        if pid not in seen_ids:
            seen_ids.add(pid)
            candidate_cards.append({
                "product_id": pid, "name": name, "category": category, "price": price,
            })

    if is_suggestion:
        # Customer asked to browse/compare/get recommendations — show what
        # was retrieved for that ask, even if some of it was shown earlier
        # (they asked to see it again).
        for h in result["retrieved"]:
            m = h["metadata"]
            _add_card(m["product_id"], m["name"], m["category"], m["price"])
    else:
        # Not a browsing ask — only introduce a card for a product the
        # customer explicitly named, and only the first time.
        for h in explicit_hits:
            pid = h["metadata"]["product_id"]
            if pid not in already_shown:
                m = h["metadata"]
                _add_card(pid, m["name"], m["category"], m["price"])

    final_cards = candidate_cards[:4]

    if final_cards:
        crm_service.mark_products_shown(conversation_id, [c["product_id"] for c in final_cards])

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
        # A "Converted" customer has already completed a booking/purchase —
        # don't let a routine chat message re-run Hot/Warm/Cold scoring and
        # knock them back out of "Converted". (Someone starting a fresh
        # purchase later is a product decision worth its own explicit flow,
        # not something that should happen implicitly on the next message.)
        if customer.lead_status != "Converted":
            repeated_product_interest = (
                top_product_id is not None
                and crm_service.count_enquiries_for_product(customer_id, top_product_id) >= 2
            )
            signals = LeadSignals(
                budget=customer.budget, urgency=insights.urgency,
                quotation_requested=insights.quotation_requested,
                repeat_visitor=is_repeat_visitor(customer_id),
                purchase_intent=insights.purchase_intent,
                repeated_product_interest=repeated_product_interest,
            )
            lead_result = score_lead(signals)
            crm_service.update_lead_status(customer_id, lead_result.status, lead_result.score)
            save_lead_record(customer_id, lead_result)

    customer = crm_service.get_customer_by_id(customer_id)

    return jsonify({
        "answer": answer,
        "retrieved": [
            {"name": c["name"], "category": c["category"], "price": c["price"]}
            for c in final_cards
        ],
        "customer_id": customer_id,
        "conversation_id": conversation_id,
        "customer": customer.as_dict() if customer else None,
    })