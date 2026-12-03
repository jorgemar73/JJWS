"""Explicit unit conversions. Extend only after units are verified."""
from decimal import Decimal

KG_PER_UNIT = {
    "kg": Decimal("1"),
    "g": Decimal("0.001"),
    "lb": Decimal("0.45359237"),
    "oz": Decimal("0.028349523125"),
    "t": Decimal("1000"),
}


def to_kg(value: Decimal, unit: str) -> Decimal:
    try:
        return value * KG_PER_UNIT[unit]
    except KeyError as exc:
        raise ValueError(f"Unsupported or unverified unit: {unit}") from exc
