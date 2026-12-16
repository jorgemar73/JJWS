"""Flask application factory (Module 09).

Currently exposes only ``/health``. Authentication, schemas and sync routes are still
placeholders, so the app must not be exposed to a network yet.
"""

from __future__ import annotations

from flask import Flask

from jjws.config import Settings, load_settings


def create_app(settings: Settings | None = None) -> Flask:
    """Create the Flask application.

    Args:
        settings: Application settings; loaded from the environment when omitted.

    Returns:
        A configured Flask app. ``DEBUG`` is always off: the Werkzeug debugger allows remote
        code execution and must never run on a tournament computer.
    """
    settings = settings or load_settings()
    app = Flask(__name__)
    app.config["JJWS_SETTINGS"] = settings
    app.config["DEBUG"] = False

    @app.get("/health")
    def health() -> dict[str, str]:
        """Report that the process is alive (no personal or scale data is exposed)."""
        return {"status": settings.environment, "application": settings.app_name}

    return app
