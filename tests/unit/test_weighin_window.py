from datetime import datetime, timedelta, timezone

import pytest

from jjws.weighin.window import WeighInWindow, WindowState

UTC = timezone.utc
OPEN = datetime(2026, 12, 5, 8, 0, tzinfo=UTC)
CLOSE = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)


@pytest.fixture
def window():
    return WeighInWindow(OPEN, CLOSE)


@pytest.mark.parametrize(
    ("offset_minutes", "state"),
    [
        (-1, WindowState.NOT_OPEN_YET),
        (0, WindowState.OPEN),
        (1, WindowState.OPEN),
        (239, WindowState.OPEN),
        (240, WindowState.CLOSED),
        (500, WindowState.CLOSED),
    ],
)
def test_the_window_is_open_at_the_start_and_closed_at_the_end(window, offset_minutes, state):
    assert window.state(OPEN + timedelta(minutes=offset_minutes)) is state


def test_is_open_follows_the_state(window):
    assert window.is_open(OPEN + timedelta(hours=1)) is True
    assert window.is_open(CLOSE) is False


def test_remaining_time_counts_down_and_never_goes_negative(window):
    assert window.remaining(OPEN) == timedelta(hours=4)
    assert window.remaining(CLOSE - timedelta(seconds=30)) == timedelta(seconds=30)
    assert window.remaining(CLOSE + timedelta(hours=2)) == timedelta(0)


def test_a_comparison_works_across_time_zones(window):
    bogota = timezone(timedelta(hours=-5))
    assert window.is_open(datetime(2026, 12, 5, 4, 0, tzinfo=bogota)) is True  # 09:00 UTC


def test_naive_datetimes_are_refused_everywhere(window):
    naive = datetime(2026, 12, 5, 9, 0)
    with pytest.raises(ValueError, match="timezone-aware"):
        WeighInWindow(naive, CLOSE)
    with pytest.raises(ValueError, match="timezone-aware"):
        window.state(naive)
    with pytest.raises(ValueError, match="timezone-aware"):
        window.remaining(naive)


def test_the_window_must_open_before_it_closes():
    with pytest.raises(ValueError, match="open before"):
        WeighInWindow(CLOSE, OPEN)
    with pytest.raises(ValueError, match="open before"):
        WeighInWindow(OPEN, OPEN)


def test_an_extension_returns_a_new_window_and_must_be_later(window):
    later = CLOSE + timedelta(hours=1)
    extended = window.extended_to(later)
    assert extended.closes_at == later
    assert window.closes_at == CLOSE  # the original is immutable
    assert extended.is_open(CLOSE + timedelta(minutes=30)) is True
    with pytest.raises(ValueError, match="later"):
        window.extended_to(CLOSE)
