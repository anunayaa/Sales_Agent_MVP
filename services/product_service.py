"""
Product catalog operations against SQLite.
Pure data access — no AI logic here (that lives in search_service.py) and no
web-framework imports, so this module works identically whether it's called
from a Flask route, a CLI script, or a test.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, asdict
from typing import Optional

from database.db import get_connection


@dataclass
class Product:
    id: Optional[int]
    name: str
    category: str
    description: str
    specifications: str
    faq: str
    price: float
    stock: int

    def as_document_text(self) -> str:
        """Flatten product fields into one text blob for keyword search scoring."""
        return (
            f"Product: {self.name}\n"
            f"Category: {self.category}\n"
            f"Description: {self.description}\n"
            f"Specifications: {self.specifications}\n"
            f"FAQ: {self.faq}\n"
            f"Price: {self.price}"
        )

    def as_dict(self) -> dict:
        """JSON-serializable representation, used directly by API routes."""
        return asdict(self)


def _row_to_product(r) -> Product:
    return Product(
        id=r["id"], name=r["name"], category=r["category"],
        description=r["description"], specifications=r["specifications"],
        faq=r["faq"], price=r["price"], stock=r["stock"],
    )


def add_product(product: Product) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO products (name, category, description, specifications, faq, price, stock)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (product.name, product.category, product.description,
             product.specifications, product.faq, product.price, product.stock),
        )
        return cur.lastrowid


def get_all_products() -> list[Product]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM products ORDER BY id").fetchall()
    return [_row_to_product(r) for r in rows]


def get_product_by_id(product_id: int) -> Optional[Product]:
    with get_connection() as conn:
        r = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    return _row_to_product(r) if r else None


def product_count() -> int:
    with get_connection() as conn:
        return conn.execute("SELECT COUNT(*) AS c FROM products").fetchone()["c"]


def load_products_from_csv(csv_path: str) -> int:
    """Seed the products table from a CSV file. Skips if products already exist.
    Uses the stdlib csv module rather than pandas — one less dependency for a
    read-once-at-startup task this simple."""
    if product_count() > 0:
        return 0

    inserted = 0
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            add_product(
                Product(
                    id=None,
                    name=row["name"],
                    category=row.get("category", ""),
                    description=row.get("description", ""),
                    specifications=row.get("specifications", ""),
                    faq=row.get("faq", ""),
                    price=float(row.get("price") or 0),
                    stock=int(row.get("stock") or 0),
                )
            )
            inserted += 1
    return inserted
