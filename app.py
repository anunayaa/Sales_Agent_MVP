"""
Entry point for the AI Sales & Customer Engagement Agent (Flask edition).

Serves both a REST API (/api/*, JSON) and the frontend (server-rendered
templates + vanilla JS). The API is a complete, self-contained layer — the
frontend is just one consumer of it, so a future React/mobile client can be
built against the same endpoints without any backend changes.
"""
from __future__ import annotations

from flask import Flask

from database.db import init_db
from services.product_service import load_products_from_csv

from api.dashboard_routes import bp as dashboard_api
from api.chat_routes import bp as chat_api
from api.customer_routes import bp as customer_api
from api.product_routes import bp as product_api
from api.quotation_routes import bp as quotation_api
from api.booking_routes import bp as booking_api
from frontend.views import bp as frontend_bp


def create_app() -> Flask:
    app = Flask(__name__)

    # Bootstrap: create tables and seed the sample catalog. Both are no-ops
    # if already done, so this is safe to run on every process start.
    init_db()
    load_products_from_csv("data/sample_products.csv")

    # Frontend (HTML pages)
    app.register_blueprint(frontend_bp)

    # REST API (JSON) — one blueprint per resource, mounted under /api/*
    app.register_blueprint(dashboard_api, url_prefix="/api/dashboard")
    app.register_blueprint(chat_api, url_prefix="/api")
    app.register_blueprint(customer_api, url_prefix="/api/customers")
    app.register_blueprint(product_api, url_prefix="/api/products")
    app.register_blueprint(quotation_api, url_prefix="/api/quotations")
    app.register_blueprint(booking_api, url_prefix="/api/bookings")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
