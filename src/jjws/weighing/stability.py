"""Optional additional stability filter.

Do not use this filter as a substitute for the indicator's own stable status.
A tournament policy must define the required number of consecutive readings
and the permitted variation before this component is enabled.
"""

class StabilityFilter:
    def __init__(self, consecutive_samples: int = 3):
        if consecutive_samples < 1:
            raise ValueError("consecutive_samples must be at least 1")
        self.consecutive_samples = consecutive_samples
        self._samples = []

    def reset(self) -> None:
        self._samples.clear()
