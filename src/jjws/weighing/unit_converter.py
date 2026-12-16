"""Explicit unit conversion to kilograms.

Only units whose meaning is unambiguous are supported. Everything else raises, so a
reading in an unexpected unit can never be mistaken for kilograms.

Deliberately NOT supported (see ``docs/protocol/rover5_frame_format.md``):
    * ``t``: the manual says "tonelada" without stating metric or short ton.
    * ``kl``: the manual lists it as "kilolibra" (kilopound); no business need yet.
    * ``N``, ``kN``, ``%``, ``UN``: not units of mass.
"""

from __future__ import annotations

from decimal import Decimal
from types import MappingProxyType

KG_PER_UNIT = MappingProxyType(
    {
        "kg": Decimal(1),
        "g": Decimal("0.001"),
        "lb": Decimal("0.45359237"),  # international avoirdupois pound, exact by definition
        "oz": Decimal("0.028349523125"),  # 1/16 lb, exact
    }
)


class UnsupportedUnitError(ValueError):
    """Raised for a unit that is not supported or not verified."""


def to_kg(value: Decimal, unit: str) -> Decimal:
    """Convert ``value`` expressed in ``unit`` to kilograms.

    Args:
        value: Quantity in ``unit``.
        unit: Unit token exactly as stored in ``WeightFrame.unit`` (e.g. ``"lb"``).

    Returns:
        The quantity in kilograms (no rounding applied).

    Raises:
        UnsupportedUnitError: If the unit is unknown, ambiguous or not a mass unit.
    """
    try:
        return value * KG_PER_UNIT[unit]
    except KeyError as exc:
        raise UnsupportedUnitError(f"Unsupported or unverified unit: {unit!r}") from exc
