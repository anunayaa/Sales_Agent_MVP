# AI Sales & Customer Engagement Agent (MVP) — Flask Edition

A REST API (Flask) + server-rendered frontend that acts as a virtual sales
executive: answers product questions via RAG, captures leads into a
persistent CRM, scores leads with rule-based logic, generates quotation
PDFs, handles bookings, and suggests follow-ups.

## Setup

```bash
cd ai-sales-agent
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# then edit .env and add your GROQ_API_KEY (free key at https://console.groq.com)

python app.py
```

Open **http://localhost:5000**. First run will create the SQLite database
and seed the product catalog from `data/sample_products.csv`.

## Project layout

```
app.py                 Flask app factory + entry point (registers all blueprints)
config.py              Central settings loaded from .env

api/                    REST API — one blueprint per resource, JSON only
  dashboard_routes.py    GET stats, popular products, recent conversations; POST follow-ups
  chat_routes.py          POST /api/chat — the single AI-assistant endpoint
  customer_routes.py      Customer/CRM read endpoints
  product_routes.py       Product catalog read endpoint
  quotation_routes.py     POST to build a quote + PDF, GET to download it
  booking_routes.py       CRUD for appointments/deliveries/installations

frontend/views.py       Page routes — render templates only, no business logic
templates/               Jinja2 pages (dashboard, chat, customers, quotations, bookings)
static/css/style.css     Design system (tokens, sidebar, cards, badges, chat UI)
static/js/               One JS file per page + common.js (fetch/formatting helpers)

services/                Business logic — CRM, products, search, leads, quotations,
                          bookings, follow-ups, LLM, conversation intelligence
database/db.py           SQLite connection + schema (single source of truth for tables)
prompts/                 LLM prompt templates, kept separate from logic
data/                    Sample product catalog CSV
uploads/, reports/       Runtime file storage (generated quotation PDFs land in reports/)
```

## Architecture notes

- **The API is a complete layer on its own.** Every page's data comes from
  `/api/*` JSON endpoints, called client-side by `static/js/*.js` — the
  Jinja2 templates only render the page shell. This means a React app,
  mobile app, or third-party integration can be built against the exact
  same endpoints without touching a single backend file. This is the main
  scalability lever in this codebase.
- **`services/`, `database/`, and `prompts/` are framework-agnostic.** They
  don't import Flask (or anything web-related) at all — they're plain
  Python modules that happen to be called from Flask routes today. That
  means they're just as usable from a CLI script, a background worker, or
  a test suite, and swapping Flask for another framework later only means
  rewriting `api/` and `frontend/`.
- **RAG is mandatory for product questions.** `services/rag_service.py`
  always calls `services/search_service.py` (simple keyword scoring
  against the SQLite catalog — no vector DB needed at this catalog size)
  before calling the LLM.
- **The LLM is called directly via the Groq SDK** (`services/llm_service.py`)
  — no LangChain. Errors surface as `LLMConfigError` / `LLMRequestError`
  and API routes turn them into clean `502` JSON responses instead of
  crashing.
- **CRM is persistent and upsert-based.** `crm_service.upsert_customer()`
  matches existing customers by phone number and updates them instead of
  creating duplicates.
- **Conversation intelligence runs after every chat exchange.**
  `services/conversation_intelligence_service.py` makes one JSON-mode LLM
  call that extracts CRM fields, infers lead signals (urgency, quotation
  requested), and produces a running summary — the chat frontend never
  needs a manual "lead qualification" form.
- **Lead scoring is rule-based, not ML**, per the project spec — see
  `services/lead_service.py` for the weights.
- **No email/WhatsApp automation.** The follow-up engine only *suggests*
  messages on the dashboard for a human to send (`POST /api/dashboard/followups`).
- **The frontend has no build step.** Plain HTML/CSS/vanilla JS + Chart.js
  from a CDN — no npm, no bundler. Simple to read, simple to deploy, and
  easy to replace with a real frontend framework later since it only talks
  to the REST API.

## API reference (quick)

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/products` | List catalog |
| POST | `/api/chat` | Send a chat message, get AI reply + updated CRM/lead state |
| GET | `/api/customers?search=` | List/search customers |
| GET | `/api/customers/<id>` | Customer detail |
| GET | `/api/customers/<id>/bookings` | Customer's bookings |
| GET | `/api/customers/<id>/quotations` | Customer's quotations |
| GET | `/api/dashboard/stats` | KPI counts |
| GET | `/api/dashboard/popular-products` | Enquiry counts by product |
| GET | `/api/dashboard/recent-conversations` | Recent activity |
| POST | `/api/dashboard/followups` | Generate AI follow-up suggestions |
| POST | `/api/quotations` | Build a quote, generate PDF |
| GET | `/api/quotations/<id>/pdf` | Download the generated PDF |
| GET | `/api/bookings` | List all bookings |
| POST | `/api/bookings` | Create a booking |
| PATCH | `/api/bookings/<id>` | Update booking status |
| GET | `/api/bookings/types` | Valid booking types |
