from jjws.api.app import create_app
from jjws.config import load_settings


def test_health_endpoint_reports_environment_and_exposes_nothing_else():
    app = create_app(load_settings({"JJWS_ENV": "testing"}))
    response = app.test_client().get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "testing", "application": "JJWS"}


def test_debug_mode_is_always_off():
    assert create_app(load_settings({})).config["DEBUG"] is False
