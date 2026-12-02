"""Configurable termination criteria for Phase 11 Genetic Algorithm."""

import time
from typing import Optional, Tuple


class TerminationChecker:
    """Evaluates generation limit, elapsed runtime limit, and stagnation patience."""

    def __init__(
        self,
        max_generations: int,
        max_runtime_seconds: Optional[float] = None,
        no_improvement_patience: Optional[int] = None,
        convergence_tolerance: float = 1e-6,
    ) -> None:
        self.max_generations = int(max_generations)
        self.max_runtime_seconds = max_runtime_seconds
        self.no_improvement_patience = no_improvement_patience
        self.convergence_tolerance = float(convergence_tolerance)
        self.start_time = time.perf_counter()
        self.best_seen: Optional[float] = None
        self.stagnant_generations = 0

    def update_best(self, current_best_obj: float) -> None:
        if self.best_seen is None or (self.best_seen - current_best_obj) > self.convergence_tolerance:
            self.best_seen = current_best_obj
            self.stagnant_generations = 0
        else:
            self.stagnant_generations += 1

    def should_stop(self, current_generation: int) -> Tuple[bool, str]:
        if current_generation >= self.max_generations:
            return True, "max_generations_reached"
        if self.max_runtime_seconds is not None:
            if (time.perf_counter() - self.start_time) >= self.max_runtime_seconds:
                return True, "max_runtime_seconds_reached"
        if self.no_improvement_patience is not None:
            if self.stagnant_generations >= self.no_improvement_patience:
                return True, "convergence_patience_reached"
        return False, "continue"
