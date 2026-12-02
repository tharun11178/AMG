"""Event-driven simulation clock operating in minutes."""


class SimulationClock:
    """Maintains current simulation time (minutes) and prevents backward jumps."""

    def __init__(self, start_time: float = 0.0, unit: str = "minutes") -> None:
        if start_time < 0:
            raise ValueError(f"Simulation start_time must be >= 0, got {start_time}.")
        self._current_time: float = float(start_time)
        self.unit: str = unit

    @property
    def current_time(self) -> float:
        return self._current_time

    def advance_to(self, target_time: float) -> float:
        """Advance clock chronologically to target_time; rejects backward movement."""
        target = float(target_time)
        if target < self._current_time - 1e-9:
            raise ValueError(
                f"Invalid backward clock movement: current_time={self._current_time}, target_time={target}."
            )
        if target > self._current_time:
            self._current_time = target
        return self._current_time
