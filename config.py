"""
Central configuration loader.
All modules should import settings from here instead of calling os.getenv directly,
so config stays in one place and is easy to extend later (e.g. move to a real
settings management library).
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    groq_model: str = os.getenv("GROQ_MODEL", "llama-3.1-70b-versatile")

    sqlite_db_path: str = os.getenv("SQLITE_DB_PATH", "database/sales_agent.db")
    chroma_persist_dir: str = os.getenv("CHROMA_PERSIST_DIR", "vectorstore/chroma_store")

    reports_dir: str = os.getenv("REPORTS_DIR", "reports")
    uploads_dir: str = os.getenv("UPLOADS_DIR", "uploads")

    currency_symbol: str = os.getenv("CURRENCY_SYMBOL", "₹")
    default_tax_percent: float = float(os.getenv("DEFAULT_TAX_PERCENT", "18"))

    # Lead scoring thresholds (rule-based, no ML per spec)
    lead_hot_threshold: int = 70
    lead_warm_threshold: int = 40


settings = Settings()
