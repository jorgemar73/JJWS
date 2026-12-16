import pytest

from jjws.hardware.serial_config import SUPPORTED_BAUDRATES, SerialSettings


def test_documented_rates_and_8n1():
    assert SUPPORTED_BAUDRATES == (1200, 2400, 4800, 9600)
    settings = SerialSettings(port="/dev/ttyUSB0")
    assert (settings.bytesize, settings.parity, settings.stopbits) == (8, "N", 1)


@pytest.mark.parametrize("baud", [0, 300, 19200, 115200])
def test_undocumented_baud_rate_is_rejected(baud):
    with pytest.raises(ValueError, match="Unsupported baud rate"):
        SerialSettings(baudrate=baud)


def test_timeout_must_be_positive():
    with pytest.raises(ValueError, match="timeout"):
        SerialSettings(timeout=0)


def test_pyserial_kwargs_require_a_port():
    with pytest.raises(ValueError, match="port"):
        SerialSettings().pyserial_kwargs()


def test_pyserial_kwargs_content():
    kwargs = SerialSettings(port="COM3", baudrate=4800).pyserial_kwargs()
    assert kwargs == {
        "port": "COM3",
        "baudrate": 4800,
        "bytesize": 8,
        "parity": "N",
        "stopbits": 1,
        "timeout": 0.5,
    }
