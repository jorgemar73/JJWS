# First contact with the Rover 5 (runbook)

For the person who will do the work personally. **Stop and ask if anything differs from this
text.** Record every step in the capture sheet (`docs/protocol/sample_captures/README.md`).

## 0. Order of work matters (calibration seal)

The federation plans an ONAC-backed calibration with a seal. **Do all wiring and serial
configuration BEFORE the calibration and sealing.** Opening the indicator afterwards could break
the seal and require calibrating again. Ask the calibration laboratory whether they accept the
RS-232 cable being installed beforehand (they normally do).

## 1. What to buy

| Item | Specification |
|---|---|
| USB to **RS-232** adapter | Real RS-232 levels (about ±5 to ±12 V), DB9 male connector, chip supported by Linux (FTDI FT232, CH340 or PL2303). **Not** USB-to-TTL. |
| Cable for the indicator | 3 conductors plus shield (GND, TXD, RXD), flexible, outer diameter that fits the indicator's cable gland (the gland is M16×1.5, manual p. 2: check the gland's clamping range before buying). Short run: under 10 m at 9600 bit/s. |
| Terminations | Ferrules or tinned ends for screw terminals; a DB9 female connector (or a DB9 breakout) for the adapter side. |
| Tools | Multimeter, small screwdrivers, jumper wire for the loop-back test. |

## 2. Test the computer side first (indicator untouched)

1. Plug in the adapter and run `python -m serial.tools.list_ports`; note the port name.
2. Linux permission: `groups | grep dialout`. If missing: `sudo usermod -aG dialout $USER`, then log out and in.
3. Jumper **pin 2 to pin 3** of the adapter's DB9 and run:
   `python scripts/adapter_loopback_test.py --port /dev/ttyUSB0`
   It must print `PASS`. Remove the jumper afterwards.

### Windows (tournament computers)

* Port names are `COM3`, `COM4`...: open *Device Manager → Ports (COM & LPT)* with the adapter plugged
  in and note the number; use `--port COM3`.
* If the adapter appears with a yellow warning, install the chip's driver (FTDI, CH340 or Prolific).
* Always plug the adapter into the **same USB port** on the tournament computer: Windows may assign a new
  COM number to a different port. Re-check it before each event.
* There is no `dialout` group on Windows. If the port is "in use", close any other program using it.
* With two weighing stations, give each computer its own `JJWS_STATION_ID`.

## 3. Read the indicator's settings without changing anything

With the indicator powered normally, hold **f2** for 1 s (`USEr`) and press **f2** repeatedly to
read `oFF`, `SLP`, `LU`, `F1`, `F2`, `SP`, `H`, `L`, `ot`, `b`, `dA`. Write the values down. Leave
with **ON/OFF**. Do not enter `SCALE`, `CAL` or `SYS`.

## 4. Wire the serial cable

1. Switch the indicator off, **unplug the power cable and disconnect the internal battery
   connector** (the manual only requires unplugging the power cable, p. 41; the battery is a 6 V
   lead-acid unit that stays live, so disconnecting it is an extra precaution).
2. Open the back cover. Do not touch the calibration switch or any seal.
3. Pass the cable through the **RS-232** gland (the middle one on the rear panel, manual p. 6).
4. Connect to the board terminals: `TXD` → adapter pin 2, `GND` → pin 5, `RXD` → pin 3 (optional).
   Use the multimeter in continuity mode, everything unpowered.
5. Confirm the **COMM SW** switch is up (RS-232). Do not move it unless it is down.
6. Close, tighten the gland (IP67 depends on it), reconnect the battery and power.

## 5. Configure and capture

1. Set `ot = Cont`, `b = 9600` (or the value you read), `dA = GroS` (menu steps in `rover5_serial_setup.md`).
2. `jjws-serial-monitor --port /dev/ttyUSB0 --baud 9600 --log-dir docs/protocol/sample_captures`
3. Expected: one line per frame, for example `HEX: 3E 53 47 ...`. If nothing arrives: check `ot`,
   the baud rate and the wiring, in that order. If garbage arrives: try another baud rate.
4. Capture: empty platform, a known mass, motion (touch the platform), settled again.
5. Run `JJWS_HARDWARE_TESTS=1 JJWS_SERIAL_PORT=... pytest tests/acceptance -m hardware -s`.

## 6. Hand the evidence over

Send the `.log` files and the filled capture sheet. They allow validating the decoder against the
real frame format (documented, never yet verified) before any module depends on it.
