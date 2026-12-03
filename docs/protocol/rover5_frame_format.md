# Rover 5 frame format

The supplied manual describes a 14-byte frame:

| Byte positions | Field | Meaning |
|---|---|---|
| 1 | Start | `>` |
| 2 | Status | `S` stable, `M` motion, `O` overload, `U` underload |
| 3 | Weight type | `G` gross, `N` net |
| 4–10 | Numeric field | Seven ASCII characters |
| 11–12 | Unit | Two-character unit token |
| 13 | CR | `0x0D` |
| 14 | LF | `0x0A` |

Request characters documented for `rEq`: `r` (`0x72`) and `R` (`0x52`). Confirm request behavior and whether any terminator is required before implementing request mode.

The manual does not document a checksum. The parser therefore validates structure, not end-to-end transmission integrity. Preserve raw frames for diagnostics.

All frame assumptions must be checked against real captures from the exact indicator configuration.
