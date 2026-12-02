"""Pareto dominance relations and Deb et al. Fast Non-Dominated Sorting (minimization)."""

from typing import List, Sequence, Tuple


def dominates(
    obj_a: Sequence[float],
    obj_b: Sequence[float],
    feasible_a: bool = True,
    feasible_b: bool = True,
    tol: float = 1e-9,
) -> bool:
    """Return True iff schedule A strictly dominates schedule B under feasibility-first minimization.

    Feasibility-first rule (Deb constraint-domination):
    1. Any feasible solution dominates any infeasible solution.
    2. If both are feasible (or equal feasibility), A dominates B iff A[m] <= B[m] for all m
       and A[m] < B[m] for at least one objective m.
    """
    if feasible_a and not feasible_b:
        return True
    if not feasible_a and feasible_b:
        return False

    no_worse = all(float(a) <= float(b) + tol for a, b in zip(obj_a, obj_b))
    if not no_worse:
        return False
    strictly_better = any(float(a) < float(b) - tol for a, b in zip(obj_a, obj_b))
    return strictly_better


def fast_non_dominated_sort(
    objectives_list: Sequence[Sequence[float]],
    feasible_flags: Sequence[bool] | None = None,
) -> Tuple[List[List[int]], List[int]]:
    """Assign 1-based non-domination ranks (Front 1 = Pareto non-dominated) to all individuals."""
    n = len(objectives_list)
    if n == 0:
        return [], []

    feas = list(feasible_flags) if feasible_flags is not None else [True] * n
    if len(feas) != n:
        raise ValueError("feasible_flags length must match objectives_list length.")

    domination_sets: List[List[int]] = [[] for _ in range(n)]
    domination_counts: List[int] = [0] * n
    ranks: List[int] = [0] * n
    fronts: List[List[int]] = [[]]

    for p in range(n):
        for q in range(n):
            if p == q:
                continue
            if dominates(objectives_list[p], objectives_list[q], feas[p], feas[q]):
                domination_sets[p].append(q)
            elif dominates(objectives_list[q], objectives_list[p], feas[q], feas[p]):
                domination_counts[p] += 1
        if domination_counts[p] == 0:
            ranks[p] = 1
            fronts[0].append(p)

    front_idx = 0
    while front_idx < len(fronts) and fronts[front_idx]:
        next_front: List[int] = []
        for p in fronts[front_idx]:
            for q in domination_sets[p]:
                domination_counts[q] -= 1
                if domination_counts[q] == 0:
                    ranks[q] = front_idx + 2
                    next_front.append(q)
        front_idx += 1
        if next_front:
            fronts.append(next_front)

    return fronts, ranks
