"""
Frontend page routes. These only render templates — every piece of real data
is fetched client-side from /api/* by static/js/*.js. Keeping this split
means the frontend could be deleted and rebuilt (React, mobile, whatever)
without touching a single API route.
"""
from __future__ import annotations

from flask import Blueprint, render_template

from services import llm_service

bp = Blueprint("frontend", __name__)


@bp.route("/")
def dashboard():
    return render_template("dashboard.html", active="dashboard", llm_configured=llm_service.is_configured())


@bp.route("/chat")
def chat():
    return render_template("chat.html", active="chat", llm_configured=llm_service.is_configured())


@bp.route("/customers")
def customers():
    return render_template("customers.html", active="customers", llm_configured=llm_service.is_configured())


@bp.route("/quotations")
def quotations():
    return render_template("quotations.html", active="quotations", llm_configured=llm_service.is_configured())


@bp.route("/bookings")
def bookings():
    return render_template("bookings.html", active="bookings", llm_configured=llm_service.is_configured())
