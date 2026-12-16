"""Raw serial monitor for a weighing indicator (Module 01).

Responsibility:
    Open the serial port, receive bytes, show them as hexadecimal + ASCII and keep a
    timestamped log. This module deliberately does NOT interpret weights, units or
    statuses and never creates official weigh-in records; that is the job of
    ``jjws.protocol`` and ``jjws.weighing``.

Typical use::

    jjws-serial-monitor --list-ports
    jjws-serial-monitor --port /dev/ttyUSB0 --baud 9600

Exit codes: 0 normal stop, 1 serial/OS error, 2 usage or configuration error.
"""

from __future__ import annotations

import argparse
import errno
import logging
import sys
import time
from collections.abc import Callable, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Final, Protocol

import serial
from serial.tools import list_ports

from jjws.config import ConfigurationError, Settings, load_settings
from jjws.hardware.serial_config import SUPPORTED_BAUDRATES, SerialSettings

BURST_GAP_SECONDS: Final = 0.05
"""Silence that marks the end of a burst of bytes (a frame is ~15 ms at 9600 bit/s)."""

MAX_BURST_BYTES: Final = 256
"""Upper bound for one displayed line, so a never-ending stream still prints."""

_POLL_SECONDS: Final = 0.005
_RAW_LOGGER_NAME: Final = "jjws.serial.raw"


class SerialPort(Protocol):
    """The small part of ``serial.Serial`` this module needs (also easy to fake in tests)."""

    @property
    def in_waiting(self) -> int:
        """Number of bytes already received and waiting to be read."""
        ...

    def read(self, size: int = 1) -> bytes:
        """Read up to ``size`` bytes, waiting at most the port timeout."""
        ...


def list_available_ports() -> list[str]:
    """Return one ``"device: description"`` line per serial port the OS detects."""
    return [f"{port.device}: {port.description}" for port in list_ports.comports()]


def format_bytes(data: bytes) -> str:
    """Return hexadecimal and printable-ASCII views of ``data`` (non-printables as ``.``)."""
    hex_text = " ".join(f"{byte:02X}" for byte in data)
    ascii_text = "".join(chr(byte) if 32 <= byte <= 126 else "." for byte in data)
    return f"HEX: {hex_text} | ASCII: {ascii_text}"


def create_raw_logger(log_dir: Path, now: datetime | None = None) -> tuple[logging.Logger, Path]:
    """Create a dedicated logger that writes UTC-stamped lines to a new capture file.

    A dedicated logger is used instead of ``logging.basicConfig`` so the monitor never
    reconfigures the host application's root logger.

    Args:
        log_dir: Folder for the capture file (created if missing).
        now: Timestamp used in the file name; defaults to the current UTC time.

    Returns:
        The logger and the path of the file it writes to.
    """
    log_dir.mkdir(parents=True, exist_ok=True)
    stamp = (now or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%SZ")
    log_path = log_dir / f"serial_{stamp}.log"

    logger = logging.getLogger(_RAW_LOGGER_NAME)
    close_raw_logger(logger)  # never stack handlers across runs
    logger.setLevel(logging.INFO)
    logger.propagate = False

    handler = logging.FileHandler(log_path, encoding="utf-8")
    formatter = logging.Formatter(
        "%(asctime)s.%(msecs)03dZ | %(message)s", datefmt="%Y-%m-%dT%H:%M:%S"
    )
    formatter.converter = time.gmtime  # UTC, as required for audit-grade evidence
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    return logger, log_path


def close_raw_logger(logger: logging.Logger) -> None:
    """Flush and detach every handler of ``logger``."""
    for handler in list(logger.handlers):
        handler.close()
        logger.removeHandler(handler)


def read_burst(
    connection: SerialPort,
    *,
    gap_seconds: float = BURST_GAP_SECONDS,
    max_bytes: int = MAX_BURST_BYTES,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> bytes:
    """Wait for data, then keep collecting until the line is quiet for ``gap_seconds``.

    Reading a single byte at a time splits every frame across several lines, which makes
    real captures hard to read. Grouping bytes into bursts shows a frame on one line
    without assuming anything about the protocol.

    Args:
        connection: An open serial port.
        gap_seconds: Silence that ends the burst.
        max_bytes: Hard cap on the burst size.
        clock: Monotonic clock (injectable for tests).
        sleep: Sleep function (injectable for tests).

    Returns:
        The collected bytes, or ``b""`` if nothing arrived before the port timeout.
    """
    first = connection.read(1)
    if not first:
        return b""

    burst = bytearray(first)
    quiet_since = clock()
    while len(burst) < max_bytes:
        waiting = connection.in_waiting
        if waiting:
            burst.extend(connection.read(min(waiting, max_bytes - len(burst))))
            quiet_since = clock()
        elif clock() - quiet_since >= gap_seconds:
            break
        else:
            sleep(_POLL_SECONDS)
    return bytes(burst)


def monitor(
    settings: SerialSettings,
    log_dir: Path,
    serial_factory: Callable[..., Any] = serial.Serial,
) -> None:
    """Open the port and display/log every received burst until interrupted.

    The port is opened *before* the log file is created, so a failed open leaves no
    empty log behind.

    Args:
        settings: Port parameters (``settings.port`` must be set).
        log_dir: Folder for the raw capture log.
        serial_factory: Callable that opens the port; replaced by a fake in tests.

    Raises:
        serial.SerialException: If the port cannot be opened or read.
        OSError: On low-level device failures, e.g. the adapter being unplugged.
        KeyboardInterrupt: When the operator presses Ctrl+C.
    """
    with serial_factory(**settings.pyserial_kwargs()) as connection:
        logger, log_path = create_raw_logger(log_dir)
        try:
            print(f"Opened {settings.port} at {settings.baudrate} bit/s, 8N1.")
            print(f"Raw data log: {log_path.resolve()}")
            print("Press Ctrl+C to stop. No official weigh-in records are created.")
            while True:
                data = read_burst(connection)
                if data:
                    message = format_bytes(data)
                    print(message)
                    logger.info(message)
        finally:
            close_raw_logger(logger)


def describe_serial_error(exc: BaseException) -> str:
    """Return an operator-friendly message, adding the ``dialout`` hint when relevant."""
    message = f"Serial communication error: {exc}"
    if getattr(exc, "errno", None) == errno.EACCES and sys.platform.startswith("linux"):
        message += (
            "\nHint (Linux): your user may not belong to the 'dialout' group. Run "
            "'sudo usermod -aG dialout $USER', then log out and back in."
        )
    return message


def build_parser(settings: Settings) -> argparse.ArgumentParser:
    """Build the command-line parser; defaults come from the loaded settings."""
    parser = argparse.ArgumentParser(description="JJWS raw serial monitor")
    parser.add_argument(
        "--port",
        default=settings.serial.port,
        help="Serial port, e.g. /dev/ttyUSB0 (default: JJWS_SERIAL_PORT)",
    )
    parser.add_argument(
        "--baud",
        type=int,
        default=settings.serial.baudrate,
        choices=SUPPORTED_BAUDRATES,
        help="Baud rate; must match the indicator's 'b' parameter",
    )
    parser.add_argument("--log-dir", type=Path, default=settings.log_dir, help="Capture log folder")
    parser.add_argument("--list-ports", action="store_true", help="List detected ports and exit")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Command-line entry point. Returns the process exit code."""
    try:
        settings = load_settings()
    except ConfigurationError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    args = build_parser(settings).parse_args(argv)

    if args.list_ports:
        ports = list_available_ports()
        print("\n".join(ports) if ports else "No serial ports detected.")
        return 0
    if not args.port:
        print("Specify --port (or JJWS_SERIAL_PORT), or use --list-ports.", file=sys.stderr)
        return 2

    serial_settings = SerialSettings(port=args.port, baudrate=args.baud)
    try:
        monitor(serial_settings, args.log_dir)
    except KeyboardInterrupt:
        print("\nSerial monitor stopped by operator.")
        return 0
    except (serial.SerialException, OSError) as exc:
        # pyserial's ``in_waiting`` does not wrap OSError, so it is caught here as well.
        print(describe_serial_error(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
