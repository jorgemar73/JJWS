"""HW-06 / P-10: decode real frames from the real Rover 5.

Opt-in. Run only with the indicator connected, wiring verified and serial mode set to Cont:

    JJWS_HARDWARE_TESTS=1 JJWS_SERIAL_PORT=/dev/ttyUSB0 pytest tests/acceptance -m hardware -s
"""

import os
import time

import pytest
import serial

from jjws.config import load_settings
from jjws.protocol.frame_decoder import Rover5FrameDecoder

pytestmark = [
    pytest.mark.hardware,
    pytest.mark.skipif(
        os.environ.get("JJWS_HARDWARE_TESTS") != "1",
        reason="set JJWS_HARDWARE_TESTS=1 to run tests against the real indicator",
    ),
]

CAPTURE_SECONDS = 10


def test_real_indicator_produces_decodable_frames():
    settings = load_settings().serial
    assert settings.port, "Set JJWS_SERIAL_PORT to the verified port"

    decoder = Rover5FrameDecoder()
    frames = []
    deadline = time.monotonic() + CAPTURE_SECONDS
    with serial.Serial(**settings.pyserial_kwargs()) as port:
        while time.monotonic() < deadline:
            frames += decoder.feed(port.read(port.in_waiting or 1))

    stats = decoder.stats
    print(
        f"decoded={stats.frames_decoded} rejected={stats.frames_rejected} "
        f"discarded_bytes={stats.bytes_discarded}"
    )
    for frame in frames[:5]:
        print(frame.raw_frame, frame.status, frame.weight, frame.unit)
    assert frames, "No valid frame decoded: check mode (Cont), baud rate, wiring and TX/RX"
