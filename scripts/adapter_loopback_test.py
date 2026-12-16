"""Run the USB-RS232 adapter loop-back self-test (see ``jjws.hardware.loopback``).

Usage:
    python scripts/adapter_loopback_test.py --port /dev/ttyUSB0
"""

from jjws.hardware.loopback import main

if __name__ == "__main__":
    raise SystemExit(main())
