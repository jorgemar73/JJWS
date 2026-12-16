# Rover 5 frame format

Source: TEK Rover 5 manual, "Formato de Byte" (printed pp. 29-30). **Documented, not yet
verified against real captures.**

## Layout (14 bytes)

| Byte (1-based) | Index (0-based) | Field | Meaning |
|---|---|---|---|
| 1 | 0 | Start | `>` (0x3E) |
| 2 | 1 | Status | `S` stable, `M` motion, `O` overload, `U` underload |
| 3 | 2 | Weight type | `G` gross, `N` net |
| 4-10 | 3-9 | Weight | 7 ASCII characters, may include sign and decimal point |
| 11-12 | 10-11 | Unit | 2 characters |
| 13 | 12 | CR | 0x0D |
| 14 | 13 | LF | 0x0A |

Example (illustrative, **not** a real capture): `3E 53 47 20 20 20 37 35 2E 30 6B 67 0D 0A`
= `>SG   75.0kg\r\n` → stable, gross, 75.0, kg.

## Units listed by the manual

| Token | Manual wording | JJWS handling |
|---|---|---|
| `kg` | kilogramo | allowed by default |
| `g` | gramo | convertible, refused by default policy |
| `lb` | libra | convertible, refused by default policy |
| `oz` | onza | convertible, refused by default policy |
| `t` | tonelada | **not** converted: metric vs short ton not specified |
| `kl` | kilolibra | **not** converted: it is a *kilopound*, not "kilo-something metric" |
| `UN` | unidad personalizada | not a known mass |
| `%` | porcentaje | not a mass |
| `N`, `kN` | newton, kilonewton | not a mass |

One-character units (`g`, `t`, `%`, `N`) fill two bytes. **[OPEN]** Whether the padding space
comes before or after is not documented, so the decoder strips spaces on both sides.

## Validation rules implemented (`jjws.protocol`)

* Exactly 14 bytes, starting with `>`, ending with CR LF.
* Status in `S M O U`; weight type in `G N`.
* Weight field: **plain decimal notation only** after trimming *spaces* (`75.0`, `-5.0`, `.5`).
  Exponents (`1e5`), underscores, `NaN`/`inf` or embedded spaces are rejected.
* Unit field: two printable ASCII bytes. Unknown tokens are **preserved**, never guessed.
* Non-ASCII bytes anywhere in a data field reject the candidate (never an exception).
* On rejection only the start marker is dropped, then the decoder searches the next `>`.

## Known gaps and manual inconsistencies

1. **No checksum.** Structure validation cannot prove that a digit was not altered.
2. **Status header vs list.** The manual's text says byte 2 is "(S/U/V/N)" but lists
   `S`, `M`, `O`, `U`. The list is used; confirm with captures.
3. **Tare output.** With `dA = tArE` the weight-type byte is documented only as `G`/`N`.
   Capture that mode before supporting it.
4. **Negative numbers.** The sign position inside the 7 characters is not documented
   (`-5.0` vs `- 5.0`); only the compact form is accepted until a capture says otherwise.
5. **Output rate and decimals.** The number of decimals presumably follows the indicator's `E` setting (**to confirm** with a capture; see `docs/hardware/load_cell_reference.md` for what resolution is realistic). The frames-per-second rate is not
   documented (the internal measurement rate is 10/s).
6. **Parameter `ot`.** The manual's parameter summary (p. 19) names `ot` "Tiempo de
   suspensión", but the text (p. 28) and the options show it is the **serial output mode**.
7. **Request mode.** `r`/`R` are documented; whether a terminator is needed is not.

Request mode is intentionally **not implemented** until bench-tested.
