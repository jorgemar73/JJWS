"""Weigh-in window: the period in which all athletes must be weighed (Module 06).

The federation sets one period for the whole weigh-in. Inside it an athlete may be weighed as many
times as needed (for example after losing water weight by exercising). When it closes, an athlete
who is over the limit does not compete. The window is *data of the tournament*, never a constant.

The interval is ``[opens_at, closes_at)``: weighing is allowed at the opening instant and refused
at the closing instant. Datetimes must be timezone-aware (store UTC). With two stations the
authoritative clock is the main computer's; a station working offline uses its own clock and the
records it produces are flagged for review on synchronisation
(see ``docs/weighin/near_limit_workflow.md``).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum


class WindowState(Enum):
    """Where ``now`` is relative to the window."""

    NOT_OPEN_YET = "not_open_yet"
    OPEN = "open"
    CLOSED = "closed"


@dataclass(frozen=True, slots=True)
class WeighInWindow:
    """An immutable weigh-in period.

    Raises:
        ValueError: If a datetime is naive or the window does not open before it closes.
    """

    opens_at: datetime
    closes_at: datetime

    def __post_init__(self) -> None:
        """Validate that both instants are timezone-aware and ordered."""
        if self.opens_at.tzinfo is None or self.closes_at.tzinfo is None:
            raise ValueError("Window datetimes must be timezone-aware")
        if self.opens_at >= self.closes_at:
            raise ValueError("The window must open before it closes")

    def state(self, now: datetime) -> WindowState:
        """Return the window state at ``now`` (which must be timezone-aware)."""
        if now.tzinfo is None:
            raise ValueError("now must be timezone-aware")
        if now < self.opens_at:
            return WindowState.NOT_OPEN_YET
        if now >= self.closes_at:
            return WindowState.CLOSED
        return WindowState.OPEN

    def is_open(self, now: datetime) -> bool:
        """Whether weighing is allowed at ``now``."""
        return self.state(now) is WindowState.OPEN

    def remaining(self, now: datetime) -> timedelta:
        """Time left before closing, never negative (useful for the on-screen countdown)."""
        if now.tzinfo is None:
            raise ValueError("now must be timezone-aware")
        return max(self.closes_at - now, timedelta(0))

    def extended_to(self, new_closes_at: datetime) -> WeighInWindow:
        """Return a window with a later closing time.

        An extension is a decision of the head referee and must be recorded as an audit event with
        a reason; this method only builds the new value.

        Raises:
            ValueError: If ``new_closes_at`` is not later than the current closing time.
        """
        if new_closes_at <= self.closes_at:
            raise ValueError("An extension must close later than the current window")
        return WeighInWindow(self.opens_at, new_closes_at)
