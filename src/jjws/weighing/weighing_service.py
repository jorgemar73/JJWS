"""Eligibility policy for decoded readings (first part of Module 03).

A reading is *eligible* when the indicator reports it stable, its unit is allowed by the
event policy and it is a plausible competitor weight. Eligible is NOT "approved": category
limits and operator confirmation are separate steps (Modules 05 and 06).

The caller usually needs to know *why* a reading was refused (the operator screen must say
"motion" or "overload", not just "no"), so :func:`evaluate_reading` returns the reason;
:func:`eligible_reading` is the simple "reading or None" form.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Final

from jjws.protocol.frame import WeightFrame

DEFAULT_ALLOWED_UNITS: Final = frozenset({"kg"})
"""Initial tournament policy: kilograms only, unless the organiser configures otherwise."""

DEFAULT_ALLOWED_WEIGHT_TYPES: Final = frozenset({"G"})
"""Gross weight only. Net weight appears after a tare (``→T←`` key), which must never happen
by accident during a weigh-in; accept ``N`` only through an explicit event policy."""


class RejectionReason(Enum):
    """Why a decoded frame cannot be used for a weigh-in."""

    MOTION = "indicator reports motion"
    OVERLOAD = "indicator reports overload"
    UNDERLOAD = "indicator reports underload"
    STATUS_NOT_STABLE = "status is not stable"
    UNIT_NOT_ALLOWED = "unit is not allowed by the event policy"
    WEIGHT_TYPE_NOT_ALLOWED = "weight type is not allowed by the event policy"
    NON_POSITIVE_WEIGHT = "weight is zero or negative"


_STATUS_REASONS: Final = {
    "M": RejectionReason.MOTION,
    "O": RejectionReason.OVERLOAD,
    "U": RejectionReason.UNDERLOAD,
}


@dataclass(frozen=True)
class EligibleReading:
    """A reading that passed the technical eligibility policy."""

    weight: Decimal
    unit: str
    weight_type: str
    status: str


def evaluate_reading(
    frame: WeightFrame,
    allowed_units: Collection[str] | None = None,
    allowed_weight_types: Collection[str] | None = None,
) -> EligibleReading | RejectionReason:
    """Decide whether ``frame`` can be used for a weigh-in.

    Checks run in a fixed order so the reported reason is deterministic: indicator status,
    unit, weight type, then plausibility.

    Args:
        frame: A frame produced by the decoder.
        allowed_units: Accepted unit tokens; defaults to ``{"kg"}``. Units are never
            converted silently: anything not listed is refused.
        allowed_weight_types: Accepted ``G``/``N`` codes; ``None`` means gross only
            (``DEFAULT_ALLOWED_WEIGHT_TYPES``). Pass ``{"G", "N"}`` to accept both.

    Returns:
        An :class:`EligibleReading`, or the :class:`RejectionReason` explaining the refusal.
    """
    allowed = DEFAULT_ALLOWED_UNITS if allowed_units is None else frozenset(allowed_units)
    allowed_types = (
        DEFAULT_ALLOWED_WEIGHT_TYPES
        if allowed_weight_types is None
        else frozenset(allowed_weight_types)
    )

    if frame.status != "S":
        return _STATUS_REASONS.get(frame.status, RejectionReason.STATUS_NOT_STABLE)
    if frame.unit not in allowed:
        return RejectionReason.UNIT_NOT_ALLOWED
    if frame.weight_type not in allowed_types:
        return RejectionReason.WEIGHT_TYPE_NOT_ALLOWED
    if frame.weight <= 0:
        return RejectionReason.NON_POSITIVE_WEIGHT
    return EligibleReading(frame.weight, frame.unit, frame.weight_type, frame.status)


def eligible_reading(
    frame: WeightFrame,
    allowed_units: Collection[str] | None = None,
    allowed_weight_types: Collection[str] | None = None,
) -> EligibleReading | None:
    """Return the reading if eligible, otherwise ``None`` (see :func:`evaluate_reading`)."""
    result = evaluate_reading(frame, allowed_units, allowed_weight_types)
    return result if isinstance(result, EligibleReading) else None
