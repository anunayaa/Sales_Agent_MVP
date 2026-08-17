"""
Quotation API — takes a customer + line items, computes totals, generates a
PDF (ReportLab), persists the record, and serves the file back for download.
"""
from __future__ import annotations

import os

from flask import Blueprint, jsonify, request, send_file

from services import product_service, quotation_service

bp = Blueprint("quotation_api", __name__)


@bp.route("", methods=["POST"])
def create_quotation():
    data = request.get_json(silent=True) or {}
    customer_id = data.get("customer_id")
    items_in = data.get("items") or []
    discount = float(data.get("discount") or 0)
    tax = data.get("tax")
    tax = float(tax) if tax is not None else None

    if not customer_id:
        return jsonify({"error": "customer_id is required"}), 400
    if not items_in:
        return jsonify({"error": "at least one item is required"}), 400

    items: list[quotation_service.QuoteItem] = []
    for entry in items_in:
        product = product_service.get_product_by_id(entry.get("product_id"))
        if not product:
            return jsonify({"error": f"unknown product_id {entry.get('product_id')}"}), 400
        qty = int(entry.get("qty") or 1)
        items.append(quotation_service.QuoteItem(
            product_id=product.id, name=product.name, qty=qty, price=product.price,
        ))

    totals = quotation_service.calculate_totals(items, discount, tax)
    pdf_path = quotation_service.generate_quotation_pdf(customer_id, items, totals)
    quote_id = quotation_service.save_quotation_record(customer_id, items, totals, pdf_path)

    return jsonify({
        "id": quote_id,
        "subtotal": totals.subtotal,
        "discount": totals.discount,
        "tax": totals.tax,
        "total": totals.total,
        "pdf_url": f"/api/quotations/{quote_id}/pdf",
    }), 201


@bp.route("/<int:quote_id>/pdf", methods=["GET"])
def download_quotation_pdf(quote_id: int):
    from database.db import get_connection

    with get_connection() as conn:
        row = conn.execute("SELECT pdf_path FROM quotations WHERE id = ?", (quote_id,)).fetchone()

    if not row or not row["pdf_path"] or not os.path.exists(row["pdf_path"]):
        return jsonify({"error": "quotation PDF not found"}), 404

    return send_file(row["pdf_path"], as_attachment=True, download_name=os.path.basename(row["pdf_path"]))
