"""Serial-port settings for the documented TEK Rover 5 RS-232 interface.

Source: TEK Rover 5 user manual, communication section (printed pp. 27-30).
This module is a leaf: it must not import other JJWS modules, so any layer can use it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Final

SUPPORTED_BAUDRATES: Final[tuple[int, ...]] = (1200, 2400, 4800, 9600)
"""Baud rates documented by the manual. Anything else is rejected."""

DEFAULT_BAUDRATE: Final = 9600
"""First rate to try during diagnosis. NOT a claim about the indicator's factory setting."""

BYTESIZE: Final = 8
PARITY: Final = "N"  # same value as serial.PARITY_NONE
STOPBITS: Final = 1
TIMEOUT_SECONDS: Final = 0.5
"""Maximum wait for the first byte of a read, so the program never blocks forever."""


@dataclass(frozen=True)
class SerialSettings:
    """Validated parameters needed to open the indicator's serial port.

    Attributes:
        port: Device name such as ``/dev/ttyUSB0``. ``None`` means "not chosen yet": the
            program must not guess a device that has not been verified.
        baudrate: One of ``SUPPORTED_BAUDRATES``. Must match the indicator's ``b`` parameter.
        bytesize: Data bits. The manual documents 8.
        parity: ``"N"`` (none). The manual documents no parity.
        stopbits: Stop bits. The manual documents 1.
        timeout: Seconds to wait for the first byte before a read returns empty.

    Raises:
        ValueError: If ``baudrate`` is not documented or ``timeout`` is not positive.
    """

    port: str | None = None
    baudrate: int = DEFAULT_BAUDRATE
    bytesize: int = BYTESIZE
    parity: str = PARITY
    stopbits: int = STOPBITS
    timeout: float = TIMEOUT_SECONDS

    def __post_init__(self) -> None:
        """Reject values the Rover 5 manual does not document."""
        if self.baudrate not in SUPPORTED_BAUDRATES:
            raise ValueError(
                f"Unsupported baud rate {self.baudrate}; documented rates: {SUPPORTED_BAUDRATES}"
            )
        if self.timeout <= 0:
            raise ValueError("timeout must be greater than zero")

    def pyserial_kwargs(self) -> dict[str, Any]:
        """Return keyword arguments for ``serial.Serial``; ``port`` is required."""
        if not self.port:
            raise ValueError("A serial port must be selected before opening the connection")
        return {
            "port": self.port,
            "baudrate": self.baudrate,
            "bytesize": self.bytesize,
            "parity": self.parity,
            "stopbits": self.stopbits,
            "timeout": self.timeout,
        }
