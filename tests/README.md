# Testing strategy

- `unit/`: isolated functions and classes.
- `integration/`: communication between software components, initially using simulated serial input.
- `system/`: complete application behavior.
- `acceptance/`: operator-led tests with the real Rover 5 and scale.

The included tests use synthetic frames. They prove basic parser behavior only; they do not prove the physical wiring, baud rate, actual device output, calibration or metrological accuracy.
