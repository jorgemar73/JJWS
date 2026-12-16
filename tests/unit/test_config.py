import os
from pathlib import Path

import pytest

from jjws.config import ConfigurationError, load_settings


def test_defaults_when_nothing_is_configured():
    settings = load_settings({})
    assert settings.environment == "development"
    assert (settings.host, settings.port) == ("127.0.0.1", 5000)
    assert settings.serial.port is None  # an unverified device is never assumed
    assert settings.serial.baudrate == 9600
    assert settings.database_url.startswith("sqlite:///")
    assert settings.database_url.endswith("/data/database/jjws.db")
    assert settings.log_dir == settings.data_dir / "logs"
    assert not settings.is_production
    assert settings.language == "es"  # operator interface defaults to Spanish


def test_values_are_read_from_the_mapping(tmp_path):
    settings = load_settings(
        {
            "JJWS_ENV": "Production",
            "JJWS_HOST": "0.0.0.0",
            "JJWS_PORT": "8080",
            "JJWS_DATA_DIR": str(tmp_path),
            "JJWS_SERIAL_PORT": " /dev/ttyUSB1 ",
            "JJWS_SERIAL_BAUDRATE": "4800",
            "JJWS_DATABASE_URL": "sqlite:///custom.db",
        }
    )
    assert settings.is_production
    assert (settings.host, settings.port) == ("0.0.0.0", 8080)
    assert settings.data_dir == tmp_path.resolve()
    assert settings.serial.port == "/dev/ttyUSB1"
    assert settings.serial.baudrate == 4800
    assert settings.database_url == "sqlite:///custom.db"


def test_blank_serial_port_means_not_chosen():
    assert load_settings({"JJWS_SERIAL_PORT": "  "}).serial.port is None


@pytest.mark.parametrize(
    "env",
    [
        {"JJWS_SERIAL_BAUDRATE": "115200"},
        {"JJWS_SERIAL_BAUDRATE": "fast"},
        {"JJWS_PORT": "0"},
        {"JJWS_PORT": "70000"},
        {"JJWS_PORT": "abc"},
        {"JJWS_ENV": "prod"},
    ],
)
def test_invalid_values_raise_a_clear_configuration_error(env):
    with pytest.raises(ConfigurationError):
        load_settings(env)


def test_dotenv_file_is_loaded_from_the_working_directory(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("JJWS_SERIAL_BAUDRATE=4800\nJJWS_PORT=6001\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(os, "environ", {})  # isolate: dotenv writes into os.environ
    settings = load_settings()
    assert (settings.serial.baudrate, settings.port) == (4800, 6001)


def test_real_environment_wins_over_dotenv(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("JJWS_SERIAL_BAUDRATE=4800\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(os, "environ", {"JJWS_SERIAL_BAUDRATE": "1200"})
    assert load_settings().serial.baudrate == 1200


def test_relative_data_dir_is_resolved_to_an_absolute_path(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert load_settings({"JJWS_DATA_DIR": "data"}).data_dir == Path(tmp_path, "data").resolve()


def test_language_can_be_switched_to_english():
    assert load_settings({"JJWS_LANGUAGE": " EN "}).language == "en"


def test_station_id_defaults_and_is_validated():
    assert load_settings({}).station_id == "station-1"
    assert load_settings({"JJWS_STATION_ID": " station-2 "}).station_id == "station-2"
    for bad in ("", "has space", "x" * 33, "ñ"):
        with pytest.raises(ConfigurationError):
            load_settings({"JJWS_STATION_ID": bad})


def test_move_up_threshold_defaults_to_one_kilogram_and_is_configurable():
    from decimal import Decimal

    assert load_settings({}).move_up_threshold == Decimal("1.00")
    assert load_settings({"JJWS_MOVE_UP_THRESHOLD": "0.75"}).move_up_threshold == Decimal("0.75")
    for bad in ("0", "-1", "abc", "1e3", "NaN"):
        with pytest.raises(ConfigurationError):
            load_settings({"JJWS_MOVE_UP_THRESHOLD": bad})
