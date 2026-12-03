"""Serial monitor for receiving raw bytes from a weighing indicator.

This module deliberately does not interpret weight values or create official records.
"""
from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path

import serial
from serial.tools import list_ports

from jjws.hardware.serial_config import (
    BYTESIZE, PARITY, STOPBITS, TIMEOUT_SECONDS, SUPPORTED_BAUDRATES
)


def list_available_ports() -> None:
    """Print serial ports detected by the operating system."""
    ports = list(list_ports.comports())
    if not ports:
        print("No serial ports detected.")
        return
    for port in ports:
        print(f"{port.device}: {port.description}")


def configure_logging(log_dir: Path) -> Path:
    """Create a timestamped raw-data log file."""
    log_dir.mkdir(parents=True, exist_ok=True)
    filename = f"serial_{datetime.now():%Y%m%d_%H%M%S}.log"
    log_path = log_dir / filename
    logging.basicConfig(
        filename=log_path,
        level=logging.INFO,
        format="%(asctime)s | %(message)s",
        force=True,
    )
    return log_path


def format_bytes(data: bytes) -> str:
    """Return hexadecimal and printable-ASCII representations of received bytes."""
    hex_text = " ".join(f"{byte:02X}" for byte in data)
    ascii_text = "".join(chr(byte) if 32 <= byte <= 126 else "." for byte in data)
    return f"HEX: {hex_text} | ASCII: {ascii_text}"


def monitor(port: str, baudrate: int, log_dir: Path) -> None:
    """Open the serial port and display/log all received bytes."""
    log_path = configure_logging(log_dir)
    print(f"Opening {port} at {baudrate} bit/s, 8N1.")
    print(f"Raw data log: {log_path}")
    print("Press Ctrl+C to stop. No official weigh-in records are created.")

    try:
        with serial.Serial(
            port=port,
            baudrate=baudrate,
            bytesize=BYTESIZE,
            parity=PARITY,
            stopbits=STOPBITS,
            timeout=TIMEOUT_SECONDS,
        ) as connection:
            while True:
                # Read currently buffered bytes; if none are waiting, read one byte
                # and let the configured timeout prevent an indefinite block.
                waiting = connection.in_waiting
                data = connection.read(waiting if waiting > 0 else 1)
                if data:
                    message = format_bytes(data)
                    print(message)
                    logging.info(message)
    except KeyboardInterrupt:
        print("\nSerial monitor stopped by operator.")
    except serial.SerialException as exc:
        print(f"Serial communication error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="JJWS raw serial monitor")
    parser.add_argument("--port", help="Serial port, e.g. /dev/ttyUSB0")
    parser.add_argument("--baud", type=int, default=9600, choices=SUPPORTED_BAUDRATES)
    parser.add_argument("--log-dir", type=Path, default=Path("data/logs"))
    parser.add_argument("--list-ports", action="store_true")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.list_ports:
        list_available_ports()
        return
    if not args.port:
        print("Specify --port or use --list-ports.", file=sys.stderr)
        raise SystemExit(2)
    monitor(args.port, args.baud, args.log_dir)


if __name__ == "__main__":
    main()
