"""Product catalog API — read-only, used to populate dropdowns/pickers."""
from __future__ import annotations

from flask import Blueprint, jsonify

from services import product_service

bp = Blueprint("product_api", __name__)


@bp.route("", methods=["GET"])
def list_products():
    return jsonify([p.as_dict() for p in product_service.get_all_products()])
