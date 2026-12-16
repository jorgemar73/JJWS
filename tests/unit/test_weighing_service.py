from decimal import Decimal

import pytest

from jjws.protocol.frame import WeightFrame
from jjws.weighing.weighing_service import (
    EligibleReading,
    RejectionReason,
    eligible_reading,
    evaluate_reading,
)


def sample(status="S", unit="kg", weight="75.0", weight_type="G"):
    return WeightFrame(status, weight_type, weight.rjust(7), Decimal(weight), unit, b"")


def test_stable_positive_kg_is_eligible_and_keeps_the_exact_values():
    result = evaluate_reading(sample())
    assert result == EligibleReading(Decimal("75.0"), "kg", "G", "S")


@pytest.mark.parametrize(
    ("status", "reason"),
    [
        ("M", RejectionReason.MOTION),
        ("O", RejectionReason.OVERLOAD),
        ("U", RejectionReason.UNDERLOAD),
        ("?", RejectionReason.STATUS_NOT_STABLE),
    ],
)
def test_only_the_stable_status_is_eligible(status, reason):
    assert evaluate_reading(sample(status=status)) is reason
    assert eligible_reading(sample(status=status)) is None


def test_unapproved_unit_is_refused_not_converted():
    assert evaluate_reading(sample(unit="lb")) is RejectionReason.UNIT_NOT_ALLOWED


def test_allowed_units_can_be_widened_by_policy():
    assert eligible_reading(sample(unit="lb"), allowed_units={"kg", "lb"}) is not None


def test_empty_unit_is_refused():
    assert evaluate_reading(sample(unit="")) is RejectionReason.UNIT_NOT_ALLOWED


@pytest.mark.parametrize("weight", ["0", "0.0", "-5.0"])
def test_zero_or_negative_stable_weight_is_not_a_competitor_weight(weight):
    assert evaluate_reading(sample(weight=weight)) is RejectionReason.NON_POSITIVE_WEIGHT


def test_gross_weight_is_the_default_and_net_needs_an_explicit_policy():
    assert eligible_reading(sample(weight_type="G")) is not None
    assert evaluate_reading(sample(weight_type="N")) is RejectionReason.WEIGHT_TYPE_NOT_ALLOWED
    assert eligible_reading(sample(weight_type="N"), allowed_weight_types={"G", "N"}) is not None


def test_status_is_checked_before_unit():
    assert evaluate_reading(sample(status="M", unit="lb")) is RejectionReason.MOTION
