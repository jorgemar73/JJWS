# Testing strategy

- `unit/`: isolated functions and classes.
- `integration/`: components together, using simulated serial input or a pseudo-terminal (POSIX).
- `system/`: complete application behaviour (empty until the workflow exists).
- `acceptance/`: operator-led tests with the real Rover 5 and scale; opt-in with
  `JJWS_HARDWARE_TESTS=1` (see the module docstring of `test_hardware_capture.py`).

Markers: `integration`, `hardware` (`--strict-markers` is on, so a typo fails).

The automatic tests use synthetic frames. They prove parser and policy behaviour only; they do
not prove the physical wiring, baud rate, the indicator's real output, calibration or
metrological accuracy. Traceability from protocol cases to tests: `docs/protocol/test_cases.md`.
