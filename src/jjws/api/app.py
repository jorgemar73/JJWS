"""Flask application factory placeholder."""
from flask import Flask

def create_app() -> Flask:
    app = Flask(__name__)
    @app.get("/health")
    def health():
        return {"status": "development", "application": "JJWS"}
    return app
