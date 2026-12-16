"""Competitor persistence interface (Module 04). NOT IMPLEMENTED YET.

Responsibility:
    All SQLAlchemy queries for competitors and registrations. Services never build SQL.

Planned API (names are proposals):
    ``add(competitor)``, ``get(competitor_id)``, ``find_by_registration_code(code)``,
    ``search(text, tournament_id)``.

Rules:
    * Depends on ``jjws.database`` sessions; one session per request/thread.
    * Searches by identity document must not log the searched value.
"""
