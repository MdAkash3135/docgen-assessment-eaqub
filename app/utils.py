"""Helper functions used when building application documents."""

import re
import uuid
from datetime import datetime


def calculate_total(items):
    """Return the sum of all item amounts."""
    total = 0
    for item in items:
        total += item["amount"]
    return round(total, 2)


def format_amount(amount, currency=""):
    """Format a money amount for display, e.g. 1500.5 -> 'BDT 1,500.50'."""
    formatted = f"{amount:,.2f}"
    if currency:
        return f"{currency} {formatted}"
    return formatted


def format_date(date_string):
    """Convert '2026-12-03' (ISO) to '03/12/2026' (DD/MM/YYYY)."""
    d = datetime.strptime(date_string, "%Y-%m-%d")
    return d.strftime("%d/%m/%Y")


def safe_filename(applicant_name):
    """Build a safe .docx file name from the applicant's name."""
    name = re.sub(r"[^A-Za-z0-9]+", "_", applicant_name).strip("_")
    if not name:
        name = "document"
    unique_id = uuid.uuid4().hex[:8]
    return f"{name}_{unique_id}.docx"
