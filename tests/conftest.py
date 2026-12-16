"""Shared pytest fixtures."""

from __future__ import annotations

from collections.abc import Callable

import pytest


@pytest.fixture
def frame_factory() -> Callable[..., bytes]:
    """Return a function that builds a raw 14-byte Rover 5 frame.

    The layout follows the manual: ``>`` + status + type + 7 weight chars + 2 unit chars
    + CR + LF. ``number`` is right-aligned to 7 characters and ``unit`` padded to 2.
    """

    def build(
        status: str = "S",
        weight_type: str = "G",
        number: str = "75.0",
        unit: str = "kg",
    ) -> bytes:
        field = number.rjust(7)
        assert len(field) == 7, "weight field must be 7 characters"
        assert len(unit) == 2, "unit field must be 2 characters (pad single-char units)"
        return f">{status}{weight_type}{field}{unit}\r\n".encode("latin-1")

    return build


@pytest.fixture
def ruleset_factory():
    """Return a function that builds a small, valid, approved ruleset for tests."""
    from datetime import datetime, timezone
    from decimal import Decimal

    from jjws.rules.models import (
        AgeBasis,
        Category,
        RuleSet,
        RuleSetStatus,
        WeightClassLimit,
    )

    def build(**overrides):
        classes = tuple(
            WeightClassLimit(name, None if limit is None else Decimal(limit))
            for name, limit in (
                ("Up to 48", "48.00"),
                ("Up to 52", "52.00"),
                ("Up to 57", "57.00"),
                ("Up to 60", "60.00"),
                ("Over 60", None),
            )
        )
        category = Category(
            name="Adult F",
            classes=classes,
            sex="female",
            age_min=18,
            age_max=29,
            belts=frozenset({"white", "blue"}),
            modality="no_gi",
        )
        values = {
            "ruleset_id": "test-2026",
            "version": "1.0",
            "organizer": "Test Federation",
            "source": "unit-test fixture",
            "weight_unit": "kg",
            "age_basis": AgeBasis.EXACT,
            "categories": (category,),
            "status": RuleSetStatus.APPROVED,
            "approved_by": "tester",
            "approved_at": datetime(2026, 1, 1, tzinfo=timezone.utc),
        }
        values.update(overrides)
        return RuleSet(**values)

    return build
