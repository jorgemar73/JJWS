# Rover 5 serial setup

Everything below comes from the TEK Rover 5 user manual (page numbers are the **printed**
numbers at the bottom of each page). Items marked **[INFERENCE]** are engineering
conclusions that must be confirmed with a real capture; items marked **[OPEN]** are not
answered by the manual.

## 1. Interface summary (manual pp. 3, 27-29)

| Parameter | Value |
|---|---|
| Interface | RS-232 full duplex (RS-485 is an *optional* board) |
| Baud rates | 1200, 2400, 4800, 9600 bit/s |
| Format | 8 data bits, no parity, 1 stop bit (8N1) |
| Output modes | `dis` (off), `Cont` (continuous), `rEq` (on request: `r` 0x72 or `R` 0x52), `Prnt` (ticket printer, optional) |
| Output data | gross (`GroS`), net (`nEt`) or tare (`tArE`) |
| Initial test mode | `Cont` |

## 2. Where the serial connection physically is (manual p. 6)

The indicator has **no DB9 connector documented**. The rear panel has three cable entries
(power cable, **RS-232 port**, load-cell cable). Inside, on the main board, a terminal block
labelled:

| Terminal | Meaning (manual wording) |
|---|---|
| `GND` | RS-232 ground |
| `RXD` | RS-232 reception (data *into* the indicator) |
| `TXD` | RS-232 transmission (data *out of* the indicator) |

The DB9 connector in this project is on the **computer side** (the USB-to-RS-232 adapter).

Also on the board: the **COMM SW** switch (manual p. 28) selects the port: *up* = RS-232
enabled / RS-485 disabled, *down* = the opposite. **Do not move it.** Verify its position only
through an authorised technician.

> Opening the indicator is required to reach the terminals. Disconnect the power cable first
> (manual p. 41) and, as an extra precaution, the internal battery connector; do not touch the
> calibration switch or break its seal (the warranty excludes violated seals, p. 42). The owner
> performs the wiring personally, so follow the runbook step by step.
> The unit does **not** ship with an RS-232 cable: it must be bought and installed (owner confirmation).
> Do the wiring **before** the ONAC calibration/seal; follow `docs/procedures/first_contact_runbook.md`.

## 3. Wiring to the computer **[INFERENCE]**

The manual's printer wiring (pp. 31-32) says the indicator's `TxD` must go to the peer's
`RxD` and `GND` to `GND`, and shows the peer's `RxD` on **DB9 pin 2** and `GND` on **pin 5**.
A PC/adapter DB9 is the same kind of device (DTE), so:

| Indicator terminal | USB-RS-232 adapter DB9 pin | Needed for |
|---|---|---|
| `TXD` | pin 2 (RXD) | receiving weights (`Cont` mode) |
| `GND` | pin 5 (GND) | always |
| `RXD` | pin 3 (TXD) | only for `rEq` mode (computer asks with `r`/`R`) |

For the first tests (`Cont`) only `TXD` and `GND` are needed. Check continuity with a
multimeter **with everything disconnected**; never short unknown pins or apply voltage.
If no bytes arrive, check mode and baud rate first, and ask the technician before swapping
wires.

Use a genuine **USB-to-RS-232** adapter (about ±5 to ±12 V), **not** USB-to-TTL (0/3.3/5 V).

## 4. Configuring the output (user menu, manual pp. 28-29)

This is the *user* menu, not scale configuration or calibration.

1. In weighing mode hold **f2** for 1 s: the display shows `USEr`.
2. Press **f2** nine times until `ot` appears (menu order: `oFF`, `SLP`, `LU`, `F1`, `F2`, `SP`, `H`, `L`, `ot`).
3. **Zero/Tare keys** (`→0←` / `→T←`) choose `Cont` (or `dis`, `rEq`, `Prnt`).
4. **f2** → `b` (baud rate): choose 1200 / 2400 / 4800 / 9600.
5. **f2** → `dA` (output data): `GroS`, `nEt` or `tArE`.
6. **f2** or **ON/OFF** saves and returns to weighing mode.

Record the final `ot`, `b` and `dA` values in the capture sheet
(`docs/protocol/sample_captures/README.md`).

## 5. Operational hazards found in the manual

* **Unit key.** Holding **`→0←`** for 1 s cycles the display unit (when the *unit change*
  system option is enabled) and the new unit is **stored for the next power-up** (p. 11).
  The serial frames then carry that unit. JJWS must refuse anything other than the approved
  unit; train operators not to hold that key.
* **Tare.** Pressing **`→T←`** switches to net weight (`NET`), so frames carry `N`.
* **Hold.** The display `HOLD` does not stop the serial stream; the indicator keeps computing
  the real weight (p. 10). Do not treat a held display as a stable weight.
* **Commercial-use warning (back cover).** The manual states the scale may not be used in
  commercial or health activities (Decree 1074 of 2015, art. 2.2.1.7.14.3, fines up to 2,000
  minimum monthly wages). Whether a tournament weigh-in falls under it is a legal/organiser
  question: see the open questions in the review notes.

## 6. Baud-rate test sequence

Only if the configured rate is unknown. Test 9600, 4800, 2400, 1200 with 8N1 fixed and write
down the result of each. Prefer reading the value from the indicator's `b` parameter.

## 7. Before connecting: checklist

1. Adapter model identified; confirmed USB-to-RS-232.
2. Terminal labels `TXD`, `RXD`, `GND` found on the board by the technician.
3. Continuity checked with everything unpowered.
4. `ot = Cont`, `b` and `dA` recorded.
5. Calibration and capacity settings untouched.
