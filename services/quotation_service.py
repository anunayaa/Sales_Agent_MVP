"""
Quotation calculation + PDF generation.
Keeps money math (subtotal/discount/tax/total) separate from PDF rendering so
either can change independently (e.g. swap ReportLab for WeasyPrint later).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

from config import settings
from database.db import get_connection


@dataclass
class QuoteItem:
    product_id: int
    name: str
    qty: int
    price: float

    @property
    def line_total(self) -> float:
        return self.qty * self.price


@dataclass
class QuoteTotals:
    subtotal: float
    discount: float
    tax: float
    total: float


def calculate_totals(items: list[QuoteItem], discount_percent: float = 0.0,
                      tax_percent: float | None = None) -> QuoteTotals:
    tax_percent = settings.default_tax_percent if tax_percent is None else tax_percent
    subtotal = sum(i.line_total for i in items)
    discount = subtotal * (discount_percent / 100)
    taxable = subtotal - discount
    tax = taxable * (tax_percent / 100)
    total = taxable + tax
    return QuoteTotals(subtotal=subtotal, discount=discount, tax=tax, total=total)


def _customer_name_and_phone(customer_id: int) -> tuple[str, str]:
    with get_connection() as conn:
        r = conn.execute("SELECT name, phone FROM customers WHERE id = ?", (customer_id,)).fetchone()
    return (r["name"] or "Customer", r["phone"] or "") if r else ("Customer", "")


def generate_quotation_pdf(customer_id: int, items: list[QuoteItem], totals: QuoteTotals) -> str:
    Path(settings.reports_dir).mkdir(parents=True, exist_ok=True)
    name, phone = _customer_name_and_phone(customer_id)
    safe_name = "".join(c for c in name if c.isalnum()) or "customer"
    filename = f"{settings.reports_dir}/quotation_{customer_id}_{safe_name}.pdf"

    doc = SimpleDocTemplate(filename, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph("Sales Quotation", styles["Title"]),
        Spacer(1, 6 * mm),
        Paragraph(f"Customer: {name}", styles["Normal"]),
        Paragraph(f"Phone: {phone}", styles["Normal"]),
        Spacer(1, 6 * mm),
    ]

    table_data = [["Product", "Qty", "Unit Price", "Line Total"]]
    for item in items:
        table_data.append([
            item.name, str(item.qty),
            f"{settings.currency_symbol}{item.price:,.2f}",
            f"{settings.currency_symbol}{item.line_total:,.2f}",
        ])

    table = Table(table_data, colWidths=[70 * mm, 20 * mm, 35 * mm, 35 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 8 * mm))

    summary_data = [
        ["Subtotal", f"{settings.currency_symbol}{totals.subtotal:,.2f}"],
        ["Discount", f"-{settings.currency_symbol}{totals.discount:,.2f}"],
        ["Tax", f"{settings.currency_symbol}{totals.tax:,.2f}"],
        ["Total", f"{settings.currency_symbol}{totals.total:,.2f}"],
    ]
    summary_table = Table(summary_data, colWidths=[125 * mm, 35 * mm])
    summary_table.setStyle(TableStyle([
        ("FONTNAME", (0, 3), (-1, 3), "Helvetica-Bold"),
        ("LINEABOVE", (0, 3), (-1, 3), 1, colors.black),
    ]))
    elements.append(summary_table)

    doc.build(elements)
    return filename


def save_quotation_record(customer_id: int, items: list[QuoteItem], totals: QuoteTotals, pdf_path: str) -> int:
    items_json = json.dumps([item.__dict__ for item in items])
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO quotations (customer_id, items_json, subtotal, discount, tax, total, pdf_path)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (customer_id, items_json, totals.subtotal, totals.discount, totals.tax, totals.total, pdf_path),
        )
        return cur.lastrowid


def get_quotations_for_customer(customer_id: int) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM quotations WHERE customer_id = ? ORDER BY created_at DESC", (customer_id,)
        ).fetchall()
    return [dict(r) for r in rows]
