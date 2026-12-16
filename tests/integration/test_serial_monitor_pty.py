"""Run the real monitor against a pseudo-terminal that behaves like a serial port (POSIX)."""

import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(sys.platform == "win32", reason="pseudo-terminals are POSIX only"),
]

SRC = Path(__file__).resolve().parents[2] / "src"


def test_monitor_captures_frames_then_reports_the_unplugged_adapter(tmp_path, frame_factory):
    import pty

    master, slave = pty.openpty()
    env = {**os.environ, "PYTHONPATH": str(SRC)}
    env.pop("JJWS_SERIAL_PORT", None)
    process = subprocess.Popen(
        [
            sys.executable,
            "-u",
            "-m",
            "jjws.hardware.serial_connection",
            "--port",
            os.ttyname(slave),
            "--log-dir",
            str(tmp_path / "logs"),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
        cwd=tmp_path,
    )
    try:
        # pyserial flushes the input buffer when it opens the port, so start "transmitting"
        # only after the monitor says the port is open.
        for line in process.stdout:
            if line.startswith("Press Ctrl+C"):
                break
        for _ in range(3):
            os.write(master, frame_factory())
            time.sleep(0.2)
        time.sleep(0.2)
        os.close(master)  # simulate unplugging the adapter
        os.close(slave)
        stdout, stderr = process.communicate(timeout=20)
    finally:
        process.kill()

    assert process.returncode == 1, stderr
    assert "Serial communication error" in stderr
    lines = [ln for ln in stdout.splitlines() if ln.startswith("HEX:")]
    assert len(lines) == 3
    assert all(ln.endswith("0D 0A | ASCII: >SG   75.0kg..") for ln in lines)
    (log_file,) = (tmp_path / "logs").glob("serial_*.log")
    assert log_file.read_text().count("HEX: 3E 53 47") == 3
