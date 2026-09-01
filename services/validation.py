"""
Input validation helpers shared across API routes.

Kept separate from crm_service so validation rules (which are about "is this
input acceptable") stay independent from persistence logic (which is about
"how do we store it"). Any route that accepts a raw phone number from a user
should call normalize_phone() before it ever reaches crm_service.upsert_customer.
"""
from __future__ import annotations

import re

# Indian mobile numbers: 10 digits, first digit 6-9. Accepts an optional
# country code (+91 / 91) or a leading trunk 0, all of which are stripped
# before validation/storage so the same customer typed as "9876543210",
# "+91 98765 43210" and "091-98765-43210" all resolve to one record.
_INDIAN_MOBILE_RE = re.compile(r"^[6-9]\d{9}$")


class PhoneValidationError(ValueError):
    """Raised when a phone number is not a valid 10-digit Indian mobile number."""


def normalize_phone(raw: str) -> str:
    """Strip formatting/country-code noise and return a clean 10-digit number.

    Raises PhoneValidationError with a user-facing message if the input isn't
    a plausible Indian mobile number. Callers should catch this and turn it
    into a 400 response rather than letting a bad value reach the database.
    """
    if not raw or not raw.strip():
        raise PhoneValidationError("Phone number is required.")

    if re.search(r"[A-Za-z]", raw):
        raise PhoneValidationError("Phone number should contain digits only.")

    # Drop every non-digit character (spaces, dashes, parens, '+', ...) so
    # "+91 98765-43210", "(98765) 43210", "091-98765-43210" all parse the same way.
    digits = re.sub(r"\D", "", raw)

    # Peel off a leading '91' country code and/or a leading trunk '0' — in
    # either order, and however many times they were (redundantly) combined —
    # until we're down to a plausible 10-digit number or nothing more to strip.
    while len(digits) > 10:
        if digits.startswith("91"):
            digits = digits[2:]
        elif digits.startswith("0"):
            digits = digits[1:]
        else:
            break

    if not _INDIAN_MOBILE_RE.match(digits):
        raise PhoneValidationError(
            "Enter a valid 10-digit mobile number starting with 6-9 "
            "(e.g. 98765 43210)."
        )

    return digits
