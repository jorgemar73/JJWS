"""Serial bytes -> decoder -> eligibility -> category and weight class."""

from datetime import date

import pytest

from jjws.protocol.frame_decoder import Rover5FrameDecoder
from jjws.rules.rules_engine import AthleteProfile, classify
from jjws.weighing.weighing_service import EligibleReading, evaluate_reading

pytestmark = pytest.mark.integration


def test_a_stable_gross_reading_on_the_limit_lands_in_the_lower_class(
    frame_factory, ruleset_factory
):
    stream = (
        frame_factory(status="M", number="52.40")
        + frame_factory(status="M", number="52.01")
        + frame_factory(status="S", number="52.00")
    )
    results = [evaluate_reading(frame) for frame in Rover5FrameDecoder().feed(stream)]
    reading = results[-1]
    assert isinstance(reading, EligibleReading)

    athlete = AthleteProfile("female", date(2000, 6, 15), "blue")
    outcome = classify(
        ruleset_factory(), athlete, reading.weight, reading.unit, date(2026, 12, 4), "no_gi"
    )
    assert outcome.class_name == "Up to 52"  # the federation's rule: 52.00 belongs to (48, 52]
    assert str(outcome.margin_to_upper) == "0.00"
