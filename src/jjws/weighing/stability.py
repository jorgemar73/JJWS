"""Optional extra stability filter (Module 03).

It can only make acceptance *stricter*: it never replaces the indicator's own stable
status. Its parameters have no default on purpose; the number of consecutive readings and
the tolerated variation must come from the organiser's policy, not from the programmer.
"""

from __future__ import annotations

from collections import deque
from decimal import Decimal

from jjws.protocol.frame import WeightFrame


class StabilityFilter:
    """Confirm stability only after N consecutive stable frames that agree with each other.

    Call :meth:`update` with every decoded frame; it returns ``True`` once the last
    ``consecutive_samples`` frames were all stable and within ``max_variation``.
    """

    def __init__(self, consecutive_samples: int, max_variation: Decimal) -> None:
        """Configure the filter.

        Args:
            consecutive_samples: Stable frames required in a row (at least 1).
            max_variation: Largest allowed difference between the highest and lowest weight
                in the window, in the frames' unit. ``Decimal("0")`` demands identical values.

        Raises:
            ValueError: If either argument is out of range.
        """
        if consecutive_samples < 1:
            raise ValueError("consecutive_samples must be at least 1")
        if max_variation < 0:
            raise ValueError("max_variation must not be negative")
        self.consecutive_samples = consecutive_samples
        self.max_variation = max_variation
        self._window: deque[WeightFrame] = deque(maxlen=consecutive_samples)

    def reset(self) -> None:
        """Forget all collected samples (call when the competitor or scale state changes)."""
        self._window.clear()

    def update(self, frame: WeightFrame) -> bool:
        """Register ``frame`` and report whether the weight is now confirmed stable.

        A non-stable frame, or a change of unit or weight type, restarts the window.
        """
        if not frame.is_stable:
            self.reset()
            return False
        if self._window and (
            frame.unit != self._window[-1].unit or frame.weight_type != self._window[-1].weight_type
        ):
            self.reset()

        self._window.append(frame)
        if len(self._window) < self.consecutive_samples:
            return False
        weights = [sample.weight for sample in self._window]
        return max(weights) - min(weights) <= self.max_variation
