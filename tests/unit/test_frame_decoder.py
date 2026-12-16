import random
from decimal import Decimal

import pytest

from jjws.protocol.frame_decoder import FrameDecodeError, Rover5FrameDecoder


# ---------------------------------------------------------------- one frame
def test_decodes_valid_frame_with_exact_decimal(frame_factory):
    raw = frame_factory()
    frame = Rover5FrameDecoder.decode_frame(raw)
    assert (frame.status, frame.weight_type, frame.unit) == ("S", "G", "kg")
    assert frame.weight == Decimal("75.0")
    assert str(frame.weight) == "75.0"  # exact decimal, no float artefacts
    assert frame.raw_weight == "   75.0"
    assert frame.raw_frame == raw
    assert frame.is_stable


@pytest.mark.parametrize("status", ["M", "O", "U"])
def test_non_stable_statuses_decode_but_are_not_stable(frame_factory, status):
    frame = Rover5FrameDecoder.decode_frame(frame_factory(status=status))
    assert frame.status == status
    assert not frame.is_stable


@pytest.mark.parametrize(
    ("number", "expected"),
    [
        ("75.0", "75.0"),
        ("-5.0", "-5.0"),
        ("+3.5", "3.5"),
        (".5", "0.5"),
        ("12.", "12"),
        ("0", "0"),
        ("350.00", "350.00"),
        ("0.05", "0.05"),
    ],
)
def test_accepts_plain_decimal_numbers(frame_factory, number, expected):
    frame = Rover5FrameDecoder.decode_frame(frame_factory(number=number))
    assert frame.weight == Decimal(expected)


@pytest.mark.parametrize(
    "number",
    [
        "1e5",
        "1_000.5",
        "+1E+3",
        "1.5E-2",
        "0x1F",
        "NaN",
        "inf",
        "-Inf",
        "abc",
        ".",
        "-",
        "",
        "1.2.3",
        "- 5.0",
        "7 5.0",
        "--5",
    ],
)
def test_rejects_anything_that_is_not_plain_decimal_notation(frame_factory, number):
    with pytest.raises(FrameDecodeError):
        Rover5FrameDecoder.decode_frame(frame_factory(number=number))


@pytest.mark.parametrize(
    ("unit", "expected"),
    [
        ("kg", "kg"),
        ("g ", "g"),
        (" g", "g"),
        ("t ", "t"),
        ("oz", "oz"),
        ("lb", "lb"),
        ("kl", "kl"),
        ("UN", "UN"),
        ("% ", "%"),
        (" %", "%"),
        ("N ", "N"),
        ("kN", "kN"),
    ],
)
def test_documented_unit_tokens_are_preserved_without_padding(frame_factory, unit, expected):
    assert Rover5FrameDecoder.decode_frame(frame_factory(unit=unit)).unit == expected


def test_undocumented_unit_is_preserved_not_guessed(frame_factory):
    assert Rover5FrameDecoder.decode_frame(frame_factory(unit="zz")).unit == "zz"


def test_blank_unit_is_kept_empty_so_policy_can_refuse_it(frame_factory):
    assert Rover5FrameDecoder.decode_frame(frame_factory(unit="  ")).unit == ""


def test_rejects_wrong_length():
    with pytest.raises(FrameDecodeError):
        Rover5FrameDecoder.decode_frame(b">SG   75.0kg\r")


def _corrupt(raw: bytes, index: int, value: int) -> bytes:
    damaged = bytearray(raw)
    damaged[index] = value
    return bytes(damaged)


@pytest.mark.parametrize(
    ("index", "value"),
    [
        (0, ord("<")),
        (1, ord("X")),
        (2, ord("T")),
        (12, 0x00),
        (13, 0x00),
        (12, 0x0A),
        (13, 0x0D),
        (1, 0xFF),
        (2, 0xFF),
    ],
)
def test_rejects_damaged_structure(frame_factory, index, value):
    with pytest.raises(FrameDecodeError):
        Rover5FrameDecoder.decode_frame(_corrupt(frame_factory(), index, value))


@pytest.mark.parametrize("filler", ["\t", "\x0b", "\x1f", "\x85"])
def test_only_spaces_count_as_padding_in_the_weight_field(frame_factory, filler):
    raw = f">SG{filler}  75.0kg\r\n".encode("latin-1")
    with pytest.raises(FrameDecodeError):
        Rover5FrameDecoder.decode_frame(raw)


@pytest.mark.parametrize("index", [3, 5, 9, 10, 11])
@pytest.mark.parametrize("value", [0x80, 0xFF, 0x00, 0x07])
def test_rejects_non_ascii_or_control_bytes_in_data_fields(frame_factory, index, value):
    with pytest.raises(FrameDecodeError):
        Rover5FrameDecoder.decode_frame(_corrupt(frame_factory(), index, value))


# ----------------------------------------------------------- incremental feed
def test_does_not_crash_on_non_ascii_bytes_and_counts_them(frame_factory):
    decoder = Rover5FrameDecoder()
    damaged = b">SG\xff\xff\xff\xff\xff\xff\xffkg\r\n"
    assert decoder.feed(damaged + frame_factory()) != []  # the valid frame behind it survives
    assert decoder.stats.frames_rejected == 1


def test_fragmented_frame_is_buffered_across_calls(frame_factory):
    decoder = Rover5FrameDecoder()
    raw = frame_factory()
    assert decoder.feed(raw[:5]) == []
    assert decoder.bytes_pending == 5
    result = decoder.feed(raw[5:])
    assert [f.weight for f in result] == [Decimal("75.0")]
    assert decoder.bytes_pending == 0


def test_byte_by_byte_feed_yields_exactly_one_frame(frame_factory):
    decoder = Rover5FrameDecoder()
    frames = []
    for byte in frame_factory():
        frames += decoder.feed(bytes([byte]))
    assert len(frames) == 1


def test_several_frames_in_one_chunk_keep_their_order(frame_factory):
    decoder = Rover5FrameDecoder()
    chunk = (
        frame_factory() + frame_factory(status="M", number="76.0") + frame_factory(number="77.0")
    )
    assert [(f.status, f.weight) for f in decoder.feed(chunk)] == [
        ("S", Decimal("75.0")),
        ("M", Decimal("76.0")),
        ("S", Decimal("77.0")),
    ]


def test_noise_before_frame_is_discarded(frame_factory):
    decoder = Rover5FrameDecoder()
    assert len(decoder.feed(b"noise" + frame_factory())) == 1
    assert decoder.stats.bytes_discarded == 5


def test_noise_without_start_marker_is_dropped_entirely():
    decoder = Rover5FrameDecoder()
    assert decoder.feed(b"just noise") == []
    assert decoder.bytes_pending == 0


def test_truncated_frame_followed_by_valid_frame_resynchronises(frame_factory):
    decoder = Rover5FrameDecoder()
    result = decoder.feed(b">SG  7" + frame_factory(number="80.5"))
    assert [f.weight for f in result] == [Decimal("80.5")]
    assert decoder.stats.frames_rejected == 1


def test_stray_start_marker_in_noise_does_not_lose_the_next_frame(frame_factory):
    decoder = Rover5FrameDecoder()
    assert len(decoder.feed(b"ab>cd" + frame_factory())) == 1


def test_corrupted_frame_between_good_ones_is_dropped(frame_factory):
    decoder = Rover5FrameDecoder()
    bad = _corrupt(frame_factory(), 13, 0x00)
    result = decoder.feed(frame_factory(number="1.0") + bad + frame_factory(number="2.0"))
    assert [f.weight for f in result] == [Decimal("1.0"), Decimal("2.0")]


def test_feed_rejects_text_input():
    with pytest.raises(TypeError):
        Rover5FrameDecoder().feed(">SG   75.0kg\r\n")  # type: ignore[arg-type]


def test_accepts_bytearray(frame_factory):
    assert len(Rover5FrameDecoder().feed(bytearray(frame_factory()))) == 1


def test_stats_snapshot_is_a_copy(frame_factory):
    decoder = Rover5FrameDecoder()
    snapshot = decoder.stats
    decoder.feed(frame_factory())
    assert snapshot.frames_decoded == 0
    assert decoder.stats.frames_decoded == 1


@pytest.mark.parametrize("seed", range(25))
def test_random_chunking_never_loses_frames_and_accounts_for_every_byte(frame_factory, seed):
    """Property: any chunking of frames + junk yields the same frames and no byte vanishes."""
    rng = random.Random(seed)
    expected, stream = [], bytearray()
    for _ in range(rng.randint(1, 20)):
        if rng.random() < 0.4:  # junk without a start marker
            stream += bytes(
                rng.choice([b for b in range(256) if b != 0x3E]) for _ in range(rng.randint(1, 9))
            )
        number = f"{rng.randint(0, 3500) / 10:.1f}"
        stream += frame_factory(status=rng.choice("SMOU"), number=number)
        expected.append(Decimal(number))

    decoder = Rover5FrameDecoder()
    decoded, position = [], 0
    while position < len(stream):
        size = rng.randint(1, 30)
        decoded += decoder.feed(bytes(stream[position : position + size]))
        position += size

    assert [f.weight for f in decoded] == expected
    stats = decoder.stats
    assert len(stream) == 14 * stats.frames_decoded + stats.bytes_discarded + decoder.bytes_pending
