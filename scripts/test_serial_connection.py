"""Convenience wrapper that starts the JJWS raw serial monitor.

Usage:
    python scripts/test_serial_connection.py --port /dev/ttyUSB0 --baud 9600

The file name starts with ``test_`` for historical reasons, but it is NOT a pytest test:
``pyproject.toml`` restricts pytest to the ``tests/`` folder.
"""

from jjws.hardware.serial_connection import main

if __name__ == "__main__":
    raise SystemExit(main())
