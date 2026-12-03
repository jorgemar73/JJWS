"""Competitor domain model placeholder."""
from dataclasses import dataclass

@dataclass
class Competitor:
    id: str
    registration_code: str
    first_name: str
    last_name: str
    belt: str | None = None
    team: str | None = None
    photo_path: str | None = None
