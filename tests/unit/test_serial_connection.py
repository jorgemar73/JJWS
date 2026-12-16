import logging
from datetime import datetime, timezone

import pytest
import serial

from jjws.hardware import serial_connection as sc
from jjws.hardware.serial_config import SerialSettings


class FakePort:
    """Minimal serial port: ``arrivals`` is a list of byte chunks that 'arrive' over time."""

    def __init__(self, arrivals, then=None):
        self._pending = bytearray()
        self._arrivals = list(arrivals)
        self._then = then
        self.closed = False

    @property
    def in_waiting(self):
        if self._arrivals and not self._pending:
            self._pending.extend(self._arrivals.pop(0))
        return len(self._pending)

    def read(self, size=1):
        if not self._pending and self._arrivals:
            self._pending.extend(self._arrivals.pop(0))
        if not self._pending:
            if self._then is not None:
                raise self._then
            return b""
        chunk = bytes(self._pending[:size])
        del self._pending[:size]
        return chunk

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self.closed = True


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def test_format_bytes_shows_hex_and_printable_ascii():
    assert sc.format_bytes(b">SG\r\n") == "HEX: 3E 53 47 0D 0A | ASCII: >SG.."


def test_read_burst_returns_empty_when_nothing_arrives():
    assert sc.read_burst(FakePort([])) == b""


def test_read_burst_groups_a_whole_frame_into_one_line():
    clock = FakeClock()
    port = FakePort([b">", b"SG   75.0kg", b"\r\n"])
    assert sc.read_burst(port, clock=clock, sleep=clock.sleep) == b">SG   75.0kg\r\n"


def test_read_burst_stops_at_the_cap_on_an_endless_stream():
    clock = FakeClock()
    port = FakePort([b"x" * 50] * 100)
    assert len(sc.read_burst(port, max_bytes=120, clock=clock, sleep=clock.sleep)) == 120


def test_list_available_ports_formats_each_port(monkeypatch):
    class P:
        def __init__(self, device, description):
            self.device, self.description = device, description

    monkeypatch.setattr(sc.list_ports, "comports", lambda: [P("/dev/ttyUSB0", "FTDI")])
    assert sc.list_available_ports() == ["/dev/ttyUSB0: FTDI"]


def test_raw_logger_writes_utc_lines_and_leaves_the_root_logger_alone(tmp_path):
    root_handlers = list(logging.getLogger().handlers)
    stamp = datetime(2026, 12, 3, 12, 30, 5, tzinfo=timezone.utc)
    logger, path = sc.create_raw_logger(tmp_path / "nested", now=stamp)
    logger.info("HEX: 3E")
    sc.close_raw_logger(logger)
    assert path.name == "serial_20261203T123005Z.log"
    assert path.read_text().rstrip().endswith("Z | HEX: 3E")
    assert logging.getLogger().handlers == root_handlers


def test_creating_the_logger_twice_does_not_duplicate_lines(tmp_path):
    sc.create_raw_logger(tmp_path)
    logger, path = sc.create_raw_logger(tmp_path, now=datetime(2030, 1, 1, tzinfo=timezone.utc))
    logger.info("once")
    sc.close_raw_logger(logger)
    assert path.read_text().count("once") == 1


def test_monitor_prints_logs_and_closes_the_port(tmp_path, capsys):
    port = FakePort([b">SG   75.0kg\r\n"], then=KeyboardInterrupt())
    settings = SerialSettings(port="/dev/fake")
    with pytest.raises(KeyboardInterrupt):
        sc.monitor(settings, tmp_path, serial_factory=lambda **_: port)
    assert port.closed
    assert "HEX: 3E 53 47" in capsys.readouterr().out
    (log_file,) = tmp_path.glob("serial_*.log")
    assert "HEX: 3E 53 47" in log_file.read_text()


def test_failed_open_leaves_no_empty_log_file(tmp_path):
    def broken(**_):
        raise serial.SerialException("could not open port")

    with pytest.raises(serial.SerialException):
        sc.monitor(SerialSettings(port="/dev/fake"), tmp_path, serial_factory=broken)
    assert list(tmp_path.glob("*")) == []


# ------------------------------------------------------------------- main()
@pytest.fixture
def clean_env(tmp_path, monkeypatch):
    """Run main() without a real .env or JJWS_* variables."""
    monkeypatch.chdir(tmp_path)
    for name in ("JJWS_SERIAL_PORT", "JJWS_SERIAL_BAUDRATE", "JJWS_DATA_DIR"):
        monkeypatch.delenv(name, raising=False)


def test_main_lists_ports(clean_env, monkeypatch, capsys):
    monkeypatch.setattr(sc, "list_available_ports", lambda: ["/dev/ttyUSB0: FTDI"])
    assert sc.main(["--list-ports"]) == 0
    assert "/dev/ttyUSB0: FTDI" in capsys.readouterr().out


def test_main_reports_when_no_ports_exist(clean_env, monkeypatch, capsys):
    monkeypatch.setattr(sc, "list_available_ports", list)
    assert sc.main(["--list-ports"]) == 0
    assert "No serial ports detected." in capsys.readouterr().out


def test_main_without_a_port_is_a_usage_error(clean_env, capsys):
    assert sc.main([]) == 2
    assert "--port" in capsys.readouterr().err


def test_main_rejects_undocumented_baud_rates(clean_env):
    with pytest.raises(SystemExit) as exc:
        sc.main(["--port", "/dev/x", "--baud", "115200"])
    assert exc.value.code == 2


def test_main_reports_bad_configuration(clean_env, monkeypatch, capsys):
    monkeypatch.setenv("JJWS_SERIAL_BAUDRATE", "fast")
    assert sc.main(["--list-ports"]) == 2
    assert "Configuration error" in capsys.readouterr().err


def test_main_uses_the_port_from_the_environment(clean_env, monkeypatch):
    seen = {}
    monkeypatch.setenv("JJWS_SERIAL_PORT", "/dev/ttyUSB7")
    monkeypatch.setattr(sc, "monitor", lambda settings, log_dir: seen.update(port=settings.port))
    assert sc.main([]) == 0
    assert seen["port"] == "/dev/ttyUSB7"


def test_main_stops_cleanly_on_ctrl_c(clean_env, monkeypatch, capsys):
    def interrupted(settings, log_dir):
        raise KeyboardInterrupt

    monkeypatch.setattr(sc, "monitor", interrupted)
    assert sc.main(["--port", "/dev/x"]) == 0
    assert "stopped by operator" in capsys.readouterr().out


@pytest.mark.parametrize("error", [serial.SerialException("gone"), OSError(5, "I/O error")])
def test_main_turns_device_errors_into_exit_code_1(clean_env, monkeypatch, capsys, error):
    def failing(settings, log_dir):
        raise error

    monkeypatch.setattr(sc, "monitor", failing)
    assert sc.main(["--port", "/dev/x"]) == 1
    assert "Serial communication error" in capsys.readouterr().err


def test_permission_denied_adds_the_dialout_hint():
    message = sc.describe_serial_error(serial.SerialException(13, "Permission denied"))
    assert "dialout" in message
    assert "dialout" not in sc.describe_serial_error(serial.SerialException("other"))


def test_dialout_hint_is_only_shown_on_linux(monkeypatch):
    error = serial.SerialException(13, "Permission denied")
    monkeypatch.setattr(sc.sys, "platform", "win32")
    assert "dialout" not in sc.describe_serial_error(error)
    monkeypatch.setattr(sc.sys, "platform", "linux")
    assert "dialout" in sc.describe_serial_error(error)
