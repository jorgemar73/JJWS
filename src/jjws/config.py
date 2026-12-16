"""Central application settings.

Values come from environment variables, optionally pre-loaded from a ``.env`` file.
Real environment variables always win over ``.env`` entries. Never store passwords or
production secrets in source code.

The ``.env`` file is searched from the *current working directory* upwards, so start JJWS
from the project folder (or export the variables) on the tournament computer.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from dotenv import find_dotenv, load_dotenv

from jjws.hardware.serial_config import DEFAULT_BAUDRATE, SerialSettings
from jjws.rules.weigh_in_verdict import DEFAULT_MOVE_UP_THRESHOLD

APP_NAME = "JJWS"
VALID_ENVIRONMENTS = ("development", "testing", "production")
SUPPORTED_LANGUAGES = ("es", "en")
DEFAULT_LANGUAGE = "es"
_STATION_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,32}")


class ConfigurationError(ValueError):
    """Raised when an environment variable holds an unusable value."""


@dataclass(frozen=True)
class Settings:
    """Immutable application settings built by :func:`load_settings`."""

    environment: str
    host: str
    port: int
    data_dir: Path
    database_url: str
    serial: SerialSettings
    language: str = DEFAULT_LANGUAGE
    station_id: str = "station-1"
    move_up_threshold: Decimal = DEFAULT_MOVE_UP_THRESHOLD
    app_name: str = APP_NAME

    @property
    def log_dir(self) -> Path:
        """Folder where raw serial captures and application logs are written."""
        return self.data_dir / "logs"

    @property
    def is_production(self) -> bool:
        """Whether production safeguards (e.g. Flask debug off) must apply."""
        return self.environment == "production"


def _read_int(env: Mapping[str, str], name: str, default: int) -> int:
    """Read an integer variable; blank or missing values fall back to ``default``."""
    raw = env.get(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigurationError(f"{name} must be an integer, got {raw!r}") from exc


def _default_database_url(data_dir: Path) -> str:
    """Build the SQLite URL for a database file on the local disk."""
    return f"sqlite:///{(data_dir / 'database' / 'jjws.db').as_posix()}"


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Build :class:`Settings` from the environment.

    Args:
        env: Mapping to read from. When ``None`` (normal use) a ``.env`` file is loaded
            first and ``os.environ`` is read. Pass a dict in tests to stay isolated.

    Returns:
        The validated settings.

    Raises:
        ConfigurationError: If a value is malformed or outside the documented range.
    """
    if env is None:
        load_dotenv(find_dotenv(usecwd=True), override=False)
        env = os.environ

    environment = env.get("JJWS_ENV", "development").strip().lower()
    if environment not in VALID_ENVIRONMENTS:
        raise ConfigurationError(
            f"JJWS_ENV must be one of {VALID_ENVIRONMENTS}, got {environment!r}"
        )

    language = env.get("JJWS_LANGUAGE", DEFAULT_LANGUAGE).strip().lower()
    if language not in SUPPORTED_LANGUAGES:
        raise ConfigurationError(
            f"JJWS_LANGUAGE must be one of {SUPPORTED_LANGUAGES}, got {language!r}"
        )

    station_id = env.get("JJWS_STATION_ID", "station-1").strip()
    if not _STATION_ID_PATTERN.fullmatch(station_id):
        raise ConfigurationError(
            f"JJWS_STATION_ID must be 1-32 letters, digits, '-' or '_', got {station_id!r}"
        )

    threshold_text = env.get("JJWS_MOVE_UP_THRESHOLD", "").strip()
    try:
        threshold = Decimal(threshold_text) if threshold_text else DEFAULT_MOVE_UP_THRESHOLD
        if not threshold.is_finite() or threshold <= 0 or "e" in threshold_text.lower():
            raise ValueError
    except (ArithmeticError, ValueError) as exc:
        raise ConfigurationError(
            f"JJWS_MOVE_UP_THRESHOLD must be a positive decimal, got {threshold_text!r}"
        ) from exc

    port = _read_int(env, "JJWS_PORT", 5000)
    if not 1 <= port <= 65535:
        raise ConfigurationError(f"JJWS_PORT must be between 1 and 65535, got {port}")

    data_dir = Path(env.get("JJWS_DATA_DIR", "data")).expanduser().resolve()
    baudrate = _read_int(env, "JJWS_SERIAL_BAUDRATE", DEFAULT_BAUDRATE)
    try:
        serial_settings = SerialSettings(
            port=env.get("JJWS_SERIAL_PORT", "").strip() or None,
            baudrate=baudrate,
        )
    except ValueError as exc:
        raise ConfigurationError(f"JJWS_SERIAL_BAUDRATE: {exc}") from exc

    return Settings(
        environment=environment,
        host=env.get("JJWS_HOST", "127.0.0.1").strip(),
        port=port,
        data_dir=data_dir,
        database_url=env.get("JJWS_DATABASE_URL", "").strip() or _default_database_url(data_dir),
        serial=serial_settings,
        language=language,
        station_id=station_id,
        move_up_threshold=threshold,
    )
