"""Incremental decoder for the documented 14-byte Rover 5 frame (Module 02).

Serial reads return arbitrary chunks: a frame may arrive split across reads, several
frames may arrive together, and line noise may precede or corrupt a frame. The decoder
buffers bytes, validates the structure and resynchronises on the next start marker.

Limitation: the manual documents no checksum, so a structurally valid frame is not proof
that no bit was altered in transit.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation

from jjws.protocol.frame import WeightFrame
from jjws.protocol.protocol_constants import (
    CR_BYTE,
    CR_INDEX,
    FRAME_LENGTH,
    LF_BYTE,
    LF_INDEX,
    START_BYTE,
    STATUS_INDEX,
    UNIT_FIELD_PATTERN,
    UNIT_SLICE,
    VALID_STATUSES,
    VALID_WEIGHT_TYPES,
    WEIGHT_FIELD_PATTERN,
    WEIGHT_SLICE,
    WEIGHT_TYPE_INDEX,
)


class FrameDecodeError(ValueError):
    """Raised when a candidate frame is structurally invalid."""


@dataclass(slots=True)
class DecoderStats:
    """Counters for diagnostics (guide, Module 03/12).

    Invariant: ``bytes_fed == 14 * frames_decoded + bytes_discarded + bytes_pending``.

    Attributes:
        frames_decoded: Valid frames returned so far.
        frames_rejected: Candidate frames (starting at ``>``) that failed validation.
        bytes_discarded: Bytes dropped as noise or as part of a rejected candidate.
    """

    frames_decoded: int = 0
    frames_rejected: int = 0
    bytes_discarded: int = 0


class Rover5FrameDecoder:
    """Stateful decoder: call :meth:`feed` with every chunk read from the serial port."""

    def __init__(self) -> None:
        """Create a decoder with an empty buffer and zeroed counters."""
        self._buffer = bytearray()
        self._stats = DecoderStats()

    @property
    def stats(self) -> DecoderStats:
        """A snapshot of the diagnostic counters."""
        return replace(self._stats)

    @property
    def bytes_pending(self) -> int:
        """Bytes buffered while waiting for the rest of a frame."""
        return len(self._buffer)

    def feed(self, data: bytes | bytearray) -> list[WeightFrame]:
        """Add bytes and return every complete, valid frame now available.

        Never raises for bad *content*: noise and damaged frames are discarded and counted.

        Args:
            data: Raw bytes exactly as read from the port.

        Returns:
            Valid frames in arrival order (possibly empty).

        Raises:
            TypeError: If ``data`` is not ``bytes`` or ``bytearray`` (a programming error).
        """
        if not isinstance(data, (bytes, bytearray)):
            raise TypeError(f"feed() requires bytes or bytearray, got {type(data).__name__}")

        self._buffer.extend(data)
        decoded: list[WeightFrame] = []

        while True:
            start_index = self._buffer.find(START_BYTE)
            if start_index < 0:
                self._stats.bytes_discarded += len(self._buffer)
                self._buffer.clear()
                break
            if start_index:
                self._stats.bytes_discarded += start_index
                del self._buffer[:start_index]
            if len(self._buffer) < FRAME_LENGTH:
                break  # wait for the rest of the frame

            try:
                frame = self.decode_frame(bytes(self._buffer[:FRAME_LENGTH]))
            except FrameDecodeError:
                # Drop only the start marker and search again, so a valid frame that begins
                # inside a damaged one is not lost.
                self._stats.frames_rejected += 1
                self._stats.bytes_discarded += 1
                del self._buffer[0]
                continue

            decoded.append(frame)
            self._stats.frames_decoded += 1
            del self._buffer[:FRAME_LENGTH]

        return decoded

    @staticmethod
    def decode_frame(raw: bytes) -> WeightFrame:
        """Decode exactly one 14-byte frame.

        Args:
            raw: Candidate frame, which must be exactly ``FRAME_LENGTH`` bytes.

        Returns:
            The decoded frame, with the unit kept as received.

        Raises:
            FrameDecodeError: For any structural problem (length, markers, codes, numbers).
        """
        if len(raw) != FRAME_LENGTH:
            raise FrameDecodeError(f"Expected {FRAME_LENGTH} bytes, received {len(raw)}")
        if raw[0] != START_BYTE:
            raise FrameDecodeError("Invalid start byte")
        if raw[CR_INDEX] != CR_BYTE or raw[LF_INDEX] != LF_BYTE:
            raise FrameDecodeError("Invalid CR/LF terminator")

        status = chr(raw[STATUS_INDEX])
        if status not in VALID_STATUSES:
            raise FrameDecodeError(f"Invalid status code: {raw[STATUS_INDEX]:#04x}")
        weight_type = chr(raw[WEIGHT_TYPE_INDEX])
        if weight_type not in VALID_WEIGHT_TYPES:
            raise FrameDecodeError(f"Invalid weight type: {raw[WEIGHT_TYPE_INDEX]:#04x}")

        raw_weight = _parse_ascii(raw[WEIGHT_SLICE], "weight")
        weight_text = raw_weight.strip(" ")  # only spaces are padding
        if not WEIGHT_FIELD_PATTERN.fullmatch(weight_text):
            raise FrameDecodeError(f"Invalid numeric weight field: {raw_weight!r}")
        try:
            weight = Decimal(weight_text)
        except InvalidOperation as exc:  # defensive: the pattern should make this unreachable
            raise FrameDecodeError(f"Invalid numeric weight field: {raw_weight!r}") from exc

        unit_bytes = raw[UNIT_SLICE]
        if not UNIT_FIELD_PATTERN.fullmatch(unit_bytes):
            raise FrameDecodeError(f"Invalid unit field: {unit_bytes!r}")
        unit = unit_bytes.decode("ascii").strip(" ")

        return WeightFrame(
            status=status,
            weight_type=weight_type,
            raw_weight=raw_weight,
            weight=weight,
            unit=unit,
            raw_frame=raw,
        )


def _parse_ascii(field: bytes, name: str) -> str:
    """Decode ``field`` as ASCII, converting failures into :class:`FrameDecodeError`.

    A ``UnicodeDecodeError`` is a ``ValueError`` but not a ``FrameDecodeError``; letting it
    escape would crash the reader loop on a single corrupted byte.
    """
    try:
        return field.decode("ascii")
    except UnicodeDecodeError as exc:
        raise FrameDecodeError(f"Non-ASCII byte in {name} field: {field!r}") from exc
