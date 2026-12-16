"""Typed representation of one decoded Rover 5 frame."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class WeightFrame:
    """A structurally valid frame exactly as the indicator sent it.

    Nothing is converted here: the unit is kept as received and the weight is a
    ``Decimal`` (never ``float``) so official values are not distorted by binary rounding.

    Attributes:
        status: ``S`` stable, ``M`` motion, ``O`` overload, ``U`` underload.
        weight_type: ``G`` gross or ``N`` net.
        raw_weight: The 7 weight characters untouched (including padding spaces).
        weight: ``raw_weight`` parsed as a ``Decimal``.
        unit: Unit token without padding spaces, e.g. ``kg``. May be undocumented.
        raw_frame: The original 14 bytes, kept for diagnostics and audit.
    """

    status: str
    weight_type: str
    raw_weight: str
    weight: Decimal
    unit: str
    raw_frame: bytes

    @property
    def is_stable(self) -> bool:
        """Whether the *indicator* reports a stable load (status ``S``).

        Stable does not mean "approved": rules and operator confirmation still apply.
        """
        return self.status == "S"
