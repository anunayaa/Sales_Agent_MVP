"""Appointment / delivery / installation booking persistence."""
from __future__ import annotations

from database.db import get_connection
from services import crm_service

BOOKING_TYPES = ["Appointment", "Delivery", "Installation"]


def create_booking(customer_id: int, booking_type: str, scheduled_date: str, notes: str = "") -> int:
    if booking_type not in BOOKING_TYPES:
        raise ValueError(f"booking_type must be one of {BOOKING_TYPES}")
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO bookings (customer_id, booking_type, scheduled_date, notes)
               VALUES (?, ?, ?, ?)""",
            (customer_id, booking_type, scheduled_date, notes),
        )
        return cur.lastrowid


def get_bookings_for_customer(customer_id: int) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM bookings WHERE customer_id = ? ORDER BY scheduled_date", (customer_id,)
        ).fetchall()
    return [dict(r) for r in rows]


def get_all_bookings() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT b.*, c.name AS customer_name, c.phone AS customer_phone
               FROM bookings b JOIN customers c ON c.id = b.customer_id
               ORDER BY b.scheduled_date"""
        ).fetchall()
    return [dict(r) for r in rows]


def update_booking_status(booking_id: int, status: str) -> None:
    customer_id = None
    with get_connection() as conn:
        conn.execute("UPDATE bookings SET status = ? WHERE id = ?", (status, booking_id))
        if status == "Completed":
            row = conn.execute(
                "SELECT customer_id FROM bookings WHERE id = ?", (booking_id,)
            ).fetchone()
            customer_id = row["customer_id"] if row else None
    # customers table is touched via a separate connection/transaction, once the
    # bookings write above has already committed and closed — get_connection()
    # opens a new sqlite3 connection per call, and doing this update while the
    # first transaction is still open would risk a "database is locked" error.

    # There's no payment gateway in this MVP (excluded by the SRD), so a
    # booking being marked "Completed" is the closest real signal we have that
    # a sale actually went through. When that happens, move the customer to
    # the "Converted" lead status so they drop out of the Hot/Warm/Cold pool
    # instead of sitting there forever as "Hot".
    if customer_id:
        crm_service.mark_converted(customer_id)
