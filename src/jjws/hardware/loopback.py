"""Adapter self-test with a loop-back jumper (before touching the indicator).

Join **pin 2 (RXD) and pin 3 (TXD)** of the adapter's DB9 connector with a jumper wire. Every
byte the computer sends then comes straight back. If it does, the adapter, driver and port
permissions work, so any later silence is the indicator or its wiring, not the computer.

Usage::

    python scripts/adapter_loopback_test.py --port /dev/ttyUSB0
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from typing import Final, Protocol

import serial

from jjws.config import ConfigurationError, load_settings
from jjws.hardware.serial_config import SUPPORTED_BAUDRATES, SerialSettings

TEST_PATTERN: Final = bytes(range(0x20, 0x7F)) + b"\r\n"
"""Printable ASCII plus CR LF, the same character classes used by Rover 5 frames."""


class LoopbackPort(Protocol):
    """The subset of ``serial.Serial`` needed here."""

    def write(self, data: bytes, /) -> int | None:
        """Send bytes."""
        ...

    def read(self, size: int = 1, /) -> bytes:
        """Receive up to ``size`` bytes within the port timeout."""
        ...

    def reset_input_buffer(self) -> None:
        """Discard anything already received."""
        ...


def run_loopback(connection: LoopbackPort, pattern: bytes = TEST_PATTERN) -> bool:
    """Send ``pattern`` and report whether exactly the same bytes come back.

    Returns:
        ``True`` if the echo equals the pattern.
    """
    connection.reset_input_buffer()
    connection.write(pattern)
    return connection.read(len(pattern)) == pattern


def main(argv: Sequence[str] | None = None) -> int:
    """Command-line entry point. Exit codes: 0 pass, 1 fail/serial error, 2 usage error."""
    try:
        settings = load_settings()
    except ConfigurationError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2
    parser = argparse.ArgumentParser(description="USB-RS232 adapter loop-back self-test")
    parser.add_argument("--port", default=settings.serial.port)
    parser.add_argument("--baud", type=int, choices=SUPPORTED_BAUDRATES, default=9600)
    args = parser.parse_args(argv)
    if not args.port:
        print("Specify --port (or JJWS_SERIAL_PORT).", file=sys.stderr)
        return 2

    try:
        with serial.Serial(
            **SerialSettings(port=args.port, baudrate=args.baud).pyserial_kwargs()
        ) as port:
            passed = run_loopback(port)
    except (serial.SerialException, OSError) as exc:
        print(f"Serial communication error: {exc}", file=sys.stderr)
        return 1

    if passed:
        print("PASS: the adapter echoed every byte. Adapter, driver and permissions work.")
        return 0
    print(
        "FAIL: the echo did not match. Check that pins 2 and 3 are jumpered, "
        "the port name, and that the adapter is RS-232 (not TTL).",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
