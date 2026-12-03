"""Initial eligibility policy for decoded readings."""
from dataclasses import dataclass
from decimal import Decimal
from jjws.protocol.frame import WeightFrame


@dataclass(frozen=True)
class EligibleReading:
    weight: Decimal
    unit: str
    weight_type: str
    status: str


def eligible_reading(frame: WeightFrame, allowed_units: set[str] | None = None) -> EligibleReading | None:
    """Return a reading only when the indicator reports stable status and unit is allowed."""
    allowed = allowed_units if allowed_units is not None else {"kg"}
    if frame.status != "S":
        return None
    if frame.unit not in allowed:
        return None
    return EligibleReading(frame.weight, frame.unit, frame.weight_type, frame.status)
