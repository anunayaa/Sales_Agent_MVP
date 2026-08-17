"""Customer (CRM) API — browse, search, and inspect individual records."""
from __future__ import annotations

from flask import Blueprint, jsonify, request

from services import crm_service, booking_service, quotation_service

bp = Blueprint("customer_api", __name__)


@bp.route("", methods=["GET"])
def list_customers():
    search = (request.args.get("search") or "").strip().lower()
    customers = crm_service.get_all_customers()
    if search:
        customers = [
            c for c in customers
            if search in (c.name or "").lower() or search in (c.phone or "")
        ]
    return jsonify([c.as_dict() for c in customers])


@bp.route("/<int:customer_id>", methods=["GET"])
def get_customer(customer_id: int):
    customer = crm_service.get_customer_by_id(customer_id)
    if not customer:
        return jsonify({"error": "not found"}), 404
    return jsonify(customer.as_dict())


@bp.route("/<int:customer_id>/bookings", methods=["GET"])
def get_customer_bookings(customer_id: int):
    return jsonify(booking_service.get_bookings_for_customer(customer_id))


@bp.route("/<int:customer_id>/quotations", methods=["GET"])
def get_customer_quotations(customer_id: int):
    return jsonify(quotation_service.get_quotations_for_customer(customer_id))
