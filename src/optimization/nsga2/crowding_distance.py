"""NSGA-II Crowding Distance calculation with boundary preservation & zero-range guards."""

from typing import Dict, Sequence


def compute_crowding_distances(
    front_indices: Sequence[int],
    objectives_list: Sequence[Sequence[float]],
) -> Dict[int, float]:
    """Compute normalized crowding distance for every individual index in one Pareto front.

    Boundary rules:
    - Front size <= 2: all individuals receive math.inf.
    - For each objective dimension m:
      - Sort front ascending along objective m.
      - Extreme lowest and highest boundary indices receive math.inf.
      - Interior points accumulate (next_val - prev_val) / (max_val - min_val).
      - Zero range (max_val - min_val <= 1e-12) contributes 0.0 without division by zero.
    """
    k = len(front_indices)
    if k == 0:
        return {}
    if k <= 2:
        return {idx: float("inf") for idx in front_indices}

    distances: Dict[int, float] = {idx: 0.0 for idx in front_indices}
    n_obj = len(objectives_list[front_indices[0]])

    for m in range(n_obj):
        sorted_idxs = sorted(front_indices, key=lambda idx: float(objectives_list[idx][m]))
        min_v = float(objectives_list[sorted_idxs[0]][m])
        max_v = float(objectives_list[sorted_idxs[-1]][m])
        span = max_v - min_v

        distances[sorted_idxs[0]] = float("inf")
        distances[sorted_idxs[-1]] = float("inf")

        if span <= 1e-12:
            continue

        for pos in range(1, k - 1):
            idx = sorted_idxs[pos]
            if distances[idx] == float("inf"):
                continue
            prev_v = float(objectives_list[sorted_idxs[pos - 1]][m])
            next_v = float(objectives_list[sorted_idxs[pos + 1]][m])
            distances[idx] += (next_v - prev_v) / span

    return distances
