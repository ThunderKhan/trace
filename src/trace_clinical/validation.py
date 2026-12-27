"""Shared lexical rules; no rounding or timezone conversion."""
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import re


_ISO = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}(?:T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,9})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])?)?")
_DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?")
DECIMAL_PRECISION = 38
DECIMAL_SCALE = 18


def written_day(value: str) -> date:
    """Validate the complete timestamp and retain its written day, not its UTC day."""
    if not _ISO.fullmatch(value):
        raise ValueError("invalid date")
    try:
        return datetime.fromisoformat(value).date()
    except ValueError:
        raise ValueError("invalid date") from None


def completed_age(birth: date, event: date) -> int:
    if event < birth:
        raise ValueError("event before birth")
    return event.year - birth.year - ((event.month, event.day) < (birth.month, birth.day))


def exact_decimal(value: str) -> Decimal:
    """Check exact representability in DECIMAL(38,18) using digits, not context arithmetic."""
    if len(value) > 128 or not _DECIMAL.fullmatch(value):
        raise ValueError("invalid decimal")
    try:
        number = Decimal(value)
    except InvalidOperation:
        raise ValueError("invalid decimal") from None
    if not number:
        return Decimal(0)
    _, digits, exponent = number.as_tuple()
    significant = len(digits)
    while significant and digits[significant - 1] == 0:
        significant -= 1
    scale = max(0, -exponent - (len(digits) - significant))
    if number.adjusted() + 1 > DECIMAL_PRECISION - DECIMAL_SCALE or scale > DECIMAL_SCALE:
        raise ValueError("unsupported decimal precision")
    # Discard insignificant zeroes without Decimal.normalize(), which uses context precision.
    return Decimal((number.is_signed(), digits[:significant], exponent + len(digits) - significant))


def opaque_id(value: str) -> str:
    if not value or value != value.strip() or not value.isprintable():
        raise ValueError("invalid identifier")
    return value
