"""Typed representation of a decoded Rover 5 frame."""
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class WeightFrame:
    status: str
    weight_type: str
    raw_weight: str
    weight: Decimal
    unit: str
    raw_frame: bytes
