"""Multi-objective indicators (exact 4D Hypervolume, Spacing, GD, IGD) with explicit reference docs."""

import math
from typing import Any, Dict, List, Sequence, Tuple

from src.optimization.nsga2.non_dominated_sorting import dominates


def _filter_nondominated(points: Sequence[Sequence[float]]) -> List[Tuple[float, ...]]:
    """Return unique non-dominated tuples sorted by coordinate 0."""
    unique = sorted({tuple(float(v) for v in p) for p in points})
    nd: List[Tuple[float, ...]] = []
    for p in unique:
        if not any(dominates(q, p) for q in unique if q != p):
            nd.append(p)
    return nd


def _hv_recursive(points: Sequence[Sequence[float]], ref: Sequence[float]) -> float:
    """Exact deterministic multi-dimensional Hypervolume by Slicing Objectives (minimization)."""
    m = len(ref)
    clipped = [tuple(float(v) for v in p) for p in points if all(float(p[d]) < float(ref[d]) - 1e-12 for d in range(m))]
    nd = _filter_nondominated(clipped)
    if not nd:
        return 0.0
    if m == 1:
        return float(ref[0]) - min(p[0] for p in nd)

    nd_sorted = sorted(nd, key=lambda p: p[0])
    total_hv = 0.0
    n = len(nd_sorted)
    for i in range(n):
        x_curr = nd_sorted[i][0]
        x_next = nd_sorted[i + 1][0] if i + 1 < n else float(ref[0])
        dx = x_next - x_curr
        if dx <= 1e-12:
            continue
        sub_pts = [p[1:] for p in nd_sorted[: i + 1]]
        sub_hv = _hv_recursive(sub_pts, ref[1:])
        total_hv += dx * sub_hv
    return total_hv


def compute_normalized_hypervolume_4d(
    front_objectives: Sequence[Sequence[float]],
    ideal_bounds: Tuple[float, float, float, float],
    nadir_ref: Tuple[float, float, float, float],
) -> float:
    """Scale objectives into [0, 1]^4 via documented (ideal_bounds, nadir_ref) and return exact 4D HV."""
    if not front_objectives:
        return 0.0

    scaled: List[Tuple[float, float, float, float]] = []
    for obj in front_objectives:
        coords = []
        inside = True
        for m in range(4):
            span = max(1e-9, nadir_ref[m] - ideal_bounds[m])
            val = (float(obj[m]) - ideal_bounds[m]) / span
            if val >= 1.0 - 1e-12:
                inside = False
            coords.append(max(0.0, val))
        if inside:
            scaled.append((coords[0], coords[1], coords[2], coords[3]))

    if not scaled:
        return 0.0
    return round(_hv_recursive(scaled, (1.0, 1.0, 1.0, 1.0)), 6)


def compute_spacing(
    front_objectives: Sequence[Sequence[float]],
    ideal_bounds: Tuple[float, float, float, float],
    nadir_ref: Tuple[float, float, float, float],
) -> float:
    """Schott Spacing indicator (normalized L1 nearest-neighbor std; 0 = perfectly uniform spread)."""
    k = len(front_objectives)
    if k < 2:
        return 0.0

    norm_pts = [
        [
            (float(o[m]) - ideal_bounds[m]) / max(1e-9, nadir_ref[m] - ideal_bounds[m])
            for m in range(len(ideal_bounds))
        ]
        for o in front_objectives
    ]

    min_dists: List[float] = []
    for i in range(k):
        best_d = float("inf")
        for j in range(k):
            if i == j:
                continue
            d = sum(abs(norm_pts[i][m] - norm_pts[j][m]) for m in range(len(ideal_bounds)))
            if d < best_d:
                best_d = d
        min_dists.append(best_d)

    d_bar = sum(min_dists) / k
    variance = sum((d - d_bar) ** 2 for d in min_dists) / max(1, k - 1)
    return round(math.sqrt(variance), 6)


def compute_gd_and_igd(
    front_objectives: Sequence[Sequence[float]],
    reference_front: Sequence[Sequence[float]],
    ideal_bounds: Tuple[float, float, float, float],
    nadir_ref: Tuple[float, float, float, float],
) -> Dict[str, Any]:
    """Compute normalized Generational Distance (GD) and Inverted GD (IGD) vs an empirical reference front."""
    if not front_objectives or not reference_front:
        return {"gd": None, "igd": None}

    def _norm(o: Sequence[float]) -> List[float]:
        return [
            (float(o[m]) - ideal_bounds[m]) / max(1e-9, nadir_ref[m] - ideal_bounds[m])
            for m in range(len(ideal_bounds))
        ]

    n_sol = [_norm(o) for o in front_objectives]
    n_ref = [_norm(o) for o in reference_front]

    def _euclid(a: Sequence[float], b: Sequence[float]) -> float:
        return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))

    gd_vals = [min(_euclid(s, r) for r in n_ref) for s in n_sol]
    igd_vals = [min(_euclid(r, s) for s in n_sol) for r in n_ref]
    gd = math.sqrt(sum(d * d for d in gd_vals) / len(gd_vals))
    igd = math.sqrt(sum(d * d for d in igd_vals) / len(igd_vals))
    return {"gd": round(gd, 6), "igd": round(igd, 6)}
