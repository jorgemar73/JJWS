"""Constants of the TEK Rover 5 serial frame.

Source: TEK Rover 5 user manual, "Formato de Byte" (printed pp. 29-30).
Every value here is *documented*, not *verified*: confirm each one against real captured
frames before tournament use (see ``docs/protocol/rover5_frame_format.md``).

Frame layout (14 bytes, 0-based index)::

    0    1       2            3..9           10..11   12   13
    '>'  status  weight type  weight (7 chr) unit     CR   LF
"""

from __future__ import annotations

import re
from types import MappingProxyType
from typing import Final

FRAME_LENGTH: Final = 14
START_BYTE: Final = ord(">")  # 0x3E
CR_BYTE: Final = 0x0D
LF_BYTE: Final = 0x0A

STATUS_INDEX: Final = 1
WEIGHT_TYPE_INDEX: Final = 2
WEIGHT_SLICE: Final = slice(3, 10)  # 7 ASCII characters, may hold sign and decimal point
UNIT_SLICE: Final = slice(10, 12)  # 2 ASCII characters
CR_INDEX: Final = 12
LF_INDEX: Final = 13

STATUS_DESCRIPTIONS = MappingProxyType(
    {
        "S": "Stable",
        "M": "Motion",
        "O": "Overload",
        "U": "Underload",
    }
)
"""Load-state codes. NOTE: the manual's text says "(S/U/V/N)" but its list says S, M, O, U;
the list is used here and must be confirmed with real captures."""

WEIGHT_TYPE_DESCRIPTIONS = MappingProxyType({"G": "Gross", "N": "Net"})
"""Weight-type codes. The manual also lets the operator output *tare* (parameter ``dA``) but
documents no code for it in the frame; verify what the byte contains in that mode."""

VALID_STATUSES: Final = frozenset(STATUS_DESCRIPTIONS)
VALID_WEIGHT_TYPES: Final = frozenset(WEIGHT_TYPE_DESCRIPTIONS)

UNIT_DESCRIPTIONS = MappingProxyType(
    {
        "kg": "kilogram",
        "g": "gram",
        "t": "tonne (manual does not say metric or short)",
        "oz": "ounce",
        "lb": "pound",
        "kl": "kilopound, 'kilolibra' in the manual",
        "UN": "custom unit",
        "%": "percentage",
        "N": "newton",
        "kN": "kilonewton",
    }
)
"""Unit tokens listed by the manual, stored WITHOUT padding spaces. One-character units
(``g``, ``t``, ``%``, ``N``) occupy two bytes; where the padding space goes (before or
after) is not documented, so the decoder strips both sides."""

DOCUMENTED_UNIT_CODES: Final = frozenset(UNIT_DESCRIPTIONS)

WEIGHT_FIELD_PATTERN: Final = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
"""Plain decimal notation only. ``Decimal()`` alone would also accept ``1e5`` or ``1_000``,
which must never be read as a weight."""

UNIT_FIELD_PATTERN: Final = re.compile(rb"[\x20-\x7e]{2}")
"""Two printable ASCII bytes; control characters or bytes >= 0x80 mean a damaged frame."""
