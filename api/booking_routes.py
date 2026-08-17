"""Booking API — appointments, deliveries, installations."""
from __future__ import annotations

from flask import Blueprint, jsonify, request

from services import booking_service

bp = Blueprint("booking_api", __name__)


@bp.route("", methods=["GET"])
def list_bookings():
    return jsonify(booking_service.get_all_bookings())


@bp.route("", methods=["POST"])
def create_booking():
    data = request.get_json(silent=True) or {}
    customer_id = data.get("customer_id")
    booking_type = data.get("booking_type")
    scheduled_date = data.get("scheduled_date")
    notes = data.get("notes") or ""

    if not customer_id or not booking_type or not scheduled_date:
        return jsonify({"error": "customer_id, booking_type, and scheduled_date are required"}), 400

    try:
        booking_id = booking_service.create_booking(customer_id, booking_type, scheduled_date, notes)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    return jsonify({"id": booking_id}), 201


@bp.route("/types", methods=["GET"])
def booking_types():
    return jsonify(booking_service.BOOKING_TYPES)


@bp.route("/<int:booking_id>", methods=["PATCH"])
def update_booking(booking_id: int):
    data = request.get_json(silent=True) or {}
    status = data.get("status")
    if status not in ("Scheduled", "Completed", "Cancelled"):
        return jsonify({"error": "status must be one of Scheduled, Completed, Cancelled"}), 400
    booking_service.update_booking_status(booking_id, status)
    return jsonify({"id": booking_id, "status": status})
