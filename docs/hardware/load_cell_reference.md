# Load-cell reference sheet (NOT the actual cell)

The real load-cell data sheet is not available yet. This sheet uses published data of
**comparable, widely sold 350 Ω / 2 mV/V OIML C3 cells** so the design can proceed.
Replace it with the real values as soon as the plate or data sheet is read.

## Reference values (typical of the class)

| Item | Typical value | Source (retrieved 2026-12-04) |
|---|---|---|
| Rated output | 2 mV/V | Rice Lake listing of VPG Tedea-Huntleigh 1263; Vishay single-point datasheet |
| Output resistance | 350 Ω (±3 Ω on the 1263) | same |
| Input resistance | about 415 Ω (±15 Ω on the 1263) | same |
| Accuracy class | OIML C3 | same |
| Maximum number of intervals, class C3 | 3000 | Vishay single-point datasheet (C3: n = 3000) |
| Capacity range of the 1263 family | 50 to 635 kg (250 and 500 kg listed, no 350 kg) | ricelake.com/products/vpg-tedea-huntleigh-1263-aluminum-single-point-load-cell |
| Colour code (Flintec PC family, one maker) | green +exc, black −exc, white +sig, red −sig, yellow shield | ricelake.com Flintec PC3 page |

Colour codes differ between manufacturers: **never wire from this table**; use the real cell's label.

## Compatibility with the Rover 5 (manual p. 2)

| Rover 5 | Reference cell | Result |
|---|---|---|
| Excitation 5.00 V ±2 % | up to 15 V maximum for typical cells | compatible |
| Full-scale input ±19.5 mV (±3.9 mV/V) | 2 mV/V × 5 V = **10 mV** | compatible, about half of the range |
| Up to 16 × 350 Ω cells | 350 Ω output | compatible |
| Terminals `E+ E− S+ S− P` (manual p. 6) | 4-wire cell + shield | compatible |

## What the number of intervals means for your resolution

An OIML C3 cell supports at most **3000 verification intervals** (`n = capacity / e`).

| Capacity | e = 5 g | e = 10 g | e = 100 g | e = 200 g |
|---|---|---|---|---|
| 350 kg | 70,000 intervals | 35,000 | 3,500 | 1,750 |

* `e` of 5 or 10 g on a 350 kg scale is **11 to 23 times** what a C3 cell is rated for. The Rover 5
  can *display* such digits (16 million internal counts), but the last digits would flicker and
  the status would rarely be stable.
* With a C3 cell and 350 kg, the smallest standard interval that fits is **0.2 kg**
  (0.1 kg gives 3,500 intervals, slightly above 3000).
* If the real capacity per platform is lower (for example 150 kg), `e = 0.05 kg` fits.
* Resolution finer than 0.1 kg matters only if a category limit can fall between readings.
  Confirm with the federation which precision its category limits use.

## Information to collect from the real hardware

1. Load-cell brand, model, capacity, class (C3?), sensitivity (mV/V), input/output resistance.
2. Number of cells and the summing arrangement (4 cells with a junction box is typical).
3. Colour code from the label or data sheet.
4. The capacity (`C`) and verification interval (`E`) configured in the indicator. **Do not
   read them by entering the `SCALE` menu**: it asks for a password or the calibration switch and may
   increment the calibration counter. Take them from the calibration certificate / the technician
   who set up the scale, or infer the interval from the digit step seen on the display.
