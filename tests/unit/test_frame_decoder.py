from decimal import Decimal
import pytest

from jjws.protocol.frame_decoder import Rover5FrameDecoder, FrameDecodeError


def make_frame(status="S", kind="G", number="  75.0", unit="kg"):
    # 1 start + 1 status + 1 type + 7 numeric + 2 unit + CR + LF = 14 bytes
    number = number.rjust(7)
    assert len(number) == 7
    return (">" + status + kind + number + unit + "\r\n").encode("ascii")


def test_decodes_valid_frame():
    frame = Rover5FrameDecoder.decode_frame(make_frame())
    assert frame.status == "S"
    assert frame.weight_type == "G"
    assert frame.weight == Decimal("75.0")
    assert frame.unit == "kg"


def test_incremental_input():
    decoder = Rover5FrameDecoder()
    raw = make_frame()
    assert decoder.feed(raw[:5]) == []
    result = decoder.feed(raw[5:])
    assert len(result) == 1
    assert result[0].weight == Decimal("75.0")


def test_multiple_frames_in_one_chunk():
    decoder = Rover5FrameDecoder()
    result = decoder.feed(make_frame() + make_frame(status="M"))
    assert len(result) == 2
    assert result[1].status == "M"


def test_invalid_terminator_rejected():
    raw = bytearray(make_frame())
    raw[-1] = 0x00
    with pytest.raises(FrameDecodeError):
        Rover5FrameDecoder.decode_frame(bytes(raw))


def test_noise_before_frame_is_discarded():
    decoder = Rover5FrameDecoder()
    result = decoder.feed(b"noise" + make_frame())
    assert len(result) == 1
