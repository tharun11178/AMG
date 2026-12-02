"""Pareto front extraction verifying feasibility, non-dominance, and deduplication."""

from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

from src.optimization.nsga2.crowding_distance import compute_crowding_distances
from src.optimization.nsga2.non_dominated_sorting import dominates, fast_non_dominated_sort
from src.optimization.nsga2.objective_evaluator import NSGA2Individual


@dataclass
class ParetoSolution:
    """Validated non-dominated solution ready for reporting, reconstruction, & decision support."""

    solution_id: str
    experiment_id: str
    individual: NSGA2Individual
    makespan: float
    total_tardiness: float
    total_cost: float
    total_energy: float
    feasibility: bool
    rank: int
    crowding_distance: float

    def to_summary_dict(self) -> Dict[str, object]:
        m = self.individual.metrics
        return {
            "solution_id": self.solution_id,
            "experiment_id": self.experiment_id,
            "makespan": self.makespan,
            "total_tardiness": self.total_tardiness,
            "total_cost": self.total_cost,
            "total_energy": self.total_energy,
            "machine_utilization_pct": m.machine_utilization_pct,
            "total_idle_time": m.total_idle_time,
            "on_time_orders": m.on_time_orders,
            "tardy_orders": m.tardy_orders,
            "feasibility": self.feasibility,
            "rank": self.rank,
            "crowding_distance": "inf"
            if self.crowding_distance == float("inf")
            else round(self.crowding_distance, 4),
        }


def extract_pareto_front(
    population: List[NSGA2Individual],
    experiment_id: str,
    deduplicate_by_objectives: bool = True,
) -> List[ParetoSolution]:
    """Filter strictly feasible individuals, extract Rank-1 non-dominated front, and verify invariants."""
    feasible = [ind for ind in population if ind.is_feasible]
    if not feasible:
        return []

    objs = [ind.objectives for ind in feasible]
    fronts, ranks = fast_non_dominated_sort(objs, [True] * len(feasible))
    if not fronts or not fronts[0]:
        return []

    rank1_indices = fronts[0]
    dists = compute_crowding_distances(rank1_indices, objs)

    unique_inds: List[NSGA2Individual] = []
    seen_obj_keys: Set[Tuple[float, float, float, float]] = set()
    seen_sigs: Set[Tuple] = set()

    # Order deterministically by makespan, cost, energy, tardiness
    ordered_indices = sorted(rank1_indices, key=lambda idx: objs[idx])
    for idx in ordered_indices:
        ind = feasible[idx]
        ind.rank = 1
        ind.crowding_distance = dists[idx]
        sig = ind.chromosome.canonical_signature()
        obj_key = (
            round(ind.objectives[0], 2),
            round(ind.objectives[1], 2),
            round(ind.objectives[2], 2),
            round(ind.objectives[3], 3),
        )
        if deduplicate_by_objectives and obj_key in seen_obj_keys:
            continue
        if sig in seen_sigs:
            continue
        seen_obj_keys.add(obj_key)
        seen_sigs.add(sig)
        unique_inds.append(ind)

    # Recompute crowding distances cleanly on deduplicated front
    clean_objs = [ind.objectives for ind in unique_inds]
    clean_dists = compute_crowding_distances(list(range(len(unique_inds))), clean_objs)

    # Strict non-dominance invariant assertion across extracted Pareto set
    for i in range(len(unique_inds)):
        for j in range(len(unique_inds)):
            if i == j:
                continue
            if dominates(unique_inds[i].objectives, unique_inds[j].objectives, True, True):
                raise AssertionError("Pareto extraction invariant violated: returned solution dominates another.")

    pareto_solutions: List[ParetoSolution] = []
    for pos, ind in enumerate(unique_inds, start=1):
        ind.rank = 1
        ind.crowding_distance = clean_dists[pos - 1]
        pareto_solutions.append(
            ParetoSolution(
                solution_id=f"{experiment_id}_PF{pos:02d}",
                experiment_id=experiment_id,
                individual=ind,
                makespan=round(ind.objectives[0], 2),
                total_tardiness=round(ind.objectives[1], 2),
                total_cost=round(ind.objectives[2], 2),
                total_energy=round(ind.objectives[3], 3),
                feasibility=ind.is_feasible,
                rank=1,
                crowding_distance=ind.crowding_distance,
            )
        )

    return pareto_solutions
