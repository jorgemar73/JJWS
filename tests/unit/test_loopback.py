import serial

from jjws.hardware import loopback


def test_passes_when_the_bytes_come_back_identical():
    port = serial.serial_for_url("loop://", timeout=1)  # pyserial's built-in echo port
    assert loopback.run_loopback(port) is True


def test_fails_when_nothing_comes_back():
    class Silent:
        def reset_input_buffer(self): ...
        def write(self, data):
            return len(data)

        def read(self, size=1):
            return b""

    assert loopback.run_loopback(Silent()) is False


def test_fails_when_the_echo_is_corrupted():
    class Noisy:
        def reset_input_buffer(self): ...
        def write(self, data):
            return len(data)

        def read(self, size=1):
            return b"x" * size

    assert loopback.run_loopback(Noisy()) is False


def test_main_requires_a_port(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("JJWS_SERIAL_PORT", raising=False)
    assert loopback.main([]) == 2
    assert "--port" in capsys.readouterr().err


def test_main_reports_a_missing_device(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert loopback.main(["--port", "/dev/ttyDOES_NOT_EXIST"]) == 1
    assert "Serial communication error" in capsys.readouterr().err
