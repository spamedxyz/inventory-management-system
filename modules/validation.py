import re
from decimal import Decimal

from database.connection import InventoryError


def required(value, label, limit=120):
    value = str(value).strip()
    if not value or len(value) > limit:
        raise InventoryError(f"{label} must contain 1–{limit} characters.")
    return value


def units(value, label="Quantity", minimum=0):
    value = str(value).strip()
    if not re.fullmatch(r"[0-9]{1,10}", value) or not minimum <= int(value) <= 1_000_000_000:
        raise InventoryError(f"{label} must be a whole number from {minimum} to 1,000,000,000.")
    return int(value)


def cents(value, label):
    value = str(value).strip()
    if not re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,2})?", value):
        raise InventoryError(f"{label} must be nonnegative with up to two decimal places.")
    return int(Decimal(value) * 100)


def money(value):
    return f"{value // 100:,}.{value % 100:02}"
