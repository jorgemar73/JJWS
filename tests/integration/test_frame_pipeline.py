"""Serial bytes -> decoder -> eligibility policy, using simulated chunks."""

import pytest

from jjws.protocol.frame_decoder import Rover5FrameDecoder
from jjws.weighing.weighing_service import RejectionReason, evaluate_reading

pytestmark = pytest.mark.integration


def test_only_the_stable_kg_reading_survives_a_realistic_stream(frame_factory):
    stream = (
        b"\x00\x00"  # line noise at power-up
        + frame_factory(status="M", number="74.2")
        + frame_factory(status="M", number="75.1")
        + frame_factory(status="S", number="75.0")
        + frame_factory(status="S", number="75.0", unit="lb")
        + frame_factory(status="O", number="999.9")
    )
    decoder = Rover5FrameDecoder()
    results = []
    for start in range(0, len(stream), 7):  # awkward 7-byte reads split frames mid-field
        for frame in decoder.feed(stream[start : start + 7]):
            results.append(evaluate_reading(frame))

    assert results[:2] == [RejectionReason.MOTION, RejectionReason.MOTION]
    assert str(results[2].weight) == "75.0"
    assert results[3:] == [RejectionReason.UNIT_NOT_ALLOWED, RejectionReason.OVERLOAD]
    assert decoder.stats.frames_decoded == 5
