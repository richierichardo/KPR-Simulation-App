"""Format numbers as Indonesian Rupiah: Rp xxx.xxx.xxx,xx"""

from decimal import Decimal


def _id_number(value: float | Decimal, decimals: int = 2) -> str:
    """Format number with Indonesian locale: dot for thousands, comma for decimal."""
    if isinstance(value, Decimal):
        value = float(value)
    s = f"{abs(value):,.{decimals}f}"
    parts = s.split(".")
    int_part = parts[0].replace(",", ".")
    dec_part = parts[1] if len(parts) > 1 else "0" * decimals
    formatted = f"{int_part},{dec_part}"
    return f"-{formatted}" if value < 0 else formatted


def format_rupiah(value: float | Decimal, include_prefix: bool = True) -> str:
    """Format number as Indonesian Rupiah: Rp xxx.xxx.xxx,xx

    - Thousand separator: dot (.)
    - Decimal separator: comma (,)
    """
    formatted = _id_number(value, 2)
    return f"Rp {formatted}" if include_prefix else formatted


def format_angka(value: float | Decimal, decimals: int = 2) -> str:
    """Format number (non-currency) with Indonesian locale: xxx.xxx,xx"""
    return _id_number(value, decimals)


def parse_rupiah(text: str) -> float:
    """Parse Rupiah-formatted string to number.

    Accepts: "500.000.000", "Rp 500.000.000,00", "500000000", etc.
    """
    if not text or not text.strip():
        return 0.0
    s = text.strip().upper().replace("RP", "").strip()
    s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return 0.0
