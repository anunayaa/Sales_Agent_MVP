"""
SQLite connection handling and schema initialization.
This is the ONLY module that should contain raw CREATE TABLE statements.
Services talk to the database through connection objects handed out here,
never by hardcoding paths elsewhere.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    phone TEXT UNIQUE,
    email TEXT,
    budget REAL,
    interested_product TEXT,
    lead_status TEXT DEFAULT 'Cold',      -- Hot / Warm / Cold / Converted
                                           -- 'Converted' is a terminal state set when a
                                           -- customer's booking is marked 'Completed'
                                           -- (see services.booking_service.update_booking_status);
                                           -- it is not overwritten by the chat's automatic
                                           -- Hot/Warm/Cold scoring (see api.chat_routes).
    lead_score INTEGER DEFAULT 0,
    conversation_summary TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT,
    description TEXT,
    specifications TEXT,
    faq TEXT,
    price REAL,
    stock INTEGER DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS enquiries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER,
    product_id INTEGER,
    question TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers (id),
    FOREIGN KEY (product_id) REFERENCES products (id)
);

CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER,
    started_at TEXT DEFAULT CURRENT_TIMESTAMP,
    last_active_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers (id)
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER,
    role TEXT,               -- 'user' or 'assistant'
    content TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES conversations (id)
);

CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER,
    score INTEGER,
    status TEXT,              -- Hot / Warm / Cold
    reason TEXT,              -- human readable breakdown of scoring
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers (id)
);

CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER,
    booking_type TEXT,        -- Appointment / Delivery / Installation
    scheduled_date TEXT,
    notes TEXT,
    status TEXT DEFAULT 'Scheduled',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers (id)
);

CREATE TABLE IF NOT EXISTS quotations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER,
    items_json TEXT,          -- serialized list of {product_id, name, qty, price}
    subtotal REAL,
    discount REAL,
    tax REAL,
    total REAL,
    pdf_path TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers (id)
);

-- Tracks which products have already been surfaced as a suggestion card in a
-- given conversation, so the chat doesn't keep re-attaching the same product
-- to every follow-up reply once it's already been shown.
CREATE TABLE IF NOT EXISTS shown_products (
    conversation_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    shown_at TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (conversation_id, product_id),
    FOREIGN KEY (conversation_id) REFERENCES conversations (id),
    FOREIGN KEY (product_id) REFERENCES products (id)
);
"""


def _ensure_parent_dir(path: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)


@contextmanager
def get_connection():
    """Yield a sqlite3 connection with row access by column name."""
    _ensure_parent_dir(settings.sqlite_db_path)
    conn = sqlite3.connect(settings.sqlite_db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    """Create all tables if they do not already exist. Safe to call on every app start."""
    with get_connection() as conn:
        conn.executescript(SCHEMA)