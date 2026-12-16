from decimal import Decimal

import pytest

from jjws.protocol.frame import WeightFrame
from jjws.weighing.stability import StabilityFilter


def frame(weight="75.0", status="S", unit="kg", weight_type="G"):
    return WeightFrame(status, weight_type, weight, Decimal(weight), unit, b"")


def make(samples=3, variation="0"):
    return StabilityFilter(consecutive_samples=samples, max_variation=Decimal(variation))


def test_parameters_are_mandatory_and_validated():
    with pytest.raises(TypeError):
        StabilityFilter()  # type: ignore[call-arg]
    with pytest.raises(ValueError, match="at least 1"):
        make(samples=0)
    with pytest.raises(ValueError, match="negative"):
        make(variation="-0.1")


def test_confirms_only_after_n_consecutive_identical_stable_frames():
    flt = make()
    assert [flt.update(frame()) for _ in range(3)] == [False, False, True]


def test_motion_restarts_the_count():
    flt = make()
    flt.update(frame())
    flt.update(frame())
    assert flt.update(frame(status="M")) is False
    assert [flt.update(frame()) for _ in range(3)] == [False, False, True]


def test_variation_beyond_tolerance_blocks_confirmation():
    flt = make(variation="0.05")
    assert [flt.update(frame(w)) for w in ("75.0", "75.1", "75.0")] == [False, False, False]
    assert flt.update(frame("75.0")) is False  # window is now 75.1, 75.0, 75.0 -> spread 0.1
    assert flt.update(frame("75.0")) is True


def test_unit_change_restarts_the_window():
    flt = make(samples=2)
    flt.update(frame("75.0"))
    assert flt.update(frame("75.0", unit="lb")) is False


def test_single_sample_filter_confirms_immediately_and_reset_clears_state():
    flt = make(samples=1)
    assert flt.update(frame()) is True
    flt.reset()
    assert flt.update(frame(status="U")) is False
