"""
CRM operations: customers, conversations, messages, enquiries.
Business rule from the spec: each interaction updates the EXISTING customer
record (matched by phone) instead of creating a duplicate CRM entry.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Optional

from database.db import get_connection


@dataclass
class Customer:
    id: Optional[int]
    name: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    budget: Optional[float]
    interested_product: Optional[str]
    lead_status: str
    lead_score: int
    conversation_summary: Optional[str]

    def as_dict(self) -> dict:
        """JSON-serializable representation, used directly by API routes."""
        return asdict(self)


def get_customer_by_phone(phone: str) -> Optional[Customer]:
    with get_connection() as conn:
        r = conn.execute("SELECT * FROM customers WHERE phone = ?", (phone,)).fetchone()
    return _row_to_customer(r) if r else None


def get_customer_by_id(customer_id: int) -> Optional[Customer]:
    with get_connection() as conn:
        r = conn.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
    return _row_to_customer(r) if r else None


def _row_to_customer(r) -> Customer:
    return Customer(
        id=r["id"], name=r["name"], phone=r["phone"], email=r["email"],
        budget=r["budget"], interested_product=r["interested_product"],
        lead_status=r["lead_status"], lead_score=r["lead_score"],
        conversation_summary=r["conversation_summary"],
    )


def upsert_customer(
    phone: str,
    name: str | None = None,
    email: str | None = None,
    budget: float | None = None,
    interested_product: str | None = None,
    conversation_summary: str | None = None,
) -> int:
    """Create the customer if new (by phone), otherwise update only the fields provided."""
    existing = get_customer_by_phone(phone) if phone else None

    with get_connection() as conn:
        if existing:
            conn.execute(
                """UPDATE customers SET
                       name = COALESCE(?, name),
                       email = COALESCE(?, email),
                       budget = COALESCE(?, budget),
                       interested_product = COALESCE(?, interested_product),
                       conversation_summary = COALESCE(?, conversation_summary),
                       updated_at = CURRENT_TIMESTAMP
                   WHERE id = ?""",
                (name, email, budget, interested_product, conversation_summary, existing.id),
            )
            return existing.id
        else:
            cur = conn.execute(
                """INSERT INTO customers (name, phone, email, budget, interested_product, conversation_summary)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (name, phone, email, budget, interested_product, conversation_summary),
            )
            return cur.lastrowid


def update_lead_status(customer_id: int, status: str, score: int) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE customers SET lead_status = ?, lead_score = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (status, score, customer_id),
        )


def mark_converted(customer_id: int) -> None:
    """Moves a customer to the 'Converted' lead status.

    This is a distinct terminal state from Hot/Warm/Cold — it means the sale
    is done, not just that the lead is promising. Called when a booking tied
    to this customer is marked 'Completed' (see services.booking_service),
    since the MVP has no payment gateway to hook into instead (excluded by
    the SRD). Score is kept at 100 so it still reads as "fully progressed"
    anywhere the numeric score is displayed (e.g. the chat sidebar's progress bar).
    """
    with get_connection() as conn:
        conn.execute(
            "UPDATE customers SET lead_status = 'Converted', lead_score = 100, "
            "updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (customer_id,),
        )


def get_all_customers() -> list[Customer]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM customers ORDER BY updated_at DESC").fetchall()
    return [_row_to_customer(r) for r in rows]


def start_conversation(customer_id: int) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO conversations (customer_id) VALUES (?)", (customer_id,)
        )
        return cur.lastrowid


def touch_conversation(conversation_id: int) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE conversations SET last_active_at = CURRENT_TIMESTAMP WHERE id = ?",
            (conversation_id,),
        )


def add_message(conversation_id: int, role: str, content: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO messages (conversation_id, role, content) VALUES (?, ?, ?)",
            (conversation_id, role, content),
        )
    touch_conversation(conversation_id)


def get_messages(conversation_id: int) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY id",
            (conversation_id,),
        ).fetchall()
    return [{"role": r["role"], "content": r["content"]} for r in rows]


def log_enquiry(customer_id: int, product_id: int | None, question: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO enquiries (customer_id, product_id, question) VALUES (?, ?, ?)",
            (customer_id, product_id, question),
        )


def count_enquiries_for_product(customer_id: int, product_id: int) -> int:
    """How many times this customer has asked about this specific product
    (across all their conversations, including the message just logged).
    Used by lead scoring to detect "asked about the same product more than
    once" — counted from the enquiries table directly rather than left to
    the LLM's judgment, since it's a plain fact the database already has."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS c FROM enquiries WHERE customer_id = ? AND product_id = ?",
            (customer_id, product_id),
        ).fetchone()
    return row["c"]


def get_recent_conversations(limit: int = 10) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT c.id, c.last_active_at, cu.name, cu.phone, cu.lead_status
               FROM conversations c
               JOIN customers cu ON cu.id = c.customer_id
               ORDER BY c.last_active_at DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_shown_product_ids(conversation_id: int) -> set[int]:
    """Product IDs already surfaced as a suggestion card in this conversation."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT product_id FROM shown_products WHERE conversation_id = ?",
            (conversation_id,),
        ).fetchall()
    return {r["product_id"] for r in rows}


def mark_products_shown(conversation_id: int, product_ids: list[int]) -> None:
    with get_connection() as conn:
        conn.executemany(
            "INSERT OR IGNORE INTO shown_products (conversation_id, product_id) VALUES (?, ?)",
            [(conversation_id, pid) for pid in product_ids if pid is not None],
        )