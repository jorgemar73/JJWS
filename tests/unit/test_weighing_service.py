from decimal import Decimal
from jjws.protocol.frame import WeightFrame
from jjws.weighing.weighing_service import eligible_reading


def sample(status="S", unit="kg"):
    return WeightFrame(status, "G", "  75.0", Decimal("75.0"), unit, b"")


def test_stable_kg_is_eligible():
    assert eligible_reading(sample()) is not None


def test_motion_is_not_eligible():
    assert eligible_reading(sample(status="M")) is None


def test_unapproved_unit_is_not_eligible():
    assert eligible_reading(sample(unit="lb")) is None
