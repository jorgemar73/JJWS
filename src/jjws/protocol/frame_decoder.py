"""Incremental decoder for the documented 14-byte Rover 5 frame.

The decoder accepts arbitrary serial chunks: a frame may arrive in multiple reads,
or multiple frames may arrive in one read. The documented protocol has no checksum.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import List

from jjws.protocol.frame import WeightFrame
from jjws.protocol.protocol_constants import (
    CR_BYTE, FRAME_LENGTH, LF_BYTE, START_BYTE,
    VALID_STATUSES, VALID_WEIGHT_TYPES,
)


class FrameDecodeError(ValueError):
    """Raised when a candidate frame is structurally invalid."""


class Rover5FrameDecoder:
    def __init__(self) -> None:
        self._buffer = bytearray()

    def feed(self, data: bytes) -> List[WeightFrame]:
        """Add bytes and return every complete valid frame found."""
        self._buffer.extend(data)
        decoded: List[WeightFrame] = []

        while True:
            # Discard noise before the next start marker.
            try:
                start_index = self._buffer.index(START_BYTE)
            except ValueError:
                self._buffer.clear()
                break

            if start_index:
                del self._buffer[:start_index]

            if len(self._buffer) < FRAME_LENGTH:
                break

            candidate = bytes(self._buffer[:FRAME_LENGTH])
            try:
                frame = self.decode_frame(candidate)
            except FrameDecodeError:
                # Drop only the first byte and search again. This allows resync
                # if a damaged frame contains a later valid start marker.
                del self._buffer[0]
                continue

            decoded.append(frame)
            del self._buffer[:FRAME_LENGTH]

        return decoded

    @staticmethod
    def decode_frame(raw: bytes) -> WeightFrame:
        """Decode exactly one 14-byte frame according to the supplied manual."""
        if len(raw) != FRAME_LENGTH:
            raise FrameDecodeError(f"Expected {FRAME_LENGTH} bytes, received {len(raw)}")
        if raw[0] != START_BYTE:
            raise FrameDecodeError("Invalid start byte")
        if raw[1:2].decode("ascii", errors="ignore") not in VALID_STATUSES:
            raise FrameDecodeError("Invalid status code")
        if raw[2:3].decode("ascii", errors="ignore") not in VALID_WEIGHT_TYPES:
            raise FrameDecodeError("Invalid weight type")
        if raw[12] != CR_BYTE or raw[13] != LF_BYTE:
            raise FrameDecodeError("Invalid CR/LF terminator")

        status = chr(raw[1])
        weight_type = chr(raw[2])
        raw_weight = raw[3:10].decode("ascii", errors="strict")
        unit = raw[10:12].decode("ascii", errors="strict").strip()

        try:
            weight = Decimal(raw_weight.strip())
        except InvalidOperation as exc:
            raise FrameDecodeError(f"Invalid numeric weight field: {raw_weight!r}") from exc

        if not weight.is_finite():
            raise FrameDecodeError("Weight must be a finite decimal number")

        return WeightFrame(
            status=status,
            weight_type=weight_type,
            raw_weight=raw_weight,
            weight=weight,
            unit=unit,
            raw_frame=raw,
        )
