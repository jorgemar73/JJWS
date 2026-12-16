"""List the serial ports detected by the operating system.

Usage:
    python scripts/check_serial_ports.py
"""

from jjws.hardware.serial_connection import list_available_ports


def main() -> int:
    """Print the detected ports; return the process exit code."""
    ports = list_available_ports()
    print("\n".join(ports) if ports else "No serial ports detected.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
