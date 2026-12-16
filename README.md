# JJWS — JiuJitsu Weighing System

JJWS is a modular, local-first weighing system designed to support Brazilian Jiu-Jitsu tournament operations. The project is being developed in Python, initially on Linux Mint, with a TEK Rover 5 weighing indicator connected through an RS-232 serial interface.

> **Development status:** early development. Modules 01-03 (serial monitor, frame decoder, eligibility policy) and the core of Module 05 (rules engine) are implemented and covered by automatic tests that use *simulated* data. They have **not** yet been validated against the real Rover 5. The other modules are documented placeholders.

## Project goals

- Acquire weight data from a TEK Rover 5 indicator.
- Decode and validate serial frames.
- Accept only eligible stable readings for the weighing workflow.
- Manage competitors, tournaments, categories and versioned rules.
- Keep an authoritative SQLite database on one main computer.
- Support LAN synchronization through an authenticated API.
- Support controlled USB import/export.
- Provide an operator interface and a privacy-safe public display.
- Maintain audit records, backups and diagnostics.

## Hardware and protocol assumptions

The supplied Rover 5 manual documents:

- RS-232 serial communication.
- Baud rates: 1200, 2400, 4800 and 9600 bit/s.
- 8 data bits, no parity, 1 stop bit (8N1).
- Modes: `DIS`, `CONT` and `rEq`.
- A documented 14-byte frame beginning with `>` and ending with CR/LF.
- Status codes: `S`, `M`, `O`, `U`.
- Weight type codes: `G`, `N`.
- Request characters documented as lowercase `r` and uppercase `R`; behavior must be bench-tested.

The manual shows the indicator's RS-232 as internal terminals `TXD`, `RXD`, `GND`, not as a DB9 connector; the DB9 is on the computer's USB-to-RS-232 adapter. See [`docs/hardware/rover5_serial_setup.md`](docs/hardware/rover5_serial_setup.md) for the wiring (inferred from the manual and to be confirmed), the menu steps and the hazards. Use a genuine USB-to-RS-232 adapter, not USB-to-TTL. Opening the indicator and wiring it must be done by an authorised technician; do not alter calibration or capacity settings.

## Module status

| # | Module | State | Evidence |
|---|---|---|---|
| 01 | Serial monitor (`hardware`) | Implemented | unit + pseudo-terminal integration tests; **real device pending** |
| 02 | Frame decoder (`protocol`) | Implemented | unit + randomised tests; **real captures pending** |
| 03 | Weighing policy (`weighing`) | Eligibility, stability filter, units implemented | unit tests; service with connection states pending |
| 04 | Competitors (`competitors`) | Models, guardian-authorisation check, tolerant search by identifier/name | unit tests; persistence and forms pending |
| 05 | Rules engine (`rules`) | Model, validator, engine, declared categories, verdict against the registered class, approval workflow, JSON/CSV import, ES/EN messages | unit + integration tests (incl. mutation checks); UI button and DB storage pending; **no official tables yet** |
| 06 | Weigh-in (`weighin`) | Weigh-in window only; workflow designed (`docs/weighin/`) | unit tests |
| 07 | Operator interface and public display (`display`) | Placeholder; requirements in `docs/weighin/operator_screen_requirements.md` | none |
| 08-13 | Database, API, USB sync, security, backup, deployment | Placeholder with documented design | none |

## Architecture

```text
TEK Rover 5
    |
RS-232 / USB-RS232 adapter
    |
hardware.serial_connection
    |
protocol.frame_decoder
    |
weighing.weighing_service
    |
weighin workflow
    |
SQLite on main computer
    |
authenticated LAN API / controlled USB packages
    |
operator UI and public display
```

The SQLite database must remain on the main computer's local disk. Other computers communicate through the API; do not share a live SQLite database file over a network filesystem.

## Repository layout

```text
src/jjws/          Application package and 13 module areas
tests/             unit/, integration/, system/, acceptance/ (real hardware, opt-in)
docs/              Hardware, protocol, architecture, procedures, CODING_STANDARDS.md
scripts/           Diagnostic command-line tools
data/              Local runtime data (not committed)
```

## Requirements

- Python 3.10 or newer (recommended: a currently supported Python 3 release).
- Linux Mint for initial development.
- TEK Rover 5 and a verified USB-to-RS-232 adapter for hardware tests.
- Windows builds must be built and tested on Windows separately.

## Setup on Linux Mint

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip

git clone <YOUR_REPOSITORY_URL> JJWS
cd JJWS

python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -e ".[dev]"
cp .env.example .env     # then edit; the real .env is never committed
```

List available serial ports:

```bash
python -m serial.tools.list_ports
```

If access is denied, check whether your user belongs to `dialout`:

```bash
groups
sudo usermod -aG dialout "$USER"
```

Log out and log in again after changing group membership.

## Run the serial monitor

First identify the actual port. Then, with the indicator configured for the documented serial settings:

```bash
jjws-serial-monitor --list-ports
jjws-serial-monitor --port /dev/ttyUSB0 --baud 9600
```

Before connecting the indicator, test the adapter with a jumper between DB9 pins 2 and 3: `python scripts/adapter_loopback_test.py --port /dev/ttyUSB0`. Step-by-step: [`docs/procedures/first_contact_runbook.md`](docs/procedures/first_contact_runbook.md).

The monitor displays each burst of bytes (normally one frame) as hexadecimal plus printable ASCII and writes a UTC-stamped log (`data/logs/serial_<UTC>.log`). It does not create official weigh-in records. Port and baud rate default to `JJWS_SERIAL_PORT` / `JJWS_SERIAL_BAUDRATE` from `.env`. Exit codes: 0 stopped, 1 serial error, 2 usage/configuration error.

## Quality checks and tests

```bash
ruff check . && ruff format --check .   # style + docstrings
mypy                                    # strict typing
pytest                                  # automatic tests
```

Tests using simulated byte strings do not replace hardware acceptance tests with the actual indicator.
To run the opt-in real-device test (indicator in `Cont` mode, wiring verified):

```bash
JJWS_HARDWARE_TESTS=1 JJWS_SERIAL_PORT=/dev/ttyUSB0 pytest tests/acceptance -m hardware -s
```

Code conventions and the definition of done are in [`docs/CODING_STANDARDS.md`](docs/CODING_STANDARDS.md).

## Development sequence

1. Verify adapter, cable, pinout, serial settings and raw byte reception.
2. Capture real frames and validate the 14-byte frame assumptions.
3. Complete stable-reading and unit policy.
4. Implement competitor and tournament management.
5. Implement versioned competition rules.
6. Implement auditable weigh-in workflow.
7. Implement database, operator UI and public display.
8. Implement LAN synchronization and USB packages.
9. Complete security, backup, deployment and tournament acceptance testing.

## Privacy and safety

- Do not commit real competitor documents, photographs, databases, logs or credentials.
- Do not display identity-document numbers on the public screen.
- Apply Colombian personal-data requirements, including Law 1581 of 2012, where applicable.
- Do not use this software as a substitute for scale calibration, legal metrological verification or the tournament organizer's approved procedures.
- Do not use the system in a real competition until the acceptance checklist is complete.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).

## Disclaimer

JJWS is an independent software project and is not affiliated with, endorsed by, or certified by TEK, AJP, IBJJF or any other competition organization. Competition rules must be obtained from the relevant organization and configured with their applicable version.
